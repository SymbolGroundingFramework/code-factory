import json
from pathlib import Path

import pytest

from code_factory.llm import FakeClient, LLMError
from code_factory.pipeline import Factory, FactoryError


def intent_dir(tmp_path: Path) -> Path:
    intent = tmp_path / "intent"
    intent.mkdir()
    (intent / "concept.md").write_text(
        "# Word Count Tool\n\nGoal: A CLI that counts words in a text file.\n\n"
        "The tool MUST accept a file path and print the most common words.\n",
        encoding="utf-8")
    return intent


def functional_response():
    return {
        "project_name": "Word Count",
        "summary": "Counts words in a text file.",
        "goals": ["count words"],
        "users": ["developer"],
        "workflows": ["run CLI"],
        "requirements": [{"id": "REQ-001", "statement": "count words",
                          "source_ref": "concept.md:3"}],
        "decisions": [],
        "contradictions": [],
        "open_questions": [],
        "mvp_scope": ["count"],
        "functional_description_markdown": "# Functional Description\n\nCount words.\n",
    }


def nas_response():
    return {
        "nas_markdown": "# NAS\n\nCount words deterministically.\n",
        "contracts": [{"id": "NAS-001", "statement": "MUST count words",
                       "falsifier": "wrong counts", "requirement_refs": ["REQ-001"]}],
        "akm": {"components": [{"id": "CMP-001", "name": "counter",
                                "responsibility": "count", "requirements": ["REQ-001"]}],
                "interfaces": [{"id": "IF-001", "name": "count_words",
                                "owner_component": "CMP-001",
                                "contract": "text -> counts"}],
                "edges": [{"from": "CMP-001", "to": "IF-001", "kind": "PRODUCES"}]},
    }


def technical_response():
    return {
        "technical_spec_markdown": "# Technical Specification\n\nModule wordcount.\n",
        "runtime": {"language": "python", "entrypoint": "python -m wordcount"},
        "files": [{"path": "wordcount.py", "responsibility": "counting",
                   "public_symbols": ["count_words"]}],
        "test_strategy": ["contract", "negative"],
    }


def verification_response():
    return {
        "verification_strategy_markdown": "# Verification Strategy\n\nUnit and integration.\n",
        "levels": {"unit": "functions", "integration": "CLI"},
        "requirement_checks": [{"requirement_id": "REQ-001",
                                "criterion": "counts words", "test_type": "unit",
                                "independent": False}],
        "assurance_limits": ["model-generated tests"],
    }


def plan_response():
    return {"tranches": [{"id": "T1", "goal": "count words", "depends_on": [],
                          "files": ["wordcount.py"],
                          "requirement_refs": ["REQ-001"],
                          "acceptance": ["counts correctly"],
                          "readiness": {
                              "inputs": ["text"],
                              "outputs": ["word counts"],
                              "interfaces": ["count_words(text)"],
                              "dependencies": [],
                              "verification": ["pytest"],
                              "integration": ["importable module"]},
                          "steps": [{"order": 1, "action": "write counter",
                                     "verify": "pytest"}]}]}


def gap_response():
    return {"summary": "no material gaps",
            "gaps": []}


def payload_tests():
    return {
        "test_plan_markdown": "# Test Plan\n\nCount simple text.\n",
        "files": [{"path": "test_wordcount.py", "content":
                   "from wordcount import count_words\n\n\n"
                   "def test_counts_words():\n"
                   "    assert count_words('a b a') == {'a': 2, 'b': 1}\n"}],
    }


def bad_code():
    return {"files": [{"path": "wordcount.py", "content":
                       "def count_words(text):\n    return {}\n"}], "notes": "bad"}


def good_code():
    return {"files": [{"path": "wordcount.py", "content":
                       "import re\nfrom collections import Counter\n\n\n"
                       "def count_words(text):\n"
                       "    return dict(Counter(re.findall(r\"[a-z0-9']+\", text.lower())))\n"}],
            "notes": "fixed"}


def test_full_pipeline_with_fake_model_and_one_repair(tmp_path):
    intent = intent_dir(tmp_path)
    out = tmp_path / "out"
    client = FakeClient([functional_response(), nas_response(), technical_response(),
                         verification_response(), plan_response(), gap_response(),
                         payload_tests(), bad_code(), good_code()])
    factory = Factory(intent, out, client, max_repairs=2)
    evidence = factory.run()
    assert evidence["status"] == "complete", evidence
    assert evidence["tranches"][0]["status"] == "verified"
    assert evidence["tranches"][0]["repairs"] == 1
    assert evidence["test_runs"][-1]["exit_code"] == 0
    for name in ("00_inventory.json", "01_functional_spec.md", "02_nas.md",
                 "02_akm.json", "03_technical_spec.md",
                 "04_verification_strategy.md", "05_implementation_plan.md",
                 "05_gap_analysis.json",
                 "06_traceability.json", "08_report.md", "SUMMARY.md",
                 "01_active_context.json", "questions_and_assumptions.md"):
        assert (out / name).is_file(), name
    assert (out / "workspace" / "wordcount.py").is_file()
    assert (out / "tests" / "T1" / "test_wordcount.py").is_file()


