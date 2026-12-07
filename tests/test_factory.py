import json
import sys
from pathlib import Path

import pytest

from code_factory.llm import FakeClient, LLMError
from code_factory.pipeline import Factory, FactoryError, contract_literals, missing_literals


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
                         payload_tests(), bad_code(), payload_tests(),
                         good_code()])
    factory = Factory(intent, out, client, max_repairs=2)
    evidence = factory.run()
    assert evidence["status"] == "complete", evidence
    assert evidence["acceptance_state"] == {
        "internal": "build_verified", "protected": "not_run",
        "owner": "not_granted", "release": "not_accepted"}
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
        "detail": ("requirements contradict each other: one states exit 0 and "
                   "another states exit 2 for the same failure; resolving this "
                   "needs a decision only the owner can make"),
        "recommendation": "ask the owner which exit code is intended",
        "severity": "blocking"}]}


def test_blocking_gap_stops_before_construction(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(), technical_response(),
                         verification_response(), plan_response(),
                         blocking_gap_response(), revised_plan_response(),
                         blocking_gap_response()])
    factory = Factory(intent, tmp_path / "out", client, gap_policy="block")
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
                         payload_tests(), bad_code(), bad_code(),
                         bad_code(), bad_code(), bad_code(), bad_code()])
    factory = Factory(intent, tmp_path / "out", client, max_repairs=3,
                      max_tranches=1)
    evidence = factory.run()
    assert evidence["status"] == "unverified_test_conflict"
    tranche = evidence["tranches"][0]
    assert tranche["stagnated"] is True
    assert tranche["repairs"] == 1
    assert tranche["failure_record"]["stage"] == "tranche"
    assert tranche["failure_record"]["recommended_action"]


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


def test_explicit_knowledge_folder_is_reference(tmp_path):
    intent = intent_dir(tmp_path)
    pack = tmp_path / "pack"
    (pack / "workflows").mkdir(parents=True)
    (pack / "workflows" / "demo.json").write_text('{"$prompt": true}',
                                                  encoding="utf-8")
    factory = Factory(intent, tmp_path / "out", FakeClient([]), knowledge=pack)
    context = factory.active_context(functional_response(), {})
    assert context["knowledge"][0]["path"] == "workflows/demo.json"


def test_knowledge_is_reference_not_requirements(tmp_path):
    intent = intent_dir(tmp_path)
    kdir = intent / "knowledge" / "workflows"
    kdir.mkdir(parents=True)
    (kdir / "demo.json").write_text(
        '{"tokens": ["$prompt"], "MUST": "this is reference"}',
        encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent, exclude_dirs=("knowledge",))
    assert not any("$prompt" in c["text"] for c in data["claims"])
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    context = factory.active_context(functional_response(), {})
    assert context["knowledge"][0]["path"] == "knowledge/workflows/demo.json"
    assert "$prompt" in context["knowledge"][0]["content"]


def plan_command_response():
    data = plan_response()
    data["tranches"][0]["verification_method"] = "command"
    data["tranches"][0]["verification_command"] = [
        sys.executable, "-c", "print('tool verification ok')"]
    return data


def test_code_valid_rejects_missing_local_attribute():
    from code_factory.pipeline import _code_valid
    with pytest.raises(FactoryError):
        _code_valid({"files": [
            {"path": "app/main.py", "content":
             "from . import render\n\n\ndef f():\n    raise render.RenderError('x')\n"},
            {"path": "app/render.py", "content": "X = 1\n"},
        ]})
    _code_valid({"files": [
        {"path": "app/main.py", "content":
         "from . import render\n\n\ndef f():\n    raise render.RenderError('x')\n"},
        {"path": "app/render.py", "content":
         "class RenderError(Exception):\n    pass\n"},
    ]})


def test_contract_repair_without_change_is_detected(tmp_path):
    factory = Factory(intent_dir(tmp_path), tmp_path / "out",
                      FakeClient([good_code()]))
    factory._write_code(good_code()["files"])
    before = factory._code_signature()
    factory._repair_contract_failure(
        [{"name": "x", "passed": False}],
        {"id": "T1"}, {"technical_spec_markdown": "# x"})
    assert factory._code_signature() == before


