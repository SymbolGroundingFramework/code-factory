"""Tests for obligation coverage reconciliation."""
from __future__ import annotations

import json

from code_factory.coverage import (extract_obligations, merge_register,
                                   normalise_findings, normalise_obligations,
                                   review_obligations, summary, unsatisfied)
from code_factory.llm import FakeClient


def test_normalise_keeps_identified_obligations_only():
    payload = {"obligations": [
        {"id": "REQ-002", "statement": "b"},
        {"id": "REQ-001", "statement": "a"},
        {"id": "not-an-id", "statement": "c"},
        {"id": "REQ-003", "statement": ""},
        {"id": "REQ-001", "statement": "duplicate"},
        "junk",
    ]}
    result = normalise_obligations(payload)
    assert [item["id"] for item in result] == ["REQ-001", "REQ-002"]
    assert result[0]["statement"] == "a"


def test_register_is_cumulative_never_replaced_by_a_smaller_list():
    existing = [{"id": "REQ-001", "statement": "a", "source_ref": ""},
                {"id": "REQ-002", "statement": "b", "source_ref": ""}]
    incoming = [{"id": "REQ-002", "statement": "b changed", "source_ref": ""},
                {"id": "REQ-003", "statement": "c", "source_ref": ""}]
    merged = merge_register(existing, incoming)
    assert [item["id"] for item in merged] == ["REQ-001", "REQ-002", "REQ-003"]
    # an existing entry keeps its original statement
    assert merged[1]["statement"] == "b"


def test_findings_with_unregistered_ids_are_discarded_and_reported():
    register = [{"id": "REQ-001", "statement": "a", "source_ref": ""}]
    payload = {"findings": [
        {"id": "REQ-001", "status": "SATISFIED", "evidence": "x.py:1"},
        {"id": "REQ-999", "status": "MISSING", "gap": "invented"},
        {"id": "lab_to_lch", "status": "MISSING"},
    ]}
    findings, invented = normalise_findings(payload, register)
    assert [item["id"] for item in findings] == ["REQ-001"]
    assert invented == ["REQ-999", "lab_to_lch"]


def test_unknown_status_becomes_undetermined():
    register = [{"id": "REQ-001", "statement": "a", "source_ref": ""}]
    findings, _ = normalise_findings(
        {"findings": [{"id": "REQ-001", "status": "PROBABLY"}]}, register)
    assert findings[0]["status"] == "UNDETERMINED"


def test_unsatisfied_and_summary_counts():
    findings = [{"id": "REQ-001", "status": "SATISFIED"},
                {"id": "REQ-002", "status": "PARTIAL"},
                {"id": "REQ-003", "status": "MISSING"},
                {"id": "REQ-004", "status": "UNDETERMINED"}]
    assert [item["id"] for item in unsatisfied(findings)] == ["REQ-002", "REQ-003"]
    counts = summary(findings)
    assert counts["SATISFIED"] == 1 and counts["MISSING"] == 1


def test_extract_and_review_through_a_fake_client():
    extraction = {"obligations": [
        {"id": "REQ-001", "statement": "emit paragraphs", "source_ref": "1"},
        {"id": "REQ-002", "statement": "emit tables", "source_ref": "2"}]}
    review = {"findings": [
        {"id": "REQ-001", "status": "SATISFIED", "evidence": "render.py:10"},
        {"id": "REQ-002", "status": "MISSING", "gap": "no table code",
         "falsifier": "table.docx with two columns"},
        {"id": "REQ-404", "status": "MISSING"}]}
    client = FakeClient([extraction, review])
    register = extract_obligations(client, "REQ-001 ... REQ-002 ...")
    assert len(register) == 2
    findings, invented = review_obligations(client, register, "def render(): ...")
    assert [item["status"] for item in findings] == ["SATISFIED", "MISSING"]
    assert invented == ["REQ-404"]