def test_stop_after_functional_spends_one_call(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response()])
    factory = Factory(intent, tmp_path / "out", client, stop_after="functional")
    evidence = factory.run()
    assert evidence["status"] == "stopped_after_functional"
    assert client.calls == 1


def test_resume_uses_cached_artifacts(tmp_path):
    intent = intent_dir(tmp_path)
    out = tmp_path / "out"
    first = Factory(intent, out, FakeClient([functional_response()]),
                    stop_after="functional")
    first.run()
    second_client = FakeClient([nas_response()])
    second = Factory(intent, out, second_client, stop_after="nas")
    evidence = second.run()
    assert evidence["status"] == "stopped_after_nas"
    assert second_client.calls == 1  # functional was cached


def test_path_traversal_in_model_output_is_rejected(tmp_path):
    intent = intent_dir(tmp_path)
    bad_technical = technical_response()
    bad_technical["files"][0]["path"] = "../escape.py"
    client = FakeClient([functional_response(), nas_response(),
                         bad_technical, bad_technical])
    factory = Factory(intent, tmp_path / "out", client, stop_after="technical")
    with pytest.raises((FactoryError, LLMError)):
        factory.run()
    assert not (tmp_path / "escape.py").exists()


def test_stage0_extracts_inline_schema_code(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# Spec\n\nSchema: `{\"rows_in\": N, \"rows_out\": M}` exactly.\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    assert any(c["kind"] == "schema_evidence" and "rows_in" in c["text"]
               for c in data["claims"])


def test_stage0_extracts_bullets_and_schema_blocks(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# Spec\n\nOutput fields:\n\n- `rows`: data rows\n- `columns`: list\n\n"
        "```json\n{\"rows\": 1, \"columns\": []}\n```\n", encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    kinds = {c["kind"] for c in data["claims"]}
    assert "spec_detail" in kinds
    assert "schema_evidence" in kinds
    assert any("`rows`" in c["text"] for c in data["claims"])


def revised_plan_response():
    data = plan_response()
    data["changes"] = [{"gap_id": "GAP-001", "change": "revised plan"}]
    data["rationale"] = "address gap"
    return data


def blocking_gap_response():
    return {"summary": "blocking gap", "gaps": [{
        "id": "GAP-001", "kind": "contradiction", "artifact": "plan",
        "detail": "plan contradicts requirement", "recommendation": "revise plan",
        "severity": "blocking"}]}


def test_blocking_gap_stops_before_construction(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(), technical_response(),
                         verification_response(), plan_response(),
                         blocking_gap_response(), revised_plan_response(),
                         blocking_gap_response()])
    factory = Factory(intent, tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "blocked_by_gap_analysis"
    assert evidence["tranches"] == []
    assert (tmp_path / "out" / "05_gap_analysis.json").is_file()
    assert (tmp_path / "out" / "05_plan_revision.json").is_file()


def test_fixture_paths_allow_extensionless_names(tmp_path):
    from code_factory.pipeline import _safe_rel
    assert _safe_rel("empty1", kind="fixture") == "empty1"
    assert _safe_rel("data/input", kind="fixture") == "data/input"


def test_repair_stagnation_stops_early(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(), technical_response(),
                         verification_response(), plan_response(), gap_response(),
                         payload_tests(), bad_code(), bad_code()])
    factory = Factory(intent, tmp_path / "out", client, max_repairs=3,
                      max_tranches=1)
    evidence = factory.run()
    assert evidence["status"] == "failed"
    tranche = evidence["tranches"][0]
    assert tranche["stagnated"] is True
    assert tranche["repairs"] == 1


def test_generated_test_syntax_is_validated(tmp_path):
    intent = intent_dir(tmp_path)
    bad_tests = {"test_plan_markdown": "", "files": [
        {"path": "test_bad.py", "content": "def broken(:\n"}]}
    client = FakeClient([functional_response(), nas_response(), technical_response(),
                         verification_response(), plan_response(), bad_tests, bad_tests])
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    with pytest.raises((FactoryError, LLMError)):
        factory.run()