def test_skills_are_candidate_methods_not_requirements(tmp_path):
    intent = intent_dir(tmp_path)
    sdir = intent / "skills" / "blender-scene"
    sdir.mkdir(parents=True)
    (sdir / "SKILL.md").write_text(
        "# Blender Scene\n\nMUST create a cube.\n", encoding="utf-8")
    from code_factory import corpus
    data = corpus.analyze(intent, exclude_dirs=("knowledge", "skills"))
    assert not any("MUST create a cube" in c["text"] for c in data["claims"])
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    context = factory.active_context(functional_response(), {})
    assert context["skills"][0]["id"] == "blender-scene"
    assert context["skills"][0]["status"] == "candidate"


def test_external_skills_folder_is_reference(tmp_path):
    intent = intent_dir(tmp_path)
    pack = tmp_path / "skills"
    (pack / "demo").mkdir(parents=True)
    (pack / "demo" / "SKILL.md").write_text("# Demo\n", encoding="utf-8")
    factory = Factory(intent, tmp_path / "out", FakeClient([]), skills=pack)
    context = factory.active_context(functional_response(), {})
    assert context["skills"][0]["path"] == "demo/SKILL.md"


def test_required_capability_failure_blocks_before_model_calls(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "capabilities.json").write_text(json.dumps({"capabilities": [
        {"id": "missing", "required": True,
         "command": [sys.executable, "-c", "raise SystemExit(4)"]}]}),
        encoding="utf-8")
    client = FakeClient([])
    factory = Factory(intent, tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "blocked_capability"
    assert evidence["capabilities"][0]["passed"] is False
    assert client.calls == 0


def test_optional_capability_failure_does_not_block(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "capabilities.json").write_text(json.dumps({"capabilities": [
        {"id": "optional", "required": False,
         "command": [sys.executable, "-c", "raise SystemExit(4)"]}]}),
        encoding="utf-8")
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), payload_tests(),
                         good_code()])
    factory = Factory(intent, tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "complete"
    assert evidence["capabilities"][0]["passed"] is False


def test_owner_can_override_verification_method(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "verification_overrides.json").write_text(json.dumps({
        "T1": {"verification_method": "command",
               "verification_command": [sys.executable, "-c",
                                        "print('override ok')"]}}),
        encoding="utf-8")
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), good_code()])
    factory = Factory(intent, tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "complete"
    assert evidence["test_runs"][-1]["kind"] == "command"


def test_command_verification_skips_pytest_and_passes(tmp_path):
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_command_response(), gap_response(), good_code()])
    factory = Factory(intent_dir(tmp_path), tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "complete"
    assert evidence["tranches"][0]["status"] == "verified"
    assert evidence["test_runs"][-1]["kind"] == "command"
    assert evidence["test_runs"][-1]["exit_code"] == 0


def test_scope_content_binding_allows_authorized_plan(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "scope.json").write_text(json.dumps({
        "requirements": {"REQ-001": "count words"},
        "allowed_file_prefixes": ["wordcount.py"],
        "allowed_effects": ["filesystem_write"],
        "max_tranches": 1}), encoding="utf-8")
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), payload_tests(),
                         bad_code(), payload_tests(), good_code()])
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    evidence = factory.run()
    assert evidence["status"] == "complete", evidence.get("scope_violations")


def test_scope_blocks_weakened_requirement_text(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "scope.json").write_text(json.dumps({
        "requirements": {"REQ-001": "count lines"}}), encoding="utf-8")
    client = FakeClient([functional_response()])
    factory = Factory(intent, tmp_path / "out", client, stop_after="functional")
    evidence = factory.run()
    assert evidence["status"] == "blocked_scope"
    assert any("content differs" in item for item in evidence["scope_violations"])


def test_scope_blocks_unauthorized_external_effect(tmp_path):
    intent = intent_dir(tmp_path)
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    factory.scope = {"allowed_effects": ["filesystem_write"]}
    factory._check_scope(functional_response(),
                         technical_md="implementation uses subprocess")
    assert any("process_exec" in item for item in factory.scope_violations)


def test_scope_rejects_stale_authorization(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "scope.json").write_text(json.dumps({
        "requirements": {"REQ-001": "count words"},
        "intent_sha256": "deadbeef"}), encoding="utf-8")
    client = FakeClient([functional_response()])
    factory = Factory(intent, tmp_path / "out", client, stop_after="functional")
    evidence = factory.run()
    assert evidence["status"] == "blocked_scope"
    assert any("stale authorization" in item for item in evidence["scope_violations"])


