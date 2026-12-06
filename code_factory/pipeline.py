"""Executable pipeline for the general-purpose code factory."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from code_factory import corpus as corpus_mod
from code_factory import prompts
from code_factory.llm import LLMError

ARTIFACTS = {
    "functional_json": "01_functional.json",
    "functional_md": "01_functional_spec.md",
    "nas_json": "02_nas.json",
    "nas_md": "02_nas.md",
    "akm_json": "02_akm.json",
    "technical_json": "03_technical.json",
    "technical_md": "03_technical_spec.md",
    "verification_json": "04_verification.json",
    "verification_md": "04_verification_strategy.md",
    "plan": "05_plan.json",
    "gap_analysis": "05_gap_analysis.json",
    "gap_analysis_final": "05_gap_analysis_final.json",
    "plan_revision": "05_plan_revision.json",
    "implementation_plan_md": "05_implementation_plan.md",
    "traceability": "06_traceability.json",
    "evidence": "07_evidence.json",
    "report": "08_report.md",
    "summary": "SUMMARY.md",
    "questions": "questions_and_assumptions.md",
}
ALLOWED_TEST_EXT = {".py", ".json", ".txt", ".md", ".csv", ".yaml", ".yml"}
ALLOWED_CODE_EXT = {".py", ".json", ".toml", ".txt", ".md", ".cfg", ".ini",
                    ".csv", ".yaml", ".yml", ".pdf", ".html", ".htm", ".xml",
                    ".sql"}


class FactoryError(RuntimeError):
    pass


def _safe_rel(value: str, *, kind: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FactoryError(f"{kind} path must be a nonempty string")
    norm = value.replace("\\", "/").strip()
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        raise FactoryError(f"{kind} path must be relative: {value!r}")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise FactoryError(f"{kind} path escapes the workspace: {value!r}")
    suffix = Path(parts[-1]).suffix.lower() if parts else ""
    allowed = (None if kind == "fixture"
               else ALLOWED_TEST_EXT if kind == "test" else ALLOWED_CODE_EXT)
    if allowed is not None and suffix not in allowed:
        raise FactoryError(f"{kind} path has an unsupported extension: {value!r}")
    return "/".join(parts)


def _write(root: Path, rel: str, content: str) -> dict:
    path = (root / rel).resolve()
    root = root.resolve()
    if not str(path).startswith(str(root) + os.sep):
        raise FactoryError(f"path escapes root: {rel}")
    path.parent.mkdir(parents=True, exist_ok=True)
    data = content if isinstance(content, str) else json.dumps(content, indent=2)
    path.write_text(data, encoding="utf-8", newline="\n")
    return {"path": rel, "sha256": hashlib.sha256(data.encode("utf-8")).hexdigest(),
            "bytes": len(data.encode("utf-8"))}


def _ask(client, prompt_fn, *args, validator, stage: str) -> dict:
    system, user = prompt_fn(*args)
    last_error = None
    for _ in range(2):
        payload = client.complete_json(system, user)
        try:
            validator(payload)
            return payload
        except (FactoryError, KeyError, TypeError, ValueError) as exc:
            last_error = str(exc)
            user = user + f"\n\nYour previous JSON was invalid: {last_error}\nReturn corrected JSON only."
    raise FactoryError(f"{stage}: model produced invalid JSON twice: {last_error}")


def _require_keys(obj: dict, keys: list[str], stage: str) -> None:
    missing = [key for key in keys if key not in obj]
    if missing:
        raise FactoryError(f"{stage}: missing keys {missing}")


def _functional_valid(obj: dict) -> None:
    _require_keys(obj, ["project_name", "functional_description_markdown"], "functional")


def _nas_valid(obj: dict) -> None:
    _require_keys(obj, ["nas_markdown", "contracts", "akm"], "nas")


def _technical_valid(obj: dict) -> None:
    _require_keys(obj, ["technical_spec_markdown", "files"], "technical")
    if not isinstance(obj["files"], list) or not obj["files"]:
        raise FactoryError("technical: files must be a nonempty list")
    for item in obj["files"]:
        _safe_rel(item.get("path"), kind="code")


def _tranche_ready(tranche: dict) -> bool:
    readiness = tranche.get("readiness")
    if not isinstance(readiness, dict):
        return False
    return all(isinstance(readiness.get(key), list) and readiness[key]
               for key in ("inputs", "outputs", "verification"))


def _plan_valid(obj: dict) -> None:
    _require_keys(obj, ["tranches"], "plan")
    tranches = obj["tranches"]
    if not isinstance(tranches, list) or not tranches:
        raise FactoryError("plan: tranches must be a nonempty list")
    seen = set()
    for index, tranche in enumerate(tranches):
        _require_keys(tranche, ["id", "goal", "files"], "plan tranche")
        if tranche["id"] in seen:
            raise FactoryError("plan: duplicate tranche id")
        if any(dep not in seen for dep in tranche.get("depends_on", [])):
            raise FactoryError("plan: tranche depends on a later or unknown tranche")
        if "steps" in tranche and not isinstance(tranche["steps"], list):
            raise FactoryError("plan: steps must be a list")
        if index == 0 and not _tranche_ready(tranche):
            raise FactoryError("plan: first tranche must be implementation-ready")
        if index > 0 and tranche.get("readiness") is not None:
            if not isinstance(tranche["readiness"], dict):
                raise FactoryError("plan: readiness must be an object when present")
        seen.add(tranche["id"])


def _verification_valid(obj: dict) -> None:
    _require_keys(obj, ["verification_strategy_markdown", "requirement_checks"],
                  "verification")
    if not isinstance(obj["requirement_checks"], list):
        raise FactoryError("verification: requirement_checks must be a list")


def _calibrate_gaps(data: dict) -> dict:
    """Block only explicit contradictions/violations, not inferred omissions."""
    for gap in data.get("gaps", []):
        if gap.get("severity") != "blocking":
            continue
        detail = str(gap.get("detail", "")).lower()
        if not any(word in detail for word in ("contradict", "violates")):
            gap["severity"] = "material"
            gap["downgraded_from_blocking"] = True
    return data


def _gap_valid(obj: dict) -> None:
    _require_keys(obj, ["summary", "gaps"], "gap_analysis")
    if not isinstance(obj["gaps"], list):
        raise FactoryError("gap_analysis: gaps must be a list")
    for gap in obj["gaps"]:
        _require_keys(gap, ["id", "kind", "artifact", "detail", "recommendation",
                            "severity"], "gap_analysis gap")


def _tests_valid(obj: dict) -> None:
    _require_keys(obj, ["files"], "tests")
    if not isinstance(obj["files"], list) or not obj["files"]:
        raise FactoryError("tests: files must be a nonempty list")
    for item in obj["files"]:
        _safe_rel(item.get("path"), kind="test")
        if not isinstance(item.get("content"), str):
            raise FactoryError("tests: content must be a string")
        if str(item.get("path", "")).endswith(".py"):
            try:
                ast.parse(item["content"])
            except SyntaxError as exc:
                raise FactoryError(f"tests: generated test has invalid syntax: {exc}") from exc
            if re.search(r"^\s*(from|import)\s+conftest\b", item["content"], re.M):
                raise FactoryError("tests: do not import conftest as a module; "
                                   "use local helpers or fixtures")
            tree = ast.parse(item["content"])
            if not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and node.name.startswith("test_")
                       for node in ast.walk(tree)):
                raise FactoryError("tests: generated test file contains no "
                                   "test_* functions")


def _code_valid(obj: dict) -> None:
    _require_keys(obj, ["files"], "code")
    if not isinstance(obj["files"], list) or not obj["files"]:
        raise FactoryError("code: files must be a nonempty list")
    for item in obj["files"]:
        _safe_rel(item.get("path"), kind="code")
        if not isinstance(item.get("content"), str):
            raise FactoryError("code: content must be a string")


class Factory:
    def __init__(self, intent: Path, out: Path, client, *, max_repairs: int = 2,
                 max_tranches: int | None = None, stop_after: str = "build",
                 force: bool = False):
        self.intent = Path(intent).resolve()
        self.out = Path(out).resolve()
        self.client = client
        self.max_repairs = max_repairs
        self.max_tranches = max_tranches
        self.stop_after = stop_after
        self.force = force
        self.workspace = self.out / "workspace"
        self.tests_root = self.out / "tests"
        self.out.mkdir(parents=True, exist_ok=True)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.tests_root.mkdir(parents=True, exist_ok=True)
        self.test_runs: list[dict] = []
        self.tranches: list[dict] = []
        self.stage_status: dict[str, str] = {}
        self.corpus: dict = {}
        if hasattr(client, "on_attempt"):
            client.on_attempt = self._record_attempt

    def _record_attempt(self, attempt: dict, usage) -> None:
        """Persist spend evidence before later stages can fail."""
        line = json.dumps(attempt, sort_keys=True)
        with open(self.out / "model_attempts.jsonl", "a", encoding="utf-8",
                  newline="\n") as handle:
            handle.write(line + "\n")
        records = {
            "calls": usage.calls,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cost_usd": usage.cost_usd,
            "unknown_cost": usage.unknown_cost,
        }
        _write(self.out, "usage.json", json.dumps(records, indent=2, sort_keys=True))

    # ---- artifact helpers -------------------------------------------------
    def _path(self, key: str) -> Path:
        return self.out / ARTIFACTS[key]

    def _save_json(self, key: str, value: dict) -> None:
        _write(self.out, ARTIFACTS[key], json.dumps(value, indent=2, sort_keys=True))

    def _save_text(self, key: str, value: str) -> None:
        _write(self.out, ARTIFACTS[key], value)

    def _load(self, key: str) -> dict | None:
        path = self._path(key)
        if path.is_file() and not self.force:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                return None
        return None

    def _workspace_text(self, limit: int = 120_000) -> str:
        chunks, used = [], 0
        for path in sorted(self.workspace.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(self.workspace).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            piece = f"\n===== {rel} =====\n{text}\n"
            if used + len(piece) > limit:
                chunks.append(f"\n[workspace truncated at {limit} chars]\n")
                break
            chunks.append(piece)
            used += len(piece)
        return "".join(chunks)

    # ---- stages -----------------------------------------------------------
    def stage_inventory(self) -> dict:
        data = corpus_mod.analyze(self.intent)
        _write(self.out, "00_inventory.json",
               json.dumps(data["inventory"], indent=2, sort_keys=True))
        _write(self.out, "00_coverage.json",
               json.dumps(data["coverage"], indent=2, sort_keys=True))
        _write(self.out, "corpus/claims.json",
               json.dumps(data["claims"], indent=2, sort_keys=True))
        _write(self.out, "corpus/segments.jsonl",
               "\n".join(json.dumps(segment, sort_keys=True)
                         for segment in data["segments"]) + "\n")
        self.stage_status["inventory"] = "done"
        self.corpus = data
        return data

    def _write_questions(self, functional: dict) -> None:
        lines = ["# Questions and Assumptions", ""]
        sections = (
            ("Assumptions (explicitly labeled)", functional.get("assumptions", [])),
            ("Open questions", functional.get("open_questions", [])),
            ("Contradictions", functional.get("contradictions", [])),
        )
        for title, items in sections:
            lines += [f"## {title}", ""]
            if not items:
                lines.append("_None found._")
            for item in items:
                if isinstance(item, dict):
                    text = item.get("text") or str(item)
                    refs = item.get("between") or item.get("source_refs") or []
                    lines.append(f"- {text}" + (f" (refs: {', '.join(refs)})" if refs else ""))
                else:
                    lines.append(f"- {item}")
            lines.append("")
        self._save_text("questions", "\n".join(lines))

    def _apply_owner_decisions(self, functional: dict, corpus: dict) -> dict:
        owner = [claim["text"] for claim in corpus["claims"]
                 if claim["kind"] == "decision"
                 and claim.get("status") == "owner_approved"]
        if not owner:
            return functional

        def terms(text: str) -> set[str]:
            stop = {"the", "and", "are", "for", "not", "this", "with", "from",
                    "that", "fully", "per", "can", "must", "should", "may"}
            return {word.lower() for word in re.findall(r"[A-Za-z]{3,}", text)
                    if word.lower() not in stop}

        kept, resolved = [], []
        for question in functional.get("open_questions", []):
            qterms = terms(str(question))
            if any(len(qterms & terms(decision)) >= 2 for decision in owner):
                resolved.append(str(question))
            else:
                kept.append(question)
        if resolved:
            functional["open_questions"] = kept
            functional["owner_resolutions"] = resolved
        return functional

    def stage_functional(self, corpus: dict) -> dict:
        claims, omitted = corpus_mod.synthesis_claims(corpus)
        coverage = dict(corpus["coverage"])
        coverage["claims_included_in_synthesis"] = len(claims)
        coverage["claims_omitted_from_synthesis"] = omitted
        _write(self.out, "00_coverage.json",
               json.dumps(coverage, indent=2, sort_keys=True))
        cached = self._load("functional_json")
        if cached:
            self.stage_status["functional"] = "cached"
            cached = self._apply_owner_decisions(cached, corpus)
            self._save_json("functional_json", cached)
            self._write_questions(cached)
            return cached
        data = _ask(self.client, prompts.functional_from_claims, claims, coverage,
                    corpus["conflicts"],
                    corpus_mod.command_contracts(corpus["claims"]),
                    validator=_functional_valid, stage="functional")
        data = self._apply_owner_decisions(data, corpus)
        self._save_json("functional_json", data)
        self._save_text("functional_md", data["functional_description_markdown"])
        self._write_questions(data)
        self.stage_status["functional"] = "done"
        return data

    def active_context(self, functional: dict, corpus: dict | None = None) -> dict:
        """Current engineering authority, excluding rejected/superseded history."""
        requirements = []
        for req in functional.get("requirements", []):
            status = str(req.get("status", "")).upper()
            if status in ("REJECTED", "SUPERSEDED"):
                continue
            requirements.append(req)
        details = []
        if corpus:
            details = [
                {"id": claim["id"], "kind": claim["kind"], "text": claim["text"],
                 "source_refs": claim["source_refs"]}
                for claim in corpus["claims"]
                if claim["kind"] in ("spec_detail", "schema_evidence")
            ][:200]
        context = {
            "schema_version": 1,
            "project_name": functional.get("project_name"),
            "summary": functional.get("summary"),
            "goals": functional.get("goals", []),
            "users": functional.get("users", []),
            "workflows": functional.get("workflows", []),
            "requirements": requirements,
            "decisions": functional.get("decisions", []),
            "assumptions": functional.get("assumptions", []),
            "open_questions": functional.get("open_questions", []),
            "contradictions": functional.get("contradictions", []),
            "mvp_scope": functional.get("mvp_scope", []),
            "source_details": details,
            "history_note": ("Rejected and superseded statements remain in the "
                             "functional archive but are not active instructions. "
                             "source_details are exact source wording; do not rename "
                             "identifiers or change required/optional semantics."),
        }
        _write(self.out, "01_active_context.json",
               json.dumps(context, indent=2, sort_keys=True))
        return context

    def stage_nas(self, active_context_json: str) -> dict:
        cached = self._load("nas_json")
        if cached:
            self.stage_status["nas"] = "cached"
            return cached
        data = _ask(self.client, prompts.nas, active_context_json,
                    validator=_nas_valid, stage="nas")
        self._save_json("nas_json", data)
        self._save_text("nas_md", data["nas_markdown"])
        self._save_json("akm_json", data["akm"])
        self.stage_status["nas"] = "done"
        return data

    def stage_technical(self, active_context_json: str, nas_md: str) -> dict:
        cached = self._load("technical_json")
        if cached:
            self.stage_status["technical"] = "cached"
            return cached
        data = _ask(self.client, prompts.technical, active_context_json, nas_md,
                    validator=_technical_valid, stage="technical")
        self._save_json("technical_json", data)
        self._save_text("technical_md", data["technical_spec_markdown"])
        self.stage_status["technical"] = "done"
        return data

    def stage_verification(self, active_context_json: str, nas_md: str,
                           technical_md: str) -> dict:
        cached = self._load("verification_json")
        if cached:
            self.stage_status["verification"] = "cached"
            return cached
        data = _ask(self.client, prompts.verification, active_context_json, nas_md,
                    technical_md, validator=_verification_valid,
                    stage="verification")
        self._save_json("verification_json", data)
        self._save_text("verification_md", data["verification_strategy_markdown"])
        self.stage_status["verification"] = "done"
        return data

    def stage_plan(self, technical_md: str, verification_md: str,
                   files: list[dict]) -> dict:
        cached = self._load("plan")
        if cached:
            self.stage_status["plan"] = "cached"
            self._write_implementation_plan(cached)
            return cached
        data = _ask(self.client, prompts.plan, technical_md, verification_md, files,
                    validator=_plan_valid, stage="plan")
        self._save_json("plan", data)
        self._write_implementation_plan(data)
        self.stage_status["plan"] = "done"
        return data

    def _write_implementation_plan(self, plan: dict) -> None:
        lines = ["# Implementation Plan", "", "## Tranche graph", ""]
        for tranche in plan["tranches"]:
            deps = ", ".join(tranche.get("depends_on", [])) or "none"
            lines.append(f"- **{tranche['id']}** — {tranche['goal']} "
                         f"(depends on: {deps})")
        for tranche in plan["tranches"]:
            lines += ["", f"## {tranche['id']} — {tranche['goal']}", ""]
            refs = ", ".join(tranche.get("requirement_refs", [])) or "unspecified"
            lines.append(f"- Requirements: {refs}")
            lines.append(f"- Files: {', '.join(tranche.get('files', []))}")
            readiness = tranche.get("readiness") or {}
            if readiness:
                lines += ["", "Readiness:"]
                for key in ("inputs", "outputs", "interfaces", "dependencies",
                            "verification", "integration"):
                    values = readiness.get(key) or []
                    lines.append(f"- {key}: {', '.join(str(v) for v in values) or 'none'}")
            if tranche.get("steps"):
                lines += ["", "| Order | Build/test step | Verification |",
                          "|---|---|---|"]
                for step in tranche["steps"]:
                    lines.append(f"| {step.get('order', '')} | "
                                 f"{step.get('action', '')} | "
                                 f"{step.get('verify', '')} |")
            if tranche.get("acceptance"):
                lines += ["", "Acceptance:"]
                lines += [f"- {item}" for item in tranche["acceptance"]]
            if tranche.get("risks"):
                lines += ["", "Risks:"]
                lines += [f"- {item}" for item in tranche["risks"]]
        self._save_text("implementation_plan_md", "\n".join(lines) + "\n")

    def stage_gap_analysis(self, active_context_json: str, nas_md: str,
                           technical_md: str, plan: dict,
                           force: bool = False) -> dict:
        if not force:
            cached = self._load("gap_analysis")
            if cached:
                self.stage_status["gap_analysis"] = "cached"
                return cached
        data = _ask(self.client, prompts.gap_analysis, active_context_json,
                    nas_md, technical_md, plan, validator=_gap_valid,
                    stage="gap_analysis_final" if force else "gap_analysis")
        key = "gap_analysis_final" if force else "gap_analysis"
        data = _calibrate_gaps(data)
        self._save_json(key, data)
        self.stage_status[key] = "done"
        return data

    def stage_plan_revision(self, active_context_json: str, gap_data: dict,
                            technical_md: str, plan: dict) -> dict:
        data = _ask(self.client, prompts.revise_plan, active_context_json,
                    gap_data, technical_md, plan, validator=_plan_valid,
                    stage="plan_revision")
        self._save_json("plan_revision", data)
        self._save_json("plan", data)
        self._write_implementation_plan(data)
        self.stage_status["plan_revision"] = "done"
        return data

    def stage_traceability(self, functional: dict, nas: dict,
                           plan: dict) -> dict:
        requirements = functional.get("requirements", [])
        contracts = nas.get("contracts", [])
        nas_to_req: dict[str, list[str]] = {}
        for contract in contracts:
            nas_to_req[contract.get("id")] = list(contract.get("requirement_refs", []))
        tranches = plan.get("tranches", [])
        resolved = []
        for tranche in tranches:
            declared = list(tranche.get("requirement_refs", []))
            reqs: list[str] = []
            for ref in declared:
                if ref in nas_to_req:
                    reqs.extend(nas_to_req[ref])
                else:
                    reqs.append(ref)
            resolved.append({"id": tranche["id"],
                             "declared_refs": declared,
                             "requirement_refs": sorted(set(reqs)),
                             "files": tranche.get("files", []),
                             "steps": tranche.get("steps", [])})
        data = {
            "requirements": requirements,
            "nas_contracts": contracts,
            "tranches": resolved,
            "gaps": {
                "requirements_without_nas": [
                    r.get("id") for r in requirements
                    if not any(r.get("id") in c.get("requirement_refs", [])
                               for c in contracts)],
                "requirements_without_tranche": [
                    r.get("id") for r in requirements
                    if not any(r.get("id") in item["requirement_refs"]
                               for item in resolved)],
            },
        }
        self._save_json("traceability", data)
        return data

    # ---- tranche build ----------------------------------------------------
    def _run_tests(self) -> dict:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["FACTORY_WORKSPACE"] = str(self.workspace)
        env["FACTORY_OUT"] = str(self.out)
        try:
            collect = subprocess.run(
                [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests"],
                cwd=str(self.out), env=env, capture_output=True, text=True,
                timeout=120, check=False)
            if collect.returncode != 0:
                run = {"exit_code": collect.returncode, "timed_out": False,
                       "collection_error": True, "stdout": collect.stdout,
                       "stderr": collect.stderr, "kind": "test_collection"}
                self.test_runs.append(run)
                return run
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests"],
                cwd=str(self.out), env=env, capture_output=True, text=True,
                timeout=300, check=False)
        except subprocess.TimeoutExpired as exc:
            run = {"exit_code": None, "timed_out": True,
                   "stdout": (exc.stdout or b"").decode("utf-8", "replace")
                   if isinstance(exc.stdout, bytes) else (exc.stdout or ""),
                   "stderr": "pytest timed out"}
        else:
            run = {"exit_code": proc.returncode, "timed_out": False,
                   "stdout": proc.stdout, "stderr": proc.stderr}
        run["at_utc"] = __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime())
        run["kind"] = "tests"
        self.test_runs.append(run)
        return run

    def _run_workflow(self, technical: dict) -> dict:
        workflow = technical.get("workflow") if isinstance(technical.get("workflow"), dict) else None
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if workflow:
            argv = workflow.get("argv")
            if (not isinstance(argv, list) or len(argv) < 2
                    or argv[0] != "-m" or not all(isinstance(a, str) for a in argv)):
                return {"applicable": False, "reason": "declared workflow argv is invalid",
                        "exit_code": None, "stdout": "", "stderr": ""}
            module = argv[1]
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module):
                return {"applicable": False, "reason": "workflow module is not safe",
                        "exit_code": None, "stdout": "", "stderr": ""}
            for arg in argv[2:]:
                if arg.startswith("/") or ".." in arg.replace("\\", "/").split("/"):
                    return {"applicable": False, "reason": "workflow argument escapes",
                            "exit_code": None, "stdout": "", "stderr": ""}
            working = self.out / "workflow"
            working.mkdir(parents=True, exist_ok=True)
            fixtures = workflow.get("fixtures") if isinstance(workflow.get("fixtures"), dict) else {}
            for name, content in fixtures.items():
                rel = _safe_rel(str(name), kind="fixture")
                if not isinstance(content, str) or len(content) > 20000:
                    return {"applicable": False, "reason": "workflow fixture invalid",
                            "exit_code": None, "stdout": "", "stderr": ""}
                _write(working, rel, content)
            try:
                proc = subprocess.run([sys.executable, *argv], cwd=str(working), env=env,
                                      capture_output=True, text=True, timeout=60,
                                      check=False)
                return {"applicable": True, "argv": [sys.executable, *argv],
                        "exit_code": proc.returncode,
                        "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:],
                        "expected": workflow.get("expected"),
                        "limited": bool(workflow.get("limited"))}
            except subprocess.TimeoutExpired:
                return {"applicable": False,
                        "reason": "workflow did not terminate; not a valid workflow",
                        "argv": [sys.executable, *argv],
                        "exit_code": None, "stdout": "", "stderr": "workflow timed out"}

        runtime = technical.get("runtime") or {}
        entry = str(runtime.get("entrypoint") or "")
        match = re.search(r"-m\s+([A-Za-z_][A-Za-z0-9_.]*)", entry)
        if not match:
            return {"applicable": False, "reason": "no workflow or module entrypoint declared",
                    "exit_code": None, "stdout": "", "stderr": ""}
        module = match.group(1)
        try:
            proc = subprocess.run([sys.executable, "-m", module, "--help"],
                                  cwd=str(self.workspace), env=env,
                                  capture_output=True, text=True, timeout=60,
                                  check=False)
            if proc.returncode != 0:
                return {"applicable": False,
                        "reason": "no declared workflow; fallback --help failed",
                        "exit_code": proc.returncode, "stdout": proc.stdout[-2000:],
                        "stderr": proc.stderr[-2000:]}
            return {"applicable": True, "argv": [sys.executable, "-m", module, "--help"],
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:]}
        except subprocess.TimeoutExpired:
            return {"applicable": True, "argv": [sys.executable, "-m", module, "--help"],
                    "exit_code": None, "stdout": "", "stderr": "workflow timed out"}

    def _run_lint(self) -> dict:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        try:
            proc = subprocess.run([sys.executable, "-m", "compileall", "-q", "."],
                                  cwd=str(self.workspace), env=env,
                                  capture_output=True, text=True, timeout=120,
                                  check=False)
            return {"tool": "python -m compileall", "exit_code": proc.returncode,
                    "stdout": proc.stdout[-3000:], "stderr": proc.stderr[-3000:]}
        except subprocess.TimeoutExpired:
            return {"tool": "python -m compileall", "exit_code": None,
                    "stdout": "", "stderr": "lint timed out"}

    def _append_lesson(self, lesson: dict) -> None:
        path = self.out / "06_lessons.jsonl"
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(lesson, sort_keys=True) + "\n")

    def _ensure_test_packages(self, test_dir: Path) -> None:
        """Make each tranche test tree a unique pytest package."""
        folders = [self.tests_root, test_dir]
        for path in test_dir.rglob("*"):
            if path.is_dir() and "__pycache__" not in path.parts:
                folders.append(path)
        for folder in folders:
            init = folder / "__init__.py"
            if not init.exists():
                _write(folder, "__init__.py", "")

    def _code_signature(self) -> str:
        digest = hashlib.sha256()
        for path in sorted(self.workspace.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                digest.update(path.relative_to(self.workspace).as_posix().encode())
                digest.update(path.read_bytes())
        return digest.hexdigest()

    def _audit_test_scope(self, test_dir: Path, active_context_json: str) -> dict:
        """Record test-scope and contract-token observations conservatively."""
        try:
            context = json.loads(active_context_json)
        except json.JSONDecodeError:
            context = {}
        details = [d.get("text", "") for d in context.get("source_details", [])]
        contract_keys = set()
        for text in details:
            contract_keys.update(re.findall(r'"([A-Za-z_][A-Za-z0-9_-]*)"\s*:',
                                            text))
        contents = {}
        for path in sorted(test_dir.rglob("*.py")):
            if "__init__" in path.name:
                continue
            contents[path.relative_to(test_dir).as_posix()] = path.read_text(
                encoding="utf-8")
        private = []
        path_joins = []
        for name, text in contents.items():
            for match in re.finditer(
                    r"from\s+[\w\.]+\s+import\s+([^\n]+)", text):
                for symbol in match.group(1).split(","):
                    symbol = symbol.strip().split()[0] if symbol.strip() else ""
                    if symbol.startswith("_") and not symbol.startswith("__"):
                        private.append({"file": name, "symbol": symbol})
            if "os.path.join" in text or "os.sep" in text:
                path_joins.append(name)
        combined = "\n".join(contents.values())
        missing = sorted(key for key in contract_keys if key not in combined)
        report = {
            "contract_keys": sorted(contract_keys),
            "contract_keys_missing_from_tests": missing,
            "private_helper_tests": private,
            "platform_path_assumptions": path_joins,
            "note": ("Observations only. Private unit tests are allowed; token "
                     "presence does not prove behavioral coverage."),
        }
        _write(test_dir, "SCOPE_REPORT.json",
               json.dumps(report, indent=2, sort_keys=True))
        if missing or private or path_joins:
            self._progress(f"{test_dir.name}: scope audit "
                           f"{len(missing)} missing contract token(s), "
                           f"{len(private)} private-helper test(s), "
                           f"{len(path_joins)} path assumption(s)")
        return report

    def build_tranche(self, tranche: dict, technical: dict,
                      active_context_json: str, nas_md: str,
                      verification_md: str, plan: dict) -> dict:
        technical_md = technical["technical_spec_markdown"]
        tid = tranche["id"]
        if not _tranche_ready(tranche):
            raise FactoryError(f"{tid} is not implementation-ready: inputs, "
                               "outputs and verification are required before coding")
        test_dir = self.tests_root / tid
        test_dir.mkdir(parents=True, exist_ok=True)
        test_files = []
        for path in sorted(test_dir.rglob("*.py")):
            rel = path.relative_to(test_dir).as_posix()
            if rel.endswith("__init__.py"):
                continue
            test_files.append(rel)
        if not test_files:
            data = _ask(self.client, prompts.tests, tranche, technical_md,
                        active_context_json, nas_md, verification_md, plan,
                        ["contract", "negative", "integration"],
                        validator=_tests_valid, stage=f"tests:{tid}")
            for item in data["files"]:
                rel = _safe_rel(item["path"], kind="test")
                _write(test_dir, rel, item["content"])
            _write(test_dir, "TEST_PLAN.md", data.get("test_plan_markdown", ""))
            test_files = [item["path"] for item in data["files"]]
            self._ensure_test_packages(test_dir)
        self._audit_test_scope(test_dir, active_context_json)
        self.stage_status[f"tests:{tid}"] = "done"
        test_payload = [
            {"path": rel, "content": (test_dir / rel).read_text(encoding="utf-8")}
            for rel in test_files]

        existing = self._workspace_text()
        code = _ask(self.client, prompts.code, tranche, technical_md, test_payload,
                    existing, validator=_code_valid, stage=f"code:{tid}")
        self._write_code(code["files"])

        result = self._run_tests()
        repairs = 0
        stagnated = False
        if result.get("collection_error"):
            self._progress(f"{tid}: pytest collection failed; not repairing code")
        while (result["exit_code"] != 0 and not result.get("collection_error")
               and repairs < self.max_repairs):
            repairs += 1
            before = self._code_signature()
            failure = (result["stdout"] + "\n" + result["stderr"])[-12000:]
            repaired = _ask(self.client, prompts.repair, tranche, technical_md,
                            failure, self._workspace_text(),
                            validator=_code_valid, stage=f"repair:{tid}:{repairs}")
            self._write_code(repaired["files"])
            result = self._run_tests()
            if result["exit_code"] != 0 and self._code_signature() == before:
                stagnated = True
                self._progress(f"{tid}: repair {repairs} produced no code change; "
                               "stopping repair loop")
                break
        test_ok = result["exit_code"] == 0
        workflow = self._run_workflow(technical)
        lint = self._run_lint()
        workflow_ok = (not workflow.get("applicable")
                       or workflow.get("exit_code") == 0
                       or workflow.get("limited"))
        lint_ok = lint.get("exit_code") == 0
        status = "verified" if (test_ok and workflow_ok and lint_ok) else "failed"
        if status == "verified":
            classification = "none"
        elif result.get("collection_error"):
            classification = "test_collection_defect"
        elif not test_ok and workflow.get("applicable") and workflow.get("exit_code") == 0:
            classification = "test_defect_possible"
        elif test_ok and not workflow_ok:
            classification = "workflow_defect_possible"
        elif test_ok and not lint_ok:
            classification = "lint_or_maintainability_defect"
        elif not test_ok:
            classification = "implementation_or_design_defect"
        else:
            classification = "unclassified"
        lesson = {
            "tranche": tid,
            "status": status,
            "classification": classification,
            "stagnated": stagnated,
            "repairs": repairs,
            "test_exit": result["exit_code"],
            "workflow_exit": workflow.get("exit_code"),
            "lint_exit": lint.get("exit_code"),
            "lesson": (
                "passed on first attempt" if status == "verified" and repairs == 0 else
                f"required {repairs} repair(s); inspect preserved test output" if repairs else
                f"verification failed ({classification})"),
        }
        self._append_lesson(lesson)
        return {"id": tid, "goal": tranche["goal"], "status": status,
                "classification": classification, "stagnated": stagnated,
                "repairs": repairs, "test_files": test_files,
                "last_exit_code": result["exit_code"],
                "workflow": workflow, "lint": lint}

    def _write_code(self, files: list[dict]) -> list[dict]:
        written = []
        for item in files:
            rel = _safe_rel(item["path"], kind="code")
            written.append(_write(self.workspace, rel, item["content"]))
        return written

    # ---- orchestration ----------------------------------------------------
    def _progress(self, message: str) -> None:
        path = self.out / "progress.jsonl"
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({"utc": __import__("time").strftime(
                "%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
                "message": message}, sort_keys=True) + "\n")
        print(f"[factory] {message}", file=sys.stderr, flush=True)

    def run(self) -> dict:
        progress = self.out / "progress.jsonl"
        if progress.is_file():
            progress.unlink()
        corpus = self.stage_inventory()
        self._progress(f"inventory: {corpus['coverage']['files_discovered']} files, "
                       f"{corpus['coverage']['segments']} segments, "
                       f"{corpus['coverage']['claims']} claims")
        if not corpus["claims"]:
            raise FactoryError("intent corpus produced no extractable claims")
        functional = self.stage_functional(corpus)
        self._progress("functional description synthesized from claims")
        active = self.active_context(functional, corpus)
        active["command_contracts"] = corpus_mod.command_contracts(corpus["claims"])
        _write(self.out, "01_active_context.json",
               json.dumps(active, indent=2, sort_keys=True))
        self._progress(f"active context: {len(active['requirements'])} requirements; "
                       "rejected/superseded material excluded from active prompts")
        active_json = json.dumps(active, indent=2, sort_keys=True)
        if self.stop_after == "functional":
            return self._finish("stopped_after_functional")
        nas = self.stage_nas(active_json)
        self._progress("NAS/AKM produced")
        if self.stop_after == "nas":
            return self._finish("stopped_after_nas")
        technical = self.stage_technical(active_json, nas["nas_markdown"])
        self._progress("high-level technical design produced")
        if self.stop_after == "technical":
            return self._finish("stopped_after_technical")
        verification = self.stage_verification(
            active_json, nas["nas_markdown"], technical["technical_spec_markdown"])
        self._progress("verification strategy produced before construction planning")
        if self.stop_after == "verification":
            return self._finish("stopped_after_verification")
        plan = self.stage_plan(technical["technical_spec_markdown"],
                               verification["verification_strategy_markdown"],
                               technical["files"])
        self.stage_traceability(functional, nas, plan)
        gaps = self.stage_gap_analysis(active_json, nas["nas_markdown"],
                                       technical["technical_spec_markdown"], plan)
        material = [g for g in gaps.get("gaps", [])
                    if g.get("severity") in ("blocking", "material")]
        if material:
            self._progress(f"gap analysis: {len(material)} material/blocking gap(s); "
                           "performing one bounded plan revision")
            plan = self.stage_plan_revision(active_json, gaps,
                                            technical["technical_spec_markdown"], plan)
            gaps = self.stage_gap_analysis(active_json, nas["nas_markdown"],
                                           technical["technical_spec_markdown"],
                                           plan, force=True)
        blocking = [g for g in gaps.get("gaps", [])
                    if g.get("severity") == "blocking"]
        if blocking:
            self._progress(f"gap analysis: {len(blocking)} blocking gap(s) after "
                           "revision; stopping before construction")
            return self._finish("blocked_by_gap_analysis")
        self._progress(f"gap analysis: {len(gaps.get('gaps', []))} gap(s), "
                       "none blocking")
        self._progress(f"implementation plan: {len(plan['tranches'])} tranches")
        if self.stop_after == "plan":
            return self._finish("stopped_after_plan")

        tranches = plan["tranches"][: self.max_tranches] if self.max_tranches else plan["tranches"]
        results = []
        for tranche in tranches:
            self._progress(f"{tranche['id']}: starting")
            outcome = self.build_tranche(tranche, technical, active_json,
                                         nas["nas_markdown"],
                                         verification["verification_strategy_markdown"],
                                         plan)
            self._progress(f"{tranche['id']}: {outcome['status']} "
                           f"(tests {outcome['last_exit_code']}, workflow "
                           f"{outcome['workflow'].get('exit_code')}, lint "
                           f"{outcome['lint'].get('exit_code')})")
            results.append(outcome)
            if outcome["status"] != "verified":
                return self._finish("failed", tranches=results)
        return self._finish("complete", tranches=results)

    def _finish(self, status: str, tranches: list[dict] | None = None) -> dict:
        evidence = {
            "status": status,
            "intent_root": str(self.intent),
            "out_root": str(self.out),
            "stage_status": self.stage_status,
            "tranches": tranches or [],
            "test_runs": self.test_runs,
            "usage": self.client.usage.__dict__,
            "workspace_files": [
                {"path": p.relative_to(self.workspace).as_posix(),
                 "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in sorted(self.workspace.rglob("*"))
                if p.is_file() and "__pycache__" not in p.parts
            ],
        }
        self._save_json("evidence", evidence)
        self._save_text("report", self._report(status, tranches or []))
        self._save_text("summary", self._summary(status, tranches or []))
        return evidence

    def _summary(self, status: str, tranches: list[dict]) -> str:
        lines = ["# Delivery Summary", "",
                 f"- Status: **{status}**",
                 f"- Intent: `{self.intent.name}`",
                 f"- Model calls: {self.client.usage.calls}",
                 f"- Reported cost: ${self.client.usage.cost_usd:.4f}"
                 + (" (unknown reported)" if self.client.usage.unknown_cost else "")]
        if tranches:
            lines += ["", "## Verified capability", ""]
            for item in tranches:
                workflow = item.get("workflow") or {}
                lines.append(f"- **{item['id']}** — {item['status']}; tests exit "
                             f"`{item['last_exit_code']}`, workflow exit "
                             f"`{workflow.get('exit_code')}`, repairs {item['repairs']}")
            last = tranches[-1]
            stdout = (last.get("workflow") or {}).get("stdout", "")
            if stdout:
                lines += ["", "Representative workflow output:", "",
                          "```text", stdout.strip()[:1500], "```"]
        files = [p.relative_to(self.workspace).as_posix()
                 for p in sorted(self.workspace.rglob("*"))
                 if p.is_file() and "__pycache__" not in p.parts]
        lines += ["", f"## Files ({len(files)})", ""]
        lines += [f"- `{name}`" for name in files[:30]]
        if status != "complete":
            lines += ["", "## Next", "",
                      "The run stopped before full completion; inspect "
                      "`08_report.md` and preserved test output."]
        gap_data = self._load("gap_analysis") or {}
        gaps = gap_data.get("gaps", [])
        if gaps:
            material = [g for g in gaps if g.get("severity") in ("blocking", "material")]
            lines += ["", "## Design gaps", "",
                      f"{len(gaps)} gap(s); {len(material)} material or blocking."]
            for gap in material[:5]:
                lines.append(f"- `{gap.get('id')}`: {gap.get('detail')} "
                             f"→ {gap.get('recommendation')}")
        return "\n".join(lines) + "\n"

    def _report(self, status: str, tranches: list[dict]) -> str:
        lines = [
            "# Code Factory Run Report",
            "",
            f"- Status: `{status}`",
            f"- Intent: `{self.intent}`",
            f"- Output: `{self.out}`",
            f"- Model calls: {self.client.usage.calls}",
            f"- Reported cost USD: {self.client.usage.cost_usd:.6f}",
            f"- Unknown cost: {self.client.usage.unknown_cost}",
            "",
            "## Stage artifacts",
            "",
        ]
        for key in ("inventory", "functional_md", "nas_md", "akm_json",
                    "technical_md", "verification_md", "implementation_plan_md",
                    "traceability", "plan", "gap_analysis"):
            path = self.out / (ARTIFACTS.get(key, "00_inventory.json"))
            if path.is_file():
                lines.append(f"- `{path.name}`")
        for name in ("00_coverage.json", "corpus/claims.json", "06_lessons.jsonl"):
            if (self.out / name).is_file():
                lines.append(f"- `{name}`")
        gap_data = self._load("gap_analysis") or {}
        gaps = gap_data.get("gaps", [])
        lines += ["", "## Gap analysis", "",
                  f"- Gaps recorded: {len(gaps)}"]
        if gap_data.get("summary"):
            lines.append(f"- Summary: {gap_data['summary']}")
        for gap in gaps:
            lines.append(f"- `{gap.get('id')}` [{gap.get('severity')}] "
                         f"{gap.get('artifact')}: {gap.get('detail')} "
                         f"→ {gap.get('recommendation')}")
        lines += ["", "## Tranches", ""]
        if tranches:
            for item in tranches:
                workflow = item.get("workflow") or {}
                lint = item.get("lint") or {}
                lines.append(f"- `{item['id']}`: {item['status']} "
                             f"(repairs {item['repairs']}, test exit {item['last_exit_code']}, "
                             f"workflow exit {workflow.get('exit_code')}, "
                             f"lint exit {lint.get('exit_code')}"
                             + (", stagnated" if item.get("stagnated") else "") + ")")
        else:
            lines.append("_No tranche was built in this run._")
        lines += ["", "## Test runs", ""]
        for run in self.test_runs:
            lines.append(f"- exit `{run['exit_code']}`, timeout `{run['timed_out']}`")
        lines += ["", "## Files", ""]
        for path in sorted(self.workspace.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                lines.append(f"- `{path.relative_to(self.workspace).as_posix()}`")
        return "\n".join(lines) + "\n"