def test_stage0_extracts_plain_format_lines(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# Spec\n\nLog line format: `YYYY-MM-DD LEVEL message`.\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    assert any("Log line format" in c["text"] for c in data["claims"])


def test_stage0_joins_wrapped_lines_ending_with_comma(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# Spec\n\nPlan: `{\"op\": \"write\"}` with ops `write`, `append`,\n"
        "`require` (must exist).\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    assert any("Plan:" in c["text"] and "require" in c["text"]
               for c in data["claims"])


def test_stage0_extracts_http_routes(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# API\n\nPOST /orders creates an order.\nGET /orders/{id} returns it.\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    texts = [c["text"] for c in data["claims"]]
    assert any(t.startswith("POST /orders") for t in texts)
    assert any(t.startswith("GET /orders") for t in texts)


def test_command_contracts_capture_continuation_lines(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "spec.md").write_text(
        "# CLI\n\n```\npython -m tool --db PATH start ID\n```\n\n"
        "- `start ID` changes status to active;\n  prints the updated task.\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    contracts = corpus.command_contracts(data["claims"])
    start = [c for c in contracts if c["command"] == "start"]
    assert start and start[0]["requires_stdout"] is True
    assert "prints the updated task" in start[0]["details"][0]


def test_plan_allows_outline_for_future_tranches():
    from code_factory.pipeline import _plan_valid
    plan = {"tranches": [
        {"id": "T1", "goal": "slice", "files": ["a.py"],
         "readiness": {"inputs": ["x"], "outputs": ["y"], "verification": ["pytest"]}},
        {"id": "T2", "goal": "later outline", "files": ["b.py"],
         "depends_on": ["T1"]},
    ]}
    _plan_valid(plan)


def test_plan_rejects_unready_first_tranche():
    from code_factory.pipeline import _plan_valid
    plan = {"tranches": [
        {"id": "T1", "goal": "no readiness", "files": ["a.py"]},
    ]}
    with pytest.raises(FactoryError):
        _plan_valid(plan)


def test_pytest_collection_failure_is_classified(tmp_path):
    intent = intent_dir(tmp_path)
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    tests_dir = tmp_path / "out" / "tests" / "T1" / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "test_bad.py").write_text(
        "import pytest\n\n"
        "@pytest.mark.parametrize('x', [1])\n"
        "@pytest.mark.parametrize('x', [2])\n"
        "def test_x(x):\n    assert x\n", encoding="utf-8")
    run = factory._run_tests()
    assert run["collection_error"] is True
    assert run["kind"] == "test_collection"


def test_owner_decision_resolves_matching_open_question(tmp_path):
    intent = intent_dir(tmp_path)
    factory = Factory(intent, tmp_path / "out", FakeClient([]), stop_after="functional")
    corpus = {"claims": [{"kind": "decision", "status": "owner_approved",
                          "text": "run summary counts are per invocation"}]}
    functional = {"open_questions": [
        "The run summary scope is not fully specified."],
        "requirements": [], "functional_description_markdown": "# x"}
    result = factory._apply_owner_decisions(functional, corpus)
    assert result["open_questions"] == []
    assert result["owner_resolutions"]


def test_owner_decision_file_is_authoritative(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "owner_decisions.md").write_text(
        "# Owner Decisions\n\nDecision: counts are per invocation.\n",
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent)
    decisions = [c for c in data["claims"] if c["kind"] == "decision"]
    assert decisions and decisions[0]["status"] == "owner_approved"


def test_active_context_excludes_rejected_and_superseded(tmp_path):
    intent = intent_dir(tmp_path)
    factory = Factory(intent, tmp_path / "out", FakeClient([]), stop_after="functional")
    functional = {
        "project_name": "x", "summary": "x",
        "requirements": [
            {"id": "REQ-1", "statement": "keep", "status": "ADOPTED_CANDIDATE"},
            {"id": "REQ-2", "statement": "drop", "status": "REJECTED"},
            {"id": "REQ-3", "statement": "old", "status": "SUPERSEDED"},
        ],
        "decisions": ["d"], "rejected": ["drop"], "superseded": ["old"],
        "functional_description_markdown": "# x",
    }
    context = factory.active_context(functional)
    assert [r["id"] for r in context["requirements"]] == ["REQ-1"]
    assert "rejected" not in context
    saved = json.loads((tmp_path / "out" / "01_active_context.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in saved["requirements"]] == ["REQ-1"]


def test_stage0_large_mixed_corpus_preserves_late_and_conflicting_claims(tmp_path):
    intent = tmp_path / "mixed"
    intent.mkdir()
    chapters = ["# Book"]
    for i in range(1, 31):
        chapters.append(f"## Chapter {i}")
        chapters.append("Background explanation. " * 80)
    chapters.append("The system MUST preserve audit logs for seven years.")
    (intent / "book.md").write_text("\n\n".join(chapters), encoding="utf-8")
    (intent / "t1.md").write_text("I think the system should work offline.\n",
                                  encoding="utf-8")
    (intent / "t2.md").write_text(
        "The system MUST use a hosted cloud service.\n", encoding="utf-8")
    (intent / "legacy.py").write_text(
        "class AuditLog:\n    def append(self, event):\n        return None\n",
        encoding="utf-8")
    (intent / "blob.bin").write_bytes(b"\x00\xff")
    from code_factory import corpus
    data = corpus.analyze(intent)
    refs = [ref for claim in data["claims"] for ref in claim["source_refs"]]
    assert any("book.md:" in ref for ref in refs)
    assert any("seven years" in c["text"] for c in data["claims"])
    assert data["conflicts"]
    assert any(c["kind"] == "implementation_evidence" for c in data["claims"])
    assert data["coverage"]["files_unsupported"] == 1
    assert data["coverage"]["segments"] > 30
    assert data["coverage"]["claims"] >= 4


def test_inventory_marks_unsupported_and_hashes(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "blob.bin").write_bytes(b"\x00\x01")
    from code_factory import inventory
    data = inventory.build(intent)
    paths = {item["path"]: item for item in data["files"]}
    assert paths["concept.md"]["supported"] is True
    assert paths["blob.bin"]["supported"] is False
    assert data["coverage"]["complete"] is False