def test_scope_blocks_unapproved_requirement(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "scope.json").write_text(json.dumps({
        "allowed_requirements": ["REQ-999"]}), encoding="utf-8")
    client = FakeClient([functional_response()])
    factory = Factory(intent, tmp_path / "out", client, stop_after="functional")
    evidence = factory.run()
    assert evidence["status"] == "blocked_scope"
    assert evidence["scope_violations"]
    assert client.calls == 1


def test_scope_blocks_unapproved_plan_file(tmp_path):
    intent = intent_dir(tmp_path)
    (intent / "scope.json").write_text(json.dumps({
        "allowed_requirements": ["REQ-001"],
        "allowed_file_prefixes": ["app/"]}), encoding="utf-8")
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response()])
    factory = Factory(intent, tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "blocked_scope"
    assert any("wordcount.py" in item for item in evidence["scope_violations"])


def test_test_support_files_are_allowed_with_a_real_test():
    from code_factory.pipeline import _tests_valid
    _tests_valid({"files": [
        {"path": "conftest.py", "content": "import pytest\n"},
        {"path": "test_x.py", "content": "def test_x():\n    assert True\n"},
    ]})
    try:
        _tests_valid({"files": [
            {"path": "helpers.py", "content": "def helper():\n    return 1\n"}]})
    except Exception:
        pass
    else:
        raise AssertionError("helper-only tranche must be rejected")


def test_invalid_test_generation_blocks_before_code(tmp_path):
    bad_tests = {"files": [{"path": "test_x.py",
                            "content": "def helper():\n    return 1\n"}],
                 "test_plan_markdown": "# Test Plan\n"}
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), bad_tests, bad_tests])
    factory = Factory(intent_dir(tmp_path), tmp_path / "out", client)
    evidence = factory.run()
    assert evidence["status"] == "test_generation_blocked"
    assert evidence["tranches"][0]["status"] == "test_generation_blocked"
    assert not (tmp_path / "out" / "workspace" / "wordcount.py").exists()


def test_contract_checks_execute_and_compare(tmp_path):
    intent = tmp_path / "i"
    intent.mkdir()
    (intent / "contract_checks.json").write_text(json.dumps({"checks": [
        {"name": "ok", "module": "demo", "argv": [], "expected_exit": "zero",
         "expected_stdout_json": {"ok": True}},
        {"name": "bad", "module": "demo", "argv": [], "expected_exit": "zero",
         "expected_stdout_json": {"ok": False}},
        {"name": "file", "module": "demo", "argv": [], "expected_exit": "zero",
         "files_contain": {"report.md": ["Hello"]}},
        {"name": "json", "module": "demo", "argv": [], "expected_exit": "zero",
         "json_checks": {"report.json": {"photos": "list"}}},
        {"name": "file_size", "module": "demo", "argv": [], "expected_exit": "zero",
         "file_checks": {"report.md": {"min_size": 5, "magic": "Hello"}}},
    ]}), encoding="utf-8")
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    (factory.workspace / "demo.py").write_text(
        "import json\nprint(json.dumps({'ok': True}))\n"
        "open('report.md','w',encoding='utf-8').write('Hello world')\n"
        "open('report.json','w',encoding='utf-8').write(json.dumps({'photos': []}))\n",
        encoding="utf-8")
    results = factory._run_contract_checks()
    assert results[0]["passed"] is True
    assert results[1]["passed"] is False
    assert results[2]["passed"] is True
    assert results[3]["passed"] is True
    assert results[4]["passed"] is True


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


def test_contract_literals_collects_exact_identifiers(tmp_path):
    intent = tmp_path / "intent"
    intent.mkdir()
    (intent / "cli.md").write_text(
        "Run `py -3.12 -m house_movie validate` first, then `plan` and `assemble`.\n"
        "Write `shot.json` and `gates.json` into the shot folder.\n"
        "Accept `--shotlist` and `--allow-gaps`.\n"
        "A split interior must fail with INTERIOR_CONTIGUOUS and exit 3.\n",
        encoding="utf-8")
    literals = contract_literals(intent)
    assert "house_movie" in literals
    assert "shot.json" in literals
    assert "gates.json" in literals
    assert "--shotlist" in literals
    assert "--allow-gaps" in literals
    assert "INTERIOR_CONTIGUOUS" in literals
    # Prose in backticks is not an identifier.
    assert not any(" " in token for token in literals)