def test_partial_without_a_falsifier_is_demoted_to_undetermined():
    register = [{"id": "REQ-001", "statement": "a", "source_ref": ""}]
    findings, _ = normalise_findings(
        {"findings": [{"id": "REQ-001", "status": "PARTIAL",
                       "gap": "feels incomplete"}]}, register)
    assert findings[0]["status"] == "UNDETERMINED"
    assert findings[0]["falsifier"] == ""


def test_falsifier_is_preserved_when_supplied():
    register = [{"id": "REQ-001", "statement": "a", "source_ref": ""}]
    findings, _ = normalise_findings(
        {"findings": [{"id": "REQ-001", "status": "MISSING",
                       "falsifier": "a 3-column table"}]}, register)
    assert findings[0]["status"] == "MISSING"
    assert findings[0]["falsifier"] == "a 3-column table"


def test_roundtrip_rule_appears_only_when_requested():
    from code_factory.prompts import tests as tests_prompt
    args = ({"id": "T1"}, "technical", "{}", "nas", "verification",
            {"tranches": []}, ["contract"])
    _, without = tests_prompt(*args)
    assert "ROUND-TRIP RULE" not in without
    _, with_rule = tests_prompt(*args, roundtrip=True)
    assert "ROUND-TRIP RULE" in with_rule
    assert "decodes the produced output" in with_rule

# --- semantic oracle ---------------------------------------------------------

def test_rtf_decoder_recovers_text_and_cells():
    from code_factory.semantic_oracle import decode_rtf
    bs = chr(92)
    rtf = ("{" + bs + "rtf1" + bs + "ansi" + bs + "deff0"
           + "alpha bravo" + bs + "par "
           + bs + "trowd" + bs + "cellx2000" + bs + "cellx4000"
           + "cell left" + bs + "cell " + "cell right" + bs + "cell"
           + bs + "row Caf" + bs + "u233? done" + bs + "par }")
    text = decode_rtf(rtf)
    assert "alpha bravo" in text
    assert "cell left" in text
    assert "cell right" in text
    assert "Caf\u00e9 done" in text


def test_rtf_decoder_exposes_the_swallowed_word_defect():
    from code_factory.semantic_oracle import decode_rtf
    bs = chr(92)
    # No delimiter after \cell: the next word is eaten by the control word.
    rtf = ("{" + bs + "rtf1 " + bs + "trowd" + bs + "cellx2000"
           + "cell a1" + bs + "cell " + bs + "cellcell b1" + bs + "cell"
           + bs + "row }")
    text = decode_rtf(rtf)
    assert "cell a1" in text
    assert "cell b1" not in text


# --- delivery (round 34) -----------------------------------------------------

def _fake_package(root, name="demo", version_text="demo 1.0.0"):
    pkg = root / name
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        "def main():\n    print(%r)\n    return 0\n" % version_text,
        encoding="utf-8")
    (pkg / "__main__.py").write_text(
        "from . import main\n\nraise SystemExit(main())\n", encoding="utf-8")
    return root


def test_package_writes_pyproject_and_passes_smoke(tmp_path):
    from code_factory.delivery import package
    workspace = _fake_package(tmp_path / "workspace")
    result = package(workspace, "demo", summary="a demo", usage="python -m demo",
                     out_dir=tmp_path / "out" / "demo")
    assert (tmp_path / "out" / "demo" / "pyproject.toml").is_file()
    assert (tmp_path / "out" / "demo" / "README.md").is_file()
    assert result["smoke"]["ok"] is True, result["smoke"]
    assert result["smoke"]["stdout"] == "demo 1.0.0"


def test_package_smoke_fails_when_the_interface_does_not_answer(tmp_path):
    from code_factory.delivery import package
    workspace = tmp_path / "workspace"
    pkg = workspace / "broken"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    result = package(workspace, "broken", package_name="broken",
                     out_dir=tmp_path / "out" / "broken")
    assert result["smoke"]["ok"] is False


def test_delivery_record_reports_install_smoke(tmp_path):
    from code_factory.delivery import delivery_record
    record = delivery_record(tmp_path, {"path": str(tmp_path), "smoke": {"ok": True}})
    assert record["install_smoke_ok"] is True