def test_contract_literals_ignores_knowledge_and_skills(tmp_path):
    intent = tmp_path / "intent"
    (intent / "knowledge").mkdir(parents=True)
    (intent / "skills" / "some-skill").mkdir(parents=True)
    (intent / "spec.md").write_text("Use `wanted_name`.\n", encoding="utf-8")
    (intent / "knowledge" / "ref.md").write_text("Use `reference_only`.\n",
                                                 encoding="utf-8")
    (intent / "skills" / "some-skill" / "SKILL.md").write_text(
        "Use `skill_only`.\n", encoding="utf-8")
    literals = contract_literals(intent)
    assert "wanted_name" in literals
    assert "reference_only" not in literals
    assert "skill_only" not in literals


def test_missing_literals_is_case_sensitive_and_order_stable():
    text = "house_movie and shot.json"
    assert missing_literals(text, ["house_movie", "shot.json"]) == []
    assert missing_literals(text, ["house_movie", "gates.json"]) == ["gates.json"]
    assert missing_literals(text, ["House_movie"]) == ["House_movie"]


FENCED_TEST = '''```python
import sys


def test_ok():
    assert sys.version_info.major >= 3
```'''


def test_tests_validator_strips_markdown_fence():
    payload = {"files": [{"path": "tests/test_x.py", "content": FENCED_TEST}]}
    from code_factory.pipeline import _tests_valid
    _tests_valid(payload)
    # The stored content must be clean code, not still fenced.
    assert not payload["files"][0]["content"].lstrip().startswith("```")
    assert "def test_ok" in payload["files"][0]["content"]


def test_tests_validator_names_path_and_line_on_syntax_error():
    payload = {"files": [{"path": "tests/test_bad.py",
                          "content": "def broken(:\n    pass\n"}]}
    from code_factory.pipeline import _tests_valid
    with pytest.raises(FactoryError) as exc:
        _tests_valid(payload)
    message = str(exc.value)
    assert "tests/test_bad.py" in message
    assert "line 1" in message


def test_code_validator_strips_fence_and_parses():
    payload = {"files": [{"path": "app/mod.py",
                          "content": "```python\nVALUE = 1\n```"}]}
    from code_factory.pipeline import _code_valid
    _code_valid(payload)
    assert payload["files"][0]["content"].splitlines()[0] == "VALUE = 1"


def test_code_validator_rejects_syntax_error_before_writing():
    payload = {"files": [{"path": "app/mod.py", "content": "def x(:\n pass\n"}]}
    from code_factory.pipeline import _code_valid
    with pytest.raises(FactoryError) as exc:
        _code_valid(payload)
    assert "app/mod.py" in str(exc.value)


def test_failing_tests_extracts_ids_from_pytest_summary():
    from code_factory.pipeline import _failing_tests
    output = (
        "FAILED tests/test_a.py::test_one - AssertionError: boom\n"
        "FAILED tests/test_a.py::test_two\n"
        "ERROR tests/test_b.py::test_three\n"
        "3 failed, 10 passed in 0.42s\n")
    assert _failing_tests(output) == [
        "tests/test_a.py::test_one",
        "tests/test_a.py::test_two",
        "tests/test_b.py::test_three",
    ]


def test_failing_tests_is_empty_when_all_pass():
    from code_factory.pipeline import _failing_tests
    assert _failing_tests("12 passed in 0.10s\n") == []


def test_public_symbols_lists_module_functions_and_skips_private():
    from code_factory.pipeline import public_symbols
    sources = {
        "app/cli.py": (
            "def main(argv):\n    return 0\n\n"
            "def _helper():\n    return 1\n\n"
            "class Thing:\n    def method(self):\n        return 2\n"),
        "app/store.py": "def load(path):\n    return {}\n",
    }
    symbols = public_symbols(sources)
    names = {(s["module"], s["name"]) for s in symbols}
    assert ("app.cli", "main") in names
    assert ("app.store", "load") in names
    assert ("app.cli", "_helper") not in names
    assert not any(s["name"] == "method" for s in symbols)
    main = next(s for s in symbols if s["name"] == "main")
    assert main["args"] == ["argv"]


def test_untested_symbols_flags_functions_never_mentioned():
    from code_factory.pipeline import public_symbols, untested_symbols
    symbols = public_symbols({"app/store.py": "def load(p):\n    return 1\n\n"
                                             "def save(p, data):\n    return 2\n"})
    untested = untested_symbols(symbols, "def test_load():\n    assert True\n")
    assert untested == ["app.store.save"]


def test_functional_prompt_carries_source_text():
    from code_factory import prompts
    system, user = prompts.functional_from_claims([], {}, [], [], 'EXIT CODE IS ZERO')
    assert 'EXIT CODE IS ZERO' in user
    assert 'open question' in user.lower()


def test_ask_forwards_diagnostic_into_prompt():
    from code_factory.pipeline import _ask
    seen = []
    class Client:
        def complete_json(self, system, user):
            seen.append(user)
            return {'files': []}
    _ask(Client(), lambda: ('sys', 'base'), validator=lambda p: None, stage='t', diagnostic='boom: NameError')
    assert 'boom: NameError' in seen[0]


# --- gap calibration ---------------------------------------------------------

def test_plan_internal_contradiction_is_downgraded_not_blocking():
    from code_factory.pipeline import _calibrate_gaps
    data = {"summary": "", "gaps": [{
        "id": "GAP-001", "kind": "contradiction", "artifact": "plan",
        "detail": ("the plan's acceptance criterion says files=5 while the "
                   "plan's readiness note contradicts it by deriving files=6 "
                   "from the same fixture"),
        "recommendation": "replace the placeholder with the derived value",
        "severity": "blocking"}]}
    calibrated = _calibrate_gaps(data)
    gap = calibrated["gaps"][0]
    assert gap["severity"] == "material"
    assert gap["downgraded_from_blocking"] is True
    assert "resolvable" in gap["downgrade_reason"]


def test_owner_authority_gap_stays_blocking():
    from code_factory.pipeline import _calibrate_gaps
    data = {"summary": "", "gaps": [{
        "id": "GAP-001", "kind": "contradiction", "artifact": "plan",
        "detail": "requirements contradict each other and cannot be determined",
        "recommendation": "confirm with the owner",
        "severity": "blocking"}]}
    calibrated = _calibrate_gaps(data)
    assert calibrated["gaps"][0]["severity"] == "blocking"


def test_internal_test_defect_requires_runnable_artifact():
    from code_factory.pipeline import is_internal_test_defect
    ok = {"status": "failed", "classification": "test_defect_possible",
          "workflow": {"exit_code": 0}, "lint": {"exit_code": 0}}
    assert is_internal_test_defect(ok) is True
    # A failed workflow means the artifact does not run; that is not a test defect.
    broken = dict(ok, workflow={"exit_code": 1})
    assert is_internal_test_defect(broken) is False
    # An implementation classification is a real defect claim.
    assert is_internal_test_defect(dict(ok, classification="implementation_or_design_defect")) is False
    # A verified tranche needs no such label.
    assert is_internal_test_defect(dict(ok, status="verified")) is False

def test_plan_vs_technical_contradiction_is_downgraded():
    from code_factory.pipeline import _calibrate_gaps
    data = {"summary": "", "gaps": [{
        "id": "GAP-001", "kind": "contradiction", "artifact": "plan",
        "detail": ("The plan therefore contradicts the technical design's adopted "
                   "reading of REQ-008 and introduces a new owner-unresolved "
                   "status not present in the functional context."),
        "recommendation": ("Align the plan with the technical spec, or, if the "
                           "owner intends to leave the lexical form open, obtain "
                           "an explicit owner decision."),
        "severity": "blocking"}]}
    gap = _calibrate_gaps(data)["gaps"][0]
    assert gap["severity"] == "material"


def test_source_self_contradiction_stays_blocking():
    from code_factory.pipeline import _calibrate_gaps
    data = {"summary": "", "gaps": [{
        "id": "GAP-002", "kind": "contradiction", "artifact": "plan",
        "detail": ("REQ-003 states exit 0 for a missing file while REQ-007 states "
                   "exit 2 for the same condition."),
        "recommendation": "revise the plan",
        "severity": "blocking"}]}
    gap = _calibrate_gaps(data)["gaps"][0]
    assert gap["severity"] == "blocking"


def test_code_validator_rejects_unimplemented_stub():
    from code_factory.pipeline import _code_valid
    stub = {"files": [{"path": "pkg/mod.py",
                       "content": "def convert(x):\n    raise NotImplementedError\n"}]}
    with pytest.raises(FactoryError):
        _code_valid(json.loads(json.dumps(stub)))


def test_code_validator_rejects_todo_marker():
    from code_factory.pipeline import _code_valid
    marked = {"files": [{"path": "pkg/mod.py",
                         "content": "def convert(x):\n    return x  # TODO finish\n"}]}
    with pytest.raises(FactoryError):
        _code_valid(json.loads(json.dumps(marked)))


def test_code_validator_accepts_implemented_function():
    from code_factory.pipeline import _code_valid
    good = {"files": [{"path": "pkg/mod.py",
                       "content": "def convert(x):\n    return x\n"}]}
    _code_valid(json.loads(json.dumps(good)))


def test_code_validator_allows_notimplemented_in_catch_all_only_when_raised_elsewhere():
    from code_factory.pipeline import _code_valid
    good = {"files": [{"path": "pkg/mod.py",
                       "content": "def convert(x):\n"
                                  "    if x is None:\n"
                                  "        raise ValueError(\"x\")\n"
                                  "    return x\n"}]}
    _code_valid(json.loads(json.dumps(good)))


def test_gap_policy_downgrade_lets_construction_proceed():
    from code_factory.pipeline import apply_gap_policy
    gaps = [{"id": "GAP-001", "severity": "blocking"}]
    assert apply_gap_policy(gaps, "block") == gaps
    assert gaps[0]["severity"] == "blocking"

    gaps = [{"id": "GAP-001", "severity": "blocking"}]
    assert apply_gap_policy(gaps, "downgrade") == []
    assert gaps[0]["severity"] == "material"
    assert gaps[0]["downgrade_reason"].startswith("gap policy")


def test_default_gap_policy_builds_instead_of_blocking():
    import inspect
    from code_factory.pipeline import Factory
    signature = inspect.signature(Factory.__init__)
    assert signature.parameters["gap_policy"].default == "downgrade"


def test_internal_test_defect_accepts_inapplicable_workflow():
    from code_factory.pipeline import is_internal_test_defect
    # A specification with no runnable entrypoint yields applicable=False and a
    # null exit code. That must not be read as a broken artifact.
    outcome = {"status": "failed", "classification": "test_defect_possible",
               "workflow": {"applicable": False, "exit_code": None},
               "lint": {"exit_code": 0}}
    assert is_internal_test_defect(outcome) is True


def test_internal_test_defect_rejects_failed_applicable_workflow():
    from code_factory.pipeline import is_internal_test_defect
    outcome = {"status": "failed", "classification": "test_defect_possible",
               "workflow": {"applicable": True, "exit_code": 1},
               "lint": {"exit_code": 0}}
    assert is_internal_test_defect(outcome) is False


def test_code_generation_failure_becomes_a_tranche_outcome(tmp_path, monkeypatch):
    # Round 17: a code response rejected twice by the validator used to abort the
    # whole run with no evidence. It must end the tranche, not the run.
    import code_factory.pipeline as pipeline_module

    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(),
                         payload_tests(), payload_tests(), payload_tests()])
    real_ask = pipeline_module._ask

    def fake_ask(client_, prompt, *args, **kwargs):
        if str(kwargs.get("stage", "")).startswith("code:"):
            raise pipeline_module.FactoryError("model produced invalid JSON twice")
        return real_ask(client_, prompt, *args, **kwargs)

    monkeypatch.setattr(pipeline_module, "_ask", fake_ask)
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    evidence = factory.run()
    # The tranche could not be generated; the run must say "unverified", not
    # "failed", because no artifact evidence establishes a defect.
    assert evidence["status"] == "unverified_tranches"
    assert evidence["tranches"][0]["classification"] == "code_generation_blocked"


# --- contract authority (round 18) ------------------------------------------

def _code(payload_files):
    return {"files": payload_files}


def test_generated_test_symbol_does_not_bind_the_implementation():
    # A generated test names a symbol the approved design never required. The
    # test is candidate verification, not a contract: it must not reject code
    # that satisfies the public surface.
    from code_factory.pipeline import _code_valid
    payload = _code([
        {"path": "colormath/__init__.py",
         "content": "def to_lab(hex_text):\n    return [0.0, 0.0, 0.0]\n"},
        {"path": "tests/test_color.py",
         "content": "from colormath import lab_to_lch\n"
                    "import colormath\n"
                    "colormath.lab_to_lch(1, 2, 3)\n"},
    ])
    _code_valid(payload)  # must not raise


def test_missing_symbol_inside_product_code_is_still_rejected():
    from code_factory.pipeline import _code_valid
    payload = _code([
        {"path": "colormath/__init__.py",
         "content": "def to_lab(hex_text):\n    return [0.0]\n"},
        {"path": "colormath/cli.py",
         "content": "import colormath\n\n"
                    "def main():\n    return colormath.lab_to_lch(1, 2, 3)\n"},
    ])
    with pytest.raises(FactoryError):
        _code_valid(payload)


def test_is_test_path_recognises_suite_files():
    from code_factory.pipeline import is_test_path
    assert is_test_path("tests/test_cli.py")
    assert is_test_path("test_cli.py")
    assert is_test_path("pkg/tests/test_x.py")
    assert not is_test_path("colormath/cli.py")
    assert not is_test_path("tests_data/report.py")


def test_run_status_matches_the_r18_evidence_shape():
    from code_factory.pipeline import run_status
    # Recorded in round 18: two tranches failed only on generated tests, a third
    # could not be generated, and the artifact passed 19/19. The old code called
    # this "failed".
    shape = [
        {"status": "failed", "classification": "test_defect_possible",
         "workflow": {"applicable": False, "exit_code": None},
         "lint": {"exit_code": 0}},
        {"status": "failed", "classification": "test_defect_possible",
         "workflow": {"applicable": False, "exit_code": None},
         "lint": {"exit_code": 0}},
        {"status": "code_generation_blocked",
         "classification": "code_generation_blocked"},
    ]
    assert run_status(shape) == "unverified_tranches"
    assert run_status([{"status": "verified"}]) == "complete"
    assert run_status([{"status": "failed",
                        "classification": "implementation_or_design_defect"}]) == "failed"
    assert run_status([]) == "failed"


def test_code_rejection_retries_once_with_the_rejection_text(tmp_path, monkeypatch):
    import code_factory.pipeline as pipeline_module

    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), payload_tests(),
                         good_code()])
    seen = {"calls": 0, "diagnostic": None}
    real_ask = pipeline_module._ask

    def fake_ask(client_, prompt, *args, **kwargs):
        stage = str(kwargs.get("stage", ""))
        if stage.startswith("code:"):
            seen["calls"] += 1
            raise pipeline_module.FactoryError("validator rejected the code")
        if stage.startswith("code_retry:"):
            seen["calls"] += 1
            seen["diagnostic"] = kwargs.get("diagnostic")
        return real_ask(client_, prompt, *args, **kwargs)

    monkeypatch.setattr(pipeline_module, "_ask", fake_ask)
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    evidence = factory.run()
    assert seen["calls"] == 2, seen
    assert "validator rejected the code" in str(seen["diagnostic"])
    assert evidence["tranches"][0]["status"] in ("verified", "failed")


def test_coverage_gate_requests_missing_stated_constructs(tmp_path):
    # A construct the intent states literally, absent from the generated suite,
    # must trigger exactly one bounded augmentation.
    intent = intent_dir(tmp_path)
    client = FakeClient([payload_tests()])
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    factory._literals_cache = ["ZT-REQUIRED-TOKEN"]
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    (test_dir / "test_existing.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8")
    replaced = factory._augment_tests_for_literals(
        "T1", test_dir, {"id": "T1"}, "technical", "{}", "nas", "verification",
        {"tranches": []})
    assert replaced is True
    assert client.calls == 1
    assert factory.stage_status["coverage:T1"] == "complete"


def test_coverage_gate_is_silent_when_constructs_are_covered(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([])
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    factory._literals_cache = ["ZT-COVERED"]
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    (test_dir / "test_cov.py").write_text(
        "def test_cov():\n    assert 'ZT-COVERED'\n", encoding="utf-8")
    assert factory._augment_tests_for_literals(
        "T1", test_dir, {"id": "T1"}, "technical", "{}", "nas", "verification",
        {"tranches": []}) is False
    assert client.calls == 0


def test_plan_file_is_used_instead_of_generating_one(tmp_path):
    intent = intent_dir(tmp_path)
    plan = {"tranches": [
        {"id": "T1", "goal": "foundation", "files": ["wordcount.py"],
         "depends_on": [],
         "readiness": {"inputs": ["none"], "outputs": ["module"],
                       "interfaces": ["main"], "dependencies": [],
                       "verification": ["unit"], "integration": ["cli"]}},
        {"id": "T2", "goal": "extend", "files": ["wordcount.py"],
         "depends_on": ["T1"]}]}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    client = FakeClient([])
    factory = Factory(intent, tmp_path / "out", client, plan_file=path)
    data = factory.stage_plan("technical", "verification", [])
    assert [t["id"] for t in data["tranches"]] == ["T1", "T2"]
    assert factory.stage_status["plan"] == "from_file"
    assert client.calls == 0


def test_plan_file_is_validated(tmp_path):
    intent = intent_dir(tmp_path)
    bad = {"tranches": [{"id": "T2", "goal": "x", "files": ["a.py"],
                         "depends_on": ["T1"]}]}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    factory = Factory(intent, tmp_path / "out", FakeClient([]), plan_file=path)
    with pytest.raises(FactoryError):
        factory.stage_plan("technical", "verification", [])


# --- outcome accounting and durable evidence (round 34) ---------------------

def test_evidence_separates_the_four_outcomes(tmp_path):
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), payload_tests(),
                         good_code()])
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    evidence = factory.run()
    outcomes = evidence["outcomes"]
    assert outcomes["artifact_acceptance"] == "not_run"
    assert outcomes["workflow_health"] in ("ok", "not_run", "failed")
    assert outcomes["verification_completeness"] in ("complete", "partial", "blocked")
    assert outcomes["release_eligibility"] in ("eligible_pending_independent",
                                              "not_eligible")
    assert set(outcomes) == {"artifact_acceptance", "workflow_health",
                             "verification_completeness", "release_eligibility"}


def test_unverified_build_is_not_release_eligible(tmp_path, monkeypatch):
    import code_factory.pipeline as pipeline_module
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response(), nas_response(),
                         technical_response(), verification_response(),
                         plan_response(), gap_response(), payload_tests(),
                         good_code()])
    real_ask = pipeline_module._ask

    def fake_ask(client_, prompt, *args, **kwargs):
        stage = str(kwargs.get("stage", ""))
        if stage.startswith("tests"):
            raise pipeline_module.FactoryError("suite unusable")
        return real_ask(client_, prompt, *args, **kwargs)

    monkeypatch.setattr(pipeline_module, "_ask", fake_ask)
    factory = Factory(intent, tmp_path / "out", client, max_tranches=1)
    evidence = factory.run()
    assert evidence["outcomes"]["release_eligibility"] == "not_eligible"


def test_crash_leaves_durable_evidence(tmp_path, monkeypatch):
    # Fault injection: a stage raises an unexpected exception. The run must
    # re-raise (behaviour unchanged) but leave an error evidence record behind.
    import code_factory.pipeline as pipeline_module
    intent = intent_dir(tmp_path)
    client = FakeClient([functional_response()])

    def boom(*args, **kwargs):
        raise RuntimeError("injected stage failure")

    monkeypatch.setattr(pipeline_module._ask, "boom", None, raising=False)
    monkeypatch.setattr(pipeline_module, "_ask", boom)
    factory = Factory(intent, tmp_path / "out", client)
    with pytest.raises(RuntimeError):
        factory.run()
    evidence_path = tmp_path / "out" / "07_evidence.json"
    assert evidence_path.is_file()
    record = json.loads(evidence_path.read_text(encoding="utf-8"))
    assert record["status"] == "error"
    assert "injected stage failure" in record["error"]
    assert record["outcomes"]["release_eligibility"] == "not_eligible"


def test_every_terminal_status_maps_to_a_definite_outcome(tmp_path):
    # The audit of round 34: the terminal set is enumerable, and each status must
    # map to a definite verification-completeness and release-eligibility value.
    intent = intent_dir(tmp_path)
    factory = Factory(intent, tmp_path / "out", FakeClient([]))
    cases = {
        "complete": ("complete", "eligible_pending_independent"),
        "unverified_test_conflict": ("complete", "not_eligible"),
        "unverified_tranches": ("partial", "not_eligible"),
        "failed": ("blocked", "not_eligible"),
        "failed_contract": ("blocked", "not_eligible"),
        "blocked_scope": ("blocked", "not_eligible"),
        "blocked_capability": ("blocked", "not_eligible"),
        "blocked_by_gap_analysis": ("blocked", "not_eligible"),
        "test_generation_blocked": ("partial", "not_eligible"),
        "contract_repair_ineffective": ("blocked", "not_eligible"),
        "stopped_after_plan": ("partial", "not_eligible"),
        "stopped_after_technical": ("partial", "not_eligible"),
        "stopped_after_nas": ("partial", "not_eligible"),
        "stopped_after_functional": ("partial", "not_eligible"),
        "stopped_after_verification": ("partial", "not_eligible"),
    }
    healthy = [{"status": "verified", "workflow": {"applicable": False},
                "lint": {"exit_code": 0}}]
    for status, (completeness, eligibility) in cases.items():
        outcomes = factory._outcomes(status, healthy)
        assert outcomes["verification_completeness"] == completeness, status
        assert outcomes["release_eligibility"] == eligibility, status
        assert outcomes["artifact_acceptance"] == "not_run"
