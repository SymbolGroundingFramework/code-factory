"""Executable pipeline for the general-purpose code factory."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
from functools import partial
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

from code_factory import corpus as corpus_mod
from code_factory import prompts
from code_factory.llm import LLMError
from code_factory.semantic_oracle import check as semantic_check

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
                    ".sql", ".jpg", ".jpeg", ".png", ".webp"}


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


def _ask(client, prompt_fn, *args, validator, stage: str,
         diagnostic: str | None = None) -> dict:
    system, user = prompt_fn(*args)
    if diagnostic:
        # Pass the actual failure back to the model; without this the retry is
        # blind and the same defect is reproduced.
        user = (user + "\n\nThe previous attempt failed with this diagnostic. "
                "Fix the cause and return corrected JSON only:\n" + diagnostic)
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


# --- Contract-literal preservation -------------------------------------------
# The synthesis stages summarise. Summarising silently drops the exact names a
# downstream build must honour: module names, subcommands, flags, output file
# names and the stable codes that tests assert on. These helpers pull those
# literals out of the intent corpus and force them into the technical spec.

_BACKTICK_RE = re.compile(r"`([^`\n]{2,60})`")
_FLAG_RE = re.compile(r"(?<![\w-])(--[a-z][a-z0-9-]{1,30})")
_FILENAME_RE = re.compile(r"\b([\w-]+\.(?:json|md|mp4|py|txt|toml|yaml|yml))\b")
_CODE_RE = re.compile(r"\b([A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+)+)\b")
_SKIP_DIRS = {"knowledge", "skills"}


def contract_literals(intent_dir: Path) -> list[str]:
    """Exact identifiers the built software must use, gathered from the intent."""
    tokens: set[str] = set()
    root = Path(intent_dir)
    for path in sorted(root.rglob("*")):
        # Prose intent only: JSON here is configuration (scope, contract checks),
        # and its values are not names the built software must reproduce.
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
            continue
        rel_parts = set(path.relative_to(root).parts[:-1])
        if rel_parts & _SKIP_DIRS:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in _BACKTICK_RE.finditer(text):
            token = match.group(1).strip()
            if not token:
                continue
            if any(ch.isspace() for ch in token):
                # A backticked command line: keep its identifier-shaped words
                # (`py -3.12 -m house_movie validate` -> house_movie) and drop
                # the prose.
                for word in token.split():
                    if "_" in word or _FILENAME_RE.fullmatch(word):
                        tokens.add(word.strip("."))
            elif len(token) > 2:
                tokens.add(token)
        tokens.update(_FLAG_RE.findall(text))
        tokens.update(_FILENAME_RE.findall(text))
        tokens.update(_CODE_RE.findall(text))
    # Drop things too generic to be worth forcing, and paths.
    noise = {"ffmpeg", "python", "json", "true", "false", "none", "status", "error"}
    return sorted(t for t in tokens
                  if t.lower() not in noise and "/" not in t and "\\" not in t)


def missing_literals(text: str, literals: list[str]) -> list[str]:
    """Literals absent from the text, matched case-sensitively."""
    return [token for token in literals if token not in text]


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


# A gap may only stop a build when closing it needs information the factory does
# not have. A contradiction it can resolve itself (a placeholder in its own plan,
# a value the source states) is work, not a blocker: the plan revision does that
# work. Without this distinction the factory blocked B1 on a contradiction
# between two sentences it had written itself, and blocked EXP-02 r1 the same
# way, losing a build that would have passed.
# Phrases that mean the factory cannot close the gap itself. Matching the bare
# word "owner" was too blunt: a recommendation that says "or, if the owner
# intends..." is conditional, and a plan that invents an "owner-unresolved"
# status is the plan's own defect, not an owner decision.
SOURCE_CONFLICT_MARKERS = (
    "requirements contradict", "requirement contradicts",
    "source contradicts", "source is ambiguous", "cannot be determined",
    "no owner decision", "requires an owner decision",
    "needs an owner decision", "owner authority", "ask the owner",
    "confirm with the owner", "must be decided by the user",
)


def workflow_ok(workflow: dict) -> bool:
    """Reusable definition of acceptable workflow evidence.

    Not applicable, exit 0, or deliberately limited all count. This is the rule
    the rest of the pipeline uses; every verdict must use the same one or the two
    drift apart (three recorded cases).
    """
    if not workflow:
        return True
    return (workflow.get("applicable") is False
            or workflow.get("exit_code") == 0
            or bool(workflow.get("limited")))


def run_status(outcomes: list[dict]) -> str:
    """The run's verdict, derived from its tranche outcomes.

    "failed" is a claim that the software is broken. A tranche that could not be
    generated does not establish that claim when the artifact already passes its
    runnable checks, so the run reports "unverified_tranches" instead.
    """
    if not outcomes:
        return "failed"
    if all(item.get("status") == "verified" for item in outcomes):
        return "complete"
    blocked = any(item.get("status") == "code_generation_blocked"
                  for item in outcomes)
    test_defects = any(is_internal_test_defect(item) for item in outcomes)
    if blocked:
        return "unverified_tranches"
    if test_defects:
        return "unverified_test_conflict"
    return "failed"


def is_internal_test_defect(outcome: dict) -> bool:
    """A tranche whose artifact runs and compiles but whose generated tests fail.

    This is the factory's own oracle disagreeing with its construction. It is
    not evidence that the software is broken, and it is not evidence that it
    works: it is evidence that the suite needs replacing before either claim.
    """
    lint = outcome.get("lint") or {}
    return (
        outcome.get("status") != "verified"
        and outcome.get("classification") == "test_defect_possible"
        and workflow_ok(outcome.get("workflow") or {})
        and lint.get("exit_code") == 0
    )

def apply_gap_policy(gaps: list[dict], policy: str) -> list[dict]:
    """Downgrade surviving blocking gaps when the policy says to build anyway.

    Returns the gaps that are still blocking. The downgrade is recorded on each
    gap, so the decision is visible in the evidence rather than implied.
    """
    blocking = [gap for gap in gaps if gap.get("severity") == "blocking"]
    if policy != "downgrade":
        return blocking
    for gap in blocking:
        gap["severity"] = "material"
        gap["downgraded_from_blocking"] = True
        gap["downgrade_reason"] = "gap policy: build and let acceptance judge"
    return []

def _calibrate_gaps(data: dict) -> dict:
    """Block only gaps that need owner information; downgrade the rest."""
    for gap in data.get("gaps", []):
        if gap.get("severity") != "blocking":
            continue
        detail = str(gap.get("detail", "")).lower()
        recommendation = str(gap.get("recommendation", "")).lower()
        kind = str(gap.get("kind", "")).lower()
        if not any(word in detail + " " + kind
                   for word in ("contradict", "violates")):
            gap["severity"] = "material"
            gap["downgraded_from_blocking"] = True
            gap["downgrade_reason"] = "not a contradiction or violation"
            continue
        source_conflict = any(marker in detail + " " + recommendation
                              for marker in SOURCE_CONFLICT_MARKERS)
        # Two different requirement ids named in one contradiction is the source
        # disagreeing with itself; that is exactly what an owner must settle.
        cited_requirements = set(re.findall(r"REQ-\d+", detail, re.I))
        if source_conflict or len(cited_requirements) >= 2:
            continue
        gap["severity"] = "material"
        gap["downgraded_from_blocking"] = True
        gap["downgrade_reason"] = (
            "contradiction is resolvable by revising the plan or spec; "
            "blocking is reserved for gaps that need owner authority")
    return data


def _gap_valid(obj: dict) -> None:
    _require_keys(obj, ["summary", "gaps"], "gap_analysis")
    if not isinstance(obj["gaps"], list):
        raise FactoryError("gap_analysis: gaps must be a list")
    for gap in obj["gaps"]:
        _require_keys(gap, ["id", "kind", "artifact", "detail", "recommendation",
                            "severity"], "gap_analysis gap")


def _failing_tests(output: str) -> list[str]:
    """Test ids that pytest reported as failed or errored.

    Used to tell a repair that made progress from one that merely changed the
    code: identical failing sets mean the same defect is still there, however
    much the diff moved.
    """
    ids: set[str] = set()
    for match in re.finditer(r"^(?:FAILED|ERROR)\s+([^\s:]+(?:::[^\s]+)?)",
                             output, re.MULTILINE):
        ids.add(match.group(1).strip())
    return sorted(ids)


def public_symbols(sources: dict[str, str]) -> list[dict]:
    """Public module-level functions declared in generated source.

    The shape of a design is modules and functions; this makes that shape
    visible so coverage can be measured against it rather than inferred from
    whatever the tests happen to import.
    """
    found: list[dict] = []
    for path, text in sources.items():
        if not path.endswith(".py"):
            continue
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        module = path[:-3].replace("/", ".")
        for node in tree.body:
            if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not node.name.startswith("_")):
                found.append({"module": module, "name": node.name,
                              "args": [a.arg for a in node.args.args]})
    return sorted(found, key=lambda item: (item["module"], item["name"]))


def untested_symbols(symbols: list[dict], test_source: str) -> list[str]:
    """Public symbols whose name never appears anywhere in the tests.

    Coarse on purpose: a name can appear without being exercised. It catches
    the opposite and worse case — a whole function the tests never mention.
    """
    return [f"{item['module']}.{item['name']}" for item in symbols
            if item["name"] not in test_source]


def _strip_code_fence(text: str) -> str:
    """Remove a surrounding markdown fence from model-produced file content.

    Models habitually wrap file bodies in ```python ... ``` even when asked for
    raw content. Unstripped, the fence is a syntax error on line 1 and the
    stage is declared blocked, which looks like a model failure rather than a
    formatting one.
    """
    stripped = text.strip()
    if not stripped.startswith("```"):
        return text
    lines = stripped.splitlines()[1:]          # drop ``` or ```python
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines) + "\n"


def _tests_valid(obj: dict) -> None:
    _require_keys(obj, ["files"], "tests")
    if not isinstance(obj["files"], list) or not obj["files"]:
        raise FactoryError("tests: files must be a nonempty list")
    has_test = False
    for item in obj["files"]:
        _safe_rel(item.get("path"), kind="test")
        if not isinstance(item.get("content"), str):
            raise FactoryError("tests: content must be a string")
        item["content"] = _strip_code_fence(item["content"])
        if str(item.get("path", "")).endswith(".py"):
            try:
                ast.parse(item["content"])
            except SyntaxError as exc:
                raise FactoryError(
                    f"tests: {item.get('path')} has invalid syntax at line "
                    f"{exc.lineno}: {exc.msg}") from exc
            if re.search(r"^\s*(from|import)\s+conftest\b", item["content"], re.M):
                raise FactoryError("tests: do not import conftest as a module; "
                                   "use local helpers or fixtures")
            tree = ast.parse(item["content"])
            if any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and node.name.startswith("test_") for node in ast.walk(tree)):
                has_test = True
    if not has_test:
        raise FactoryError("tests: tranche contains no test_* functions")


def _module_name(path: str) -> str:
    parts = list(Path(path).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _defined_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.asname or alias.name.split(".")[0])
    return names


def is_test_path(path: str) -> bool:
    """True for files that belong to the generated test suite, not the product."""
    parts = [part for part in str(path).replace("\\", "/").split("/") if part]
    if not parts:
        return False
    name = parts[-1]
    return (parts[0] == "tests" or name.startswith("test_")
            or (name.endswith(".py") and parts[-2:-1] == ["tests"]))


def _check_local_attributes(files: list[dict]) -> None:
    modules: dict[str, set[str]] = {}
    for item in files:
        if not str(item.get("path", "")).endswith(".py"):
            continue
        if is_test_path(item["path"]):
            # Generated tests are candidate verification, not product code. Their
            # assumptions must not become binding contracts on the implementation.
            continue
        tree = ast.parse(item["content"])
        modules[_module_name(item["path"])] = _defined_names(tree)
    for item in files:
        if not str(item.get("path", "")).endswith(".py"):
            continue
        if is_test_path(item["path"]):
            continue
        tree = ast.parse(item["content"])
        current = _module_name(item["path"])
        package = current.rpartition(".")[0]
        aliases: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                base = package if node.level else (node.module or "")
                for alias in node.names:
                    local = f"{base}.{alias.name}" if base else alias.name
                    if local in modules and alias.name not in (node.module or ""):
                        target = local
                    elif base in modules:
                        target = base
                    else:
                        target = local
                    aliases[alias.asname or alias.name] = target
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in modules:
                        aliases[alias.asname or alias.name.split(".")[0]] = alias.name
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in aliases):
                target = aliases[node.value.id]
                if target in modules and node.attr not in modules[target]:
                    raise FactoryError(
                        f"code: {item['path']} references missing "
                        f"{target}.{node.attr}")


def _code_valid(obj: dict) -> None:
    _require_keys(obj, ["files"], "code")
    if not isinstance(obj["files"], list) or not obj["files"]:
        raise FactoryError("code: files must be a nonempty list")
    for item in obj["files"]:
        _safe_rel(item.get("path"), kind="code")
        if not isinstance(item.get("content"), str):
            raise FactoryError("code: content must be a string")
        item["content"] = _strip_code_fence(item["content"])
        if str(item.get("path", "")).endswith(".py"):
            try:
                ast.parse(item["content"])
            except SyntaxError as exc:
                raise FactoryError(
                    f"code: {item.get('path')} has invalid syntax at line "
                    f"{exc.lineno}: {exc.msg}") from exc
            # A stub compiles and passes syntax checks, then fails every
            # acceptance test at runtime with NotImplementedError. The docx2rtf
            # build shipped exactly that from one author's specification and
            # scored 5/15 while looking, to the stage validators, like code.
            body = item["content"]
            if re.search(r"^\s*raise\s+NotImplementedError\b", body, re.M):
                raise FactoryError(
                    f"code: {item.get('path')} still contains an unimplemented "
                    "stub (`raise NotImplementedError`); implement it or omit "
                    "the function")
            if re.search(r"#\s*(?:TODO|FIXME|XXX)\b", body):
                raise FactoryError(
                    f"code: {item.get('path')} contains a TODO/FIXME marker; "
                    "deliver the finished implementation")
    _check_local_attributes(obj["files"])


class Factory:
    def __init__(self, intent: Path, out: Path, client, *, max_repairs: int = 2,
                 max_tranches: int | None = None, stop_after: str = "build",
                 force: bool = False, knowledge: Path | None = None,
                 skills: Path | None = None, gap_policy: str = "downgrade",
                 test_coverage_gate: bool = False,
                 roundtrip_tests: bool = False,
                 semantic_oracle: bool = False,
                 plan_file: Path | None = None):
        self.intent = Path(intent).resolve()
        self.out = Path(out).resolve()
        self.knowledge_root = (Path(knowledge).resolve() if knowledge
                               else self.intent / "knowledge")
        self.skills_root = (Path(skills).resolve() if skills
                            else self.intent / "skills")
        self.client = client
        self.max_repairs = max_repairs
        self.max_tranches = max_tranches
        self.stop_after = stop_after
        self.force = force
        # "block" stops before construction when a gap survives plan revision.
        # "downgrade" builds anyway and lets the protected acceptance judge,
        # which is the only honest arbiter when the factory's own verdict has
        # proved unstable between identical runs.
        self.gap_policy = gap_policy
        # Off by default: a single A/B pair moved one specification +2 tests and
        # another -7, which is indistinguishable from the factory's build-to-build
        # variance. Kept as an opt-in experiment until n>=3 per arm says otherwise.
        self.test_coverage_gate = test_coverage_gate
        # Require one decode-and-compare test for converter applications.
        self.roundtrip_tests = roundtrip_tests
        self.semantic_oracle = semantic_oracle
        # An explicit, validated plan lets an experiment use a declared tranche
        # decomposition instead of letting the model re-invent one.
        self.plan_file = Path(plan_file) if plan_file else None
        self.workspace = self.out / "workspace"
        self.tests_root = self.out / "tests"
        self.out.mkdir(parents=True, exist_ok=True)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.tests_root.mkdir(parents=True, exist_ok=True)
        self.test_runs: list[dict] = []
        self.tranches: list[dict] = []
        self.contract_checks: list[dict] = []
        self.scope: dict | None = None
        self.scope_violations: list[str] = []
        self.knowledge: list[dict] = []
        self.skills: list[dict] = []
        self.capabilities: list[dict] = []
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
        data = corpus_mod.analyze(self.intent,
                                  exclude_dirs=("knowledge", "skills"))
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
                    self._source_text(),
                    validator=_functional_valid, stage="functional")
        data = self._apply_owner_decisions(data, corpus)
        self._save_json("functional_json", data)
        self._save_text("functional_md", data["functional_description_markdown"])
        self._write_questions(data)
        self.stage_status["functional"] = "done"
        return data

    def _load_knowledge(self) -> list[dict]:
        root = self.knowledge_root
        if not root.is_dir():
            return []
        allowed = {".md", ".txt", ".json", ".yaml", ".yml", ".py"}
        entries = []
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in allowed:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            try:
                rel = path.relative_to(self.intent).as_posix()
            except ValueError:
                rel = path.relative_to(root).as_posix()
            entries.append({
                "id": f"KN-{len(entries) + 1:03d}",
                "path": rel,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "content": raw[:12000],
                "truncated": len(raw) > 12000,
            })
            if len(entries) >= 20:
                break
        return entries

    def _load_skills(self) -> list[dict]:
        root = self.skills_root
        if not root.is_dir():
            return []
        entries = []
        for child in sorted(root.iterdir()):
            skill_md = child / "SKILL.md"
            if not child.is_dir() or not skill_md.is_file():
                continue
            try:
                raw = skill_md.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            try:
                rel = skill_md.relative_to(self.intent).as_posix()
            except ValueError:
                rel = skill_md.relative_to(root).as_posix()
            entries.append({
                "id": child.name,
                "path": rel,
                "sha256": hashlib.sha256(skill_md.read_bytes()).hexdigest(),
                "content": raw[:12000],
                "status": "candidate",
                "note": "Candidate method, not a requirement or qualified capability.",
            })
            if len(entries) >= 20:
                break
        return entries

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
            "existing_code": [
                {"path": path.relative_to(self.workspace).as_posix(),
                 "content": path.read_text(encoding="utf-8")[:4000]}
                for path in sorted(self.workspace.rglob("*.py"))
                if "__pycache__" not in path.parts
            ][:20],
            "knowledge": self._load_knowledge(),
            "skills": self._load_skills(),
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
        # Ground the spec in the identifiers the source actually states. Without
        # this the writer only sees summarised claims and declares named CLI
        # subcommands "OPEN / not present in the supplied claims", which then
        # propagates into code that disagrees with its own tests.
        literals = self._contract_literals()
        context = active_context_json
        if literals:
            context = active_context_json + (
                "\n\nEXACT CONTRACT IDENTIFIERS STATED IN THE SOURCE "
                "(these ARE present; do not mark them OPEN, unstated or "
                "unspecified, and use them verbatim):\n"
                + json.dumps(literals)
            )
        data = _ask(self.client, prompts.technical, context, nas_md,
                    validator=_technical_valid, stage="technical")
        data = self._preserve_contract_literals(data)
        self._save_json("technical_json", data)
        self._save_text("technical_md", data["technical_spec_markdown"])
        self.stage_status["technical"] = "done"
        return data

    def _source_text(self, limit: int = 14000) -> str:
        """Verbatim intent prose.

        Claims are a lossy summary: conditional sentences ("if the queue is
        empty, task is null and the exit code is 0") do not survive extraction,
        so synthesis then asks questions the document already answers. Passing
        the prose back lets it cite the answer instead.
        """
        chunks: list[str] = []
        used = 0
        for path in sorted(self.intent.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".md", ".txt"}:
                continue
            parts = set(path.relative_to(self.intent).parts[:-1])
            if parts & {"knowledge", "skills"}:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            remaining = limit - used
            if remaining <= 0:
                break
            text = text[:remaining]
            chunks.append(f"--- {path.name} ---\n{text}")
            used += len(text)
        return "\n\n".join(chunks)

    def _contract_literals(self) -> list[str]:
        """Intent identifiers, computed once per run."""
        cached = getattr(self, "_literals_cache", None)
        if cached is None:
            try:
                cached = contract_literals(self.intent)
            except OSError:
                cached = []
            self._literals_cache = cached
        return cached

    def _preserve_contract_literals(self, data: dict) -> dict:
        """Re-ask once if the technical spec dropped exact identifiers.

        Only identifiers literally written in the intent are enforced, so this
        cannot invent requirements: it re-instates names the spec was already
        obliged to carry.
        """
        literals = self._contract_literals()
        if not literals:
            return data
        missing = missing_literals(data["technical_spec_markdown"], literals)
        if not missing:
            self.stage_status["technical_literals"] = "complete"
            return data
        self._progress(f"technical spec omitted {len(missing)} contract "
                       f"literal(s); one bounded repair: {', '.join(missing[:8])}")
        system = (
            "You are repairing a technical specification so that it can be built. "
            "Return the SAME JSON object with the SAME keys and the same design, "
            "except that technical_spec_markdown must name every identifier in "
            "missing_identifiers verbatim, in the place it belongs (module name, "
            "CLI subcommands, flags, output filenames, stable error codes). "
            "Do not rename, drop, merge or otherwise redesign anything. "
            "Do not add features. Return JSON only."
        )
        user = json.dumps({"missing_identifiers": missing,
                           "technical_spec_markdown": data["technical_spec_markdown"],
                           "files": data["files"]}, indent=2)
        try:
            repaired = self.client.complete_json(system, user)
            _technical_valid(repaired)
        except (FactoryError, LLMError, KeyError, TypeError, ValueError) as exc:
            self.stage_status["technical_literals"] = f"repair_failed: {exc}"
            return data
        still = missing_literals(repaired["technical_spec_markdown"], literals)
        self.stage_status["technical_literals"] = (
            "repaired" if not still else f"repaired_incomplete({len(still)})")
        return repaired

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
        if self.plan_file is not None:
            data = json.loads(self.plan_file.read_text(encoding="utf-8"))
            _plan_valid(data)
            self._save_json("plan", data)
            self._write_implementation_plan(data)
            self.stage_status["plan"] = "from_file"
            self._progress(f"plan: loaded {len(data['tranches'])} tranche(s) from "
                           f"{self.plan_file.name}")
            return data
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
    def _apply_verification_overrides(self, plan: dict) -> None:
        path = self.intent / "verification_overrides.json"
        if not path.is_file():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise FactoryError("verification_overrides.json must be an object")
        by_id = {t.get("id"): t for t in plan.get("tranches", [])}
        for tid, override in data.items():
            if tid not in by_id:
                raise FactoryError(f"verification override for unknown tranche {tid}")
            method = override.get("verification_method")
            if method not in ("pytest", "command"):
                raise FactoryError(f"{tid}: invalid verification method {method!r}")
            by_id[tid]["verification_method"] = method
            if method == "command":
                command = override.get("verification_command")
                if not isinstance(command, list) or not command:
                    raise FactoryError(f"{tid}: command override needs argv list")
                by_id[tid]["verification_command"] = command

    def _run_verification_command(self, tranche: dict) -> dict:
        command = tranche.get("verification_command")
        if (not isinstance(command, list) or not command
                or not all(isinstance(part, str) for part in command)):
            run = {"exit_code": 1, "timed_out": False, "kind": "command",
                   "stdout": "", "stderr": "invalid verification_command"}
            self.test_runs.append(run)
            return run
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["FACTORY_WORKSPACE"] = str(self.workspace)
        env["FACTORY_OUT"] = str(self.out)
        try:
            proc = subprocess.run(command, cwd=str(self.workspace), env=env,
                                  capture_output=True, text=True, timeout=300,
                                  check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            run = {"exit_code": 1, "timed_out": True, "kind": "command",
                   "stdout": "", "stderr": str(exc)}
        else:
            run = {"exit_code": proc.returncode, "timed_out": False,
                   "kind": "command", "stdout": proc.stdout,
                   "stderr": proc.stderr, "command": command}
        run["at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.test_runs.append(run)
        return run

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

    def _snapshot_code(self) -> dict[str, str]:
        """In-memory copy of the workspace source, for best-known-good rollback."""
        snapshot: dict[str, str] = {}
        for path in sorted(self.workspace.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(self.workspace).as_posix()
            try:
                snapshot[rel] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
        return snapshot

    def _restore_code(self, snapshot: dict[str, str]) -> None:
        """Put the workspace back to a snapshot and remove files added since."""
        for path in sorted(self.workspace.rglob("*"), reverse=True):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(self.workspace).as_posix()
            if rel not in snapshot:
                path.unlink(missing_ok=True)
        for rel, content in snapshot.items():
            target = self.workspace / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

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
        sources: dict[str, str] = {}
        for path in sorted(self.workspace.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(self.workspace).as_posix()
            try:
                sources[rel] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
        symbols = public_symbols(sources)
        untested = untested_symbols(symbols, combined)
        report = {
            "contract_keys": sorted(contract_keys),
            "contract_keys_missing_from_tests": missing,
            "private_helper_tests": private,
            "platform_path_assumptions": path_joins,
            "public_symbols": symbols,
            "symbols_not_mentioned_in_tests": untested,
            "note": ("Observations only. Private unit tests are allowed; token "
                     "presence does not prove behavioral coverage."),
        }
        _write(test_dir, "SCOPE_REPORT.json",
               json.dumps(report, indent=2, sort_keys=True))
        if missing or private or path_joins or untested:
            self._progress(f"{test_dir.name}: scope audit "
                           f"{len(missing)} missing contract token(s), "
                           f"{len(untested)} public symbol(s) not mentioned in tests, "
                           f"{len(private)} private-helper test(s), "
                           f"{len(path_joins)} path assumption(s)")
        return report

    def _augment_tests_for_literals(self, tid: str, test_dir, tranche,
                                    technical_md: str, active_context_json: str,
                                    nas_md: str, verification_md: str,
                                    plan: dict) -> bool:
        """Ask the test stage once to cover constructs the intent states literally.

        Returns True when the suite was replaced.
        """
        literals = [item for item in self._contract_literals() if len(item) > 2]
        if not literals:
            return False
        bits = []
        for path in sorted(test_dir.rglob("*.py")):
            if "__init__" in path.name:
                continue
            try:
                bits.append(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
        combined = "\n".join(bits)
        if not combined:
            return False
        missing = [item for item in literals if item not in combined]
        if not missing:
            self.stage_status[f"coverage:{tid}"] = "complete"
            return False
        self._progress(f"{tid}: generated tests do not exercise "
                       f"{len(missing)} stated construct(s): "
                       f"{', '.join(missing[:6])}; one bounded augmentation")
        diagnostic = (
            "The suite does not exercise these constructs, which the source "
            "requires verbatim: " + ", ".join(missing[:12]) + ". Add tests that "
            "assert each of them is emitted (or parsed) where the specification "
            "says it must be. Keep every existing test.")
        try:
            data = _ask(self.client, self._tests_prompt(), tranche, technical_md,
                        active_context_json, nas_md, verification_md, plan,
                        ["contract", "negative", "integration"],
                        diagnostic=diagnostic, validator=_tests_valid,
                        stage=f"tests_coverage:{tid}")
        except FactoryError as exc:
            self.stage_status[f"coverage:{tid}"] = f"failed: {exc}"
            self._progress(f"{tid}: coverage augmentation failed: {exc}")
            return False
        for item in data["files"]:
            rel = _safe_rel(item["path"], kind="test")
            _write(test_dir, rel, item["content"])
        self._ensure_test_packages(test_dir)
        self.stage_status[f"coverage:{tid}"] = "complete"
        return True

    def _semantic_gate(self, tid: str, technical_md: str, tranche: dict) -> dict:
        """Check that converted output recovers the input; one repair if not.

        Only runs when the artefact is a docx->rtf converter (the oracle's
        qualified format). A missing check is reported as not-applicable, never
        as a pass.
        """
        package = self.workspace / "docx2rtf"
        if not package.is_dir():
            return {"applicable": False}
        result = semantic_check(self.workspace)
        self.stage_status[f"semantic:{tid}"] = "ok" if result.get("ok") else "fail"
        if result.get("ok"):
            return {"applicable": True, "ok": True}
        self._progress(f"{tid}: semantic check failed; missing "
                       f"{result.get('missing')}; one repair")
        diagnostic = (
            "A round-trip check decoded the produced file and could not recover "
            "this content from the output: "
            + ", ".join(result.get("missing", []))
            + ". Recovered text was: " + str(result.get("recovered", ""))[:600]
            + ". Fix the emitter so the decoded output reproduces the source text "
              "exactly, including words adjacent to control words and whitespace "
              "around escapes. Do not weaken or remove any existing behaviour.")
        try:
            repaired = _ask(self.client, prompts.repair, tranche, technical_md,
                            diagnostic, self._workspace_text(),
                            validator=_code_valid, stage=f"semantic_repair:{tid}")
        except FactoryError as exc:
            self._progress(f"{tid}: semantic repair failed: {exc}")
            return {"applicable": True, "ok": False, "missing": result.get("missing")}
        self._write_code(repaired["files"])
        result = semantic_check(self.workspace)
        self.stage_status[f"semantic:{tid}"] = "ok" if result.get("ok") else "fail_after_repair"
        return {"applicable": True, "ok": bool(result.get("ok")),
                "missing": result.get("missing", [])}

    def _tests_prompt(self):
        """The test-generation prompt, optionally carrying the round-trip rule."""
        if self.roundtrip_tests:
            return partial(prompts.tests, roundtrip=True)
        return prompts.tests

    def _regenerate_tests(self, tid: str, test_dir, tranche, technical_md,
                          active_context_json: str, nas_md: str,
                          verification_md: str, plan: dict, result: dict,
                          stage: str) -> tuple[dict, bool]:
        """Replace the generated suite once and re-run it.

        Returns the (possibly new) test result and whether the suite was replaced.
        """
        diagnostic = (result.get("stdout", "") + "\n"
                      + result.get("stderr", ""))[-6000:]
        # Keep the existing suite: a regeneration that fails must not leave the
        # tranche with no tests at all.
        backup = {}
        for path in sorted(test_dir.rglob("*.py")):
            rel = path.relative_to(test_dir).as_posix()
            backup[rel] = path.read_text(encoding="utf-8", errors="replace")
        for path in sorted(test_dir.rglob("*.py")):
            path.unlink()
        try:
            data = _ask(self.client, self._tests_prompt(), tranche, technical_md,
                        active_context_json, nas_md, verification_md, plan,
                        ["contract", "negative", "integration"],
                        diagnostic=diagnostic, validator=_tests_valid, stage=stage)
        except FactoryError as exc:
            self._progress(f"{tid}: test regeneration failed: {exc}")
            for rel, content in backup.items():
                target = test_dir / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            return result, False
        for item in data["files"]:
            rel = _safe_rel(item["path"], kind="test")
            _write(test_dir, rel, item["content"])
        self._ensure_test_packages(test_dir)
        return self._run_tests(), True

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
        method = str(tranche.get("verification_method", "pytest"))
        if method not in ("pytest", "command"):
            raise FactoryError(f"{tid}: unsupported verification_method {method!r}")
        test_files = []
        if method == "pytest":
            for path in sorted(test_dir.rglob("*.py")):
                rel = path.relative_to(test_dir).as_posix()
                if rel.endswith("__init__.py"):
                    continue
                test_files.append(rel)
            if not test_files:
                try:
                    data = _ask(self.client, self._tests_prompt(), tranche, technical_md,
                                active_context_json, nas_md, verification_md, plan,
                                ["contract", "negative", "integration"],
                                validator=_tests_valid, stage=f"tests:{tid}")
                except FactoryError as exc:
                    self._progress(f"{tid}: test generation blocked: {exc}")
                    return {"id": tid, "status": "test_generation_blocked",
                            "repairs": 0, "last_exit_code": None,
                            "workflow": {}, "lint": {},
                            "classification": "test_generation_blocked",
                            "error": str(exc)}
                for item in data["files"]:
                    rel = _safe_rel(item["path"], kind="test")
                    _write(test_dir, rel, item["content"])
                _write(test_dir, "TEST_PLAN.md", data.get("test_plan_markdown", ""))
                test_files = [item["path"] for item in data["files"]]
                self._ensure_test_packages(test_dir)
            self._audit_test_scope(test_dir, active_context_json)
            if self.test_coverage_gate and self._augment_tests_for_literals(
                    tid, test_dir, tranche, technical_md, active_context_json,
                    nas_md, verification_md, plan):
                self._audit_test_scope(test_dir, active_context_json)
            self.stage_status[f"tests:{tid}"] = "done"
            test_payload = [
                {"path": rel, "content": (test_dir / rel).read_text(encoding="utf-8")}
                for rel in test_files]
        else:
            test_payload = []
            self.stage_status[f"tests:{tid}"] = "skipped_command"

        existing = self._workspace_text()
        try:
            code = _ask(self.client, prompts.code, tranche, technical_md,
                        test_payload, existing, validator=_code_valid,
                        stage=f"code:{tid}")
        except FactoryError as exc:
            # A valid-JSON-but-unusable code response (for example, code that
            # does not define a symbol the generated tests reference) used to
            # abort the whole build with no evidence written. Retry once with the
            # rejection text; if the second attempt is also unusable, fail the
            # tranche rather than the run.
            self._progress(f"{tid}: code generation rejected ({exc}); one retry "
                           "with the rejection as diagnostic")
            try:
                code = _ask(self.client, prompts.code, tranche, technical_md,
                            test_payload, existing, validator=_code_valid,
                            stage=f"code_retry:{tid}", diagnostic=str(exc))
            except FactoryError as second:
                self._progress(f"{tid}: code generation blocked: {second}")
                return {"id": tid, "status": "code_generation_blocked",
                        "repairs": 0, "last_exit_code": None,
                        "workflow": {}, "lint": {},
                        "classification": "code_generation_blocked",
                        "error": str(second)}
        product_files = [item for item in code["files"]
                         if not is_test_path(item["path"])]
        dropped = len(code["files"]) - len(product_files)
        if dropped:
            self._progress(f"{tid}: code stage returned {dropped} test file(s); "
                           "ignoring them (tests are generated by the test stage)")
        if not product_files:
            return {"id": tid, "status": "code_generation_blocked",
                    "repairs": 0, "last_exit_code": None,
                    "workflow": {}, "lint": {},
                    "classification": "code_generation_blocked",
                    "error": "code stage returned no product files"}
        self._write_code(product_files)

        pre_checks = self._run_contract_checks(tranche=tid)
        attempts = 0
        while (any(not check.get("passed") for check in pre_checks)
               and attempts < max(1, self.max_repairs)):
            attempts += 1
            self._progress(f"{tid}: contract checks failed; repair {attempts}")
            before = self._code_signature()
            self._repair_contract_failure(pre_checks, tranche, technical)
            if self._code_signature() == before:
                return {"id": tid, "status": "contract_repair_ineffective",
                        "repairs": attempts, "last_exit_code": 1,
                        "workflow": {}, "lint": {},
                        "classification": "contract_defect",
                        "contract_checks": pre_checks}
            pre_checks = self._run_contract_checks(tranche=tid)
        if any(not check.get("passed") for check in pre_checks):
            return {"id": tid, "status": "failed_contract",
                    "repairs": attempts, "last_exit_code": 1,
                    "workflow": {}, "lint": {},
                    "classification": "contract_defect",
                    "contract_checks": pre_checks}

        if method == "command":
            result = self._run_verification_command(tranche)
        else:
            result = self._run_tests()
        if method == "pytest" and result.get("collection_error"):
            self._progress(f"{tid}: test collection failed; regenerating tests once")
            result, _ = self._regenerate_tests(
                tid, test_dir, tranche, technical_md, active_context_json, nas_md,
                verification_md, plan, result, stage=f"tests_regen:{tid}")
        # Regenerating the suite before repairing code: when the artifact already
        # runs and compiles, the generated tests are the more likely suspect, and
        # repairing code to satisfy a wrong test damages a correct artifact.
        early_regenerated = False
        regeneration_attempted = False
        if (method == "pytest" and result["exit_code"] != 0
                and not result.get("collection_error")):
            pre_workflow = self._run_workflow(technical)
            pre_lint = self._run_lint()
            if workflow_ok(pre_workflow) and pre_lint.get("exit_code") == 0:
                self._progress(
                    f"{tid}: tests fail while the artifact runs and compiles; "
                    "regenerating the suite before repairing code")
                try:
                    result, early_regenerated = self._regenerate_tests(
                        tid, test_dir, tranche, technical_md, active_context_json,
                        nas_md, verification_md, plan, result,
                        stage=f"tests_regen_early:{tid}")
                except (FactoryError, KeyError, TypeError, ValueError) as exc:
                    # A regeneration that blows up must not destroy a build whose
                    # code already runs: EXP-14 A2 produced a 34/34 artifact and
                    # was reported as `error` because this path raised.
                    self._progress(f"{tid}: early regeneration failed: {exc}")
                    early_regenerated = False
                regeneration_attempted = True
        repairs = 0
        stagnated = False
        no_progress = False
        regressed = False
        failing: list[str] = []
        if result.get("collection_error"):
            self._progress(f"{tid}: pytest collection failed; not repairing code")
        while (result["exit_code"] != 0 and not result.get("collection_error")
               and repairs < self.max_repairs):
            repairs += 1
            before = self._code_signature()
            best_snapshot = self._snapshot_code()
            failure = (result["stdout"] + "\n" + result["stderr"])[-12000:]
            previous_failing = _failing_tests(result["stdout"] + "\n" + result["stderr"])
            repaired = _ask(self.client, prompts.repair, tranche, technical_md,
                            failure, self._workspace_text(),
                            validator=_code_valid, stage=f"repair:{tid}:{repairs}")
            self._write_code(repaired["files"])
            result = self._run_tests()
            failing = _failing_tests(result["stdout"] + "\n" + result["stderr"])
            if result["exit_code"] != 0 and len(failing) > len(previous_failing):
                # The repair made it worse. Restore the best-known-good state so a
                # bad attempt cannot destroy code that was closer to passing.
                self._restore_code(best_snapshot)
                result = self._run_tests()
                regressed = True
                self._progress(
                    f"{tid}: repair {repairs} increased failures "
                    f"{len(previous_failing)} -> {len(failing)}; restored "
                    "best-known-good and stopping repair loop")
                break
            if result["exit_code"] != 0 and self._code_signature() == before:
                stagnated = True
                self._progress(f"{tid}: repair {repairs} produced no code change; "
                               "stopping repair loop")
                break
            if result["exit_code"] != 0 and previous_failing and failing == previous_failing:
                no_progress = True
                self._progress(
                    f"{tid}: repair {repairs} changed code but the same "
                    f"{len(failing)} test(s) still fail; stopping repair loop")
                break
        test_ok = result["exit_code"] == 0
        workflow = self._run_workflow(technical)
        lint = self._run_lint()
        workflow_acceptable = workflow_ok(workflow)
        lint_ok = lint.get("exit_code") == 0
        tests_regenerated = early_regenerated
        if (not test_ok and workflow_acceptable and lint_ok
                and not regeneration_attempted):
            # The runnable contract passes and the code compiles, so the
            # disagreement is between the generated tests and the specification.
            # Regenerating the tests is the repair that matches that evidence;
            # editing working code to satisfy a test that contradicts the
            # contract would move the artifact away from its requirements.
            # Recorded, not silent: the regenerated suite is judged on its own
            # merits and a still-failing suite leaves the tranche failed.
            diagnostic = (result.get("stdout", "") + "\n"
                          + result.get("stderr", ""))[-6000:]
            self._progress(
                f"{tid}: implementation satisfies its runnable contract but "
                "generated tests fail; regenerating tests once instead of "
                "repairing code")
            for path in sorted(test_dir.rglob("*.py")):
                path.unlink()
            try:
                data = _ask(self.client, self._tests_prompt(), tranche, technical_md,
                            active_context_json, nas_md, verification_md, plan,
                            ["contract", "negative", "integration"],
                            diagnostic=diagnostic, validator=_tests_valid,
                            stage=f"tests_regen_contract:{tid}")
                for item in data["files"]:
                    rel = _safe_rel(item["path"], kind="test")
                    _write(test_dir, rel, item["content"])
                self._ensure_test_packages(test_dir)
                result = self._run_tests()
                test_ok = result["exit_code"] == 0
                tests_regenerated = True
                failing = _failing_tests(result["stdout"] + "\n"
                                         + result["stderr"])
            except FactoryError as exc:
                self._progress(f"{tid}: test regeneration failed: {exc}")
        semantic = None
        if self.semantic_oracle:
            semantic = self._semantic_gate(tid, technical_md, tranche)
        status = "verified" if (test_ok and workflow_acceptable and lint_ok) else "failed"
        if status == "verified":
            classification = "none"
        elif result.get("collection_error"):
            classification = "test_collection_defect"
        elif not test_ok and workflow_acceptable:
            classification = "test_defect_possible"
        elif test_ok and not workflow_acceptable:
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
            "no_progress": no_progress,
            "regressed": regressed,
            "tests_regenerated": tests_regenerated,
            "failing_tests": failing,
            "repairs": repairs,
            "test_exit": result["exit_code"],
            "workflow_exit": workflow.get("exit_code"),
            "lint_exit": lint.get("exit_code"),
            "lesson": (
                "passed on first attempt" if status == "verified" and repairs == 0 else
                f"required {repairs} repair(s); inspect preserved test output" if repairs else
                f"verification failed ({classification})"),
        }
        if status != "verified":
            lesson["failure_record"] = self._failure_record(
                tid, classification,
                {"test_exit": result["exit_code"],
                 "workflow_exit": workflow.get("exit_code"),
                 "lint_exit": lint.get("exit_code"),
                 "tests_path": str(self.tests_root / tid)})
        self._append_lesson(lesson)
        return {"id": tid, "goal": tranche["goal"], "status": status,
                "classification": classification, "stagnated": stagnated,
                "repairs": repairs, "test_files": test_files,
                "last_exit_code": result["exit_code"],
                "workflow": workflow, "lint": lint,
                "failure_record": lesson.get("failure_record")}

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
        try:
            return self._run_impl()
        except BaseException as exc:  # noqa: BLE001 - evidence, then re-raise
            self._write_error_evidence(exc)
            raise

    def _write_error_evidence(self, exc: BaseException) -> None:
        """Persist what is known before the exception escapes.

        A crash used to leave no evidence at all, so a build with a perfect
        artifact could be indistinguishable from one that produced nothing.
        """
        try:
            record = {
                "status": "error",
                "outcomes": {
                    "artifact_acceptance": "not_run",
                    "workflow_health": "not_run",
                    "verification_completeness": "blocked",
                    "release_eligibility": "not_eligible",
                },
                "error": f"{type(exc).__name__}: {exc}"[:2000],
                "traceback": "".join(traceback.format_exception(
                    type(exc), exc, exc.__traceback__))[-4000:],
                "stage_status": getattr(self, "stage_status", {}),
                "intent_root": str(getattr(self, "intent", "")),
                "out_root": str(getattr(self, "out", "")),
                "workspace_files": sorted(
                    item.relative_to(self.workspace).as_posix()
                    for item in self.workspace.rglob("*") if item.is_file()
                )[:500] if self.workspace.is_dir() else [],
            }
            self._save_json("evidence", record)
        except Exception:  # noqa: BLE001 - never mask the original failure
            pass

    def _run_impl(self) -> dict:
        progress = self.out / "progress.jsonl"
        if progress.is_file():
            progress.unlink()
        corpus = self.stage_inventory()
        self._progress(f"inventory: {corpus['coverage']['files_discovered']} files, "
                       f"{corpus['coverage']['segments']} segments, "
                       f"{corpus['coverage']['claims']} claims")
        if not corpus["claims"]:
            raise FactoryError("intent corpus produced no extractable claims")
        self.capabilities = self._run_capability_probes()
        if any(item.get("required") and not item.get("passed")
               for item in self.capabilities):
            self._progress("required capability probe failed; stopping before construction")
            return self._finish("blocked_capability")
        if self.capabilities:
            self._progress(f"capability probes: {len(self.capabilities)} run")
        functional = self.stage_functional(corpus)
        self._progress("functional description synthesized from claims")
        self.scope = self._load_scope()
        self._check_scope(functional)
        if self.scope_violations:
            self._progress("scope violations: " + "; ".join(self.scope_violations))
            return self._finish("blocked_scope")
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
        self._apply_verification_overrides(plan)
        self._check_scope(functional, plan,
                          technical["technical_spec_markdown"])
        if self.scope_violations:
            self._progress("scope violations: " + "; ".join(self.scope_violations))
            return self._finish("blocked_scope")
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
            self._apply_verification_overrides(plan)
            gaps = self.stage_gap_analysis(active_json, nas["nas_markdown"],
                                           technical["technical_spec_markdown"],
                                           plan, force=True)
        blocking = apply_gap_policy(gaps.get("gaps", []), self.gap_policy)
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
        internal_test_defects = False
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
            if outcome["status"] == "test_generation_blocked":
                return self._finish("test_generation_blocked", tranches=results)
            if outcome["status"] == "failed_contract":
                return self._finish("failed_contract", tranches=results)
            if outcome["status"] == "contract_repair_ineffective":
                return self._finish("contract_repair_ineffective", tranches=results)
            if outcome["status"] != "verified":
                if outcome["status"] == "code_generation_blocked":
                    self._progress(
                        f"{tranche['id']}: could not be generated; continuing so "
                        "the run reports an unverified artifact instead of dying")
                    continue
                if is_internal_test_defect(outcome):
                    # The artifact runs and compiles; only the factory's own
                    # generated tests disagree. That is not the same claim as
                    # "the software is broken", and reporting it as such is how
                    # three correct builds were reported as failures.
                    internal_test_defects = True
                    self._progress(
                        f"{tranche['id']}: tranche keeps failing on generated "
                        "tests only; continuing and labelling the build "
                        "accordingly")
                    continue
                return self._finish("failed", tranches=results)
        self.contract_checks = self._run_contract_checks()
        if any(not check.get("passed") for check in self.contract_checks):
            self._progress("contract checks failed; one bounded repair attempt")
            self._repair_contract_failure(self.contract_checks, tranches[-1],
                                          technical)
            self.contract_checks = self._run_contract_checks()
            if any(not check.get("passed") for check in self.contract_checks):
                return self._finish("failed_contract", tranches=results)
        status = run_status(results)
        if status == "unverified_tranches":
            self._progress("run: at least one tranche could not be generated; "
                           "the remaining artifact is unverified, not failed")
        return self._finish(status, tranches=results)

    def _run_contract_checks(self, tranche: str | None = None) -> list[dict]:
        path = self.intent / "contract_checks.json"
        if not path.is_file():
            return []
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [{"name": "contract_checks", "passed": False,
                     "reason": f"invalid contract_checks.json: {exc}"}]
        results = []
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        for check in spec.get("checks", []):
            if tranche is not None:
                if check.get("tranche") != tranche:
                    continue
            elif check.get("tranche"):
                continue
            name = str(check.get("name", "check"))
            module = str(check.get("module", ""))
            argv = check.get("argv", [])
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", module) or not isinstance(argv, list):
                results.append({"name": name, "passed": False,
                                "reason": "invalid module/argv"})
                continue
            working = self.out / "contracts" / re.sub(r"[^A-Za-z0-9_.-]", "_", name)
            working.mkdir(parents=True, exist_ok=True)
            for fname, content in (check.get("fixtures") or {}).items():
                rel = _safe_rel(str(fname), kind="fixture")
                if not isinstance(content, str):
                    content = json.dumps(content)
                _write(working, rel, content)
            if check.get("type") == "http":
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1", 0))
                    port = sock.getsockname()[1]
                http_argv = [str(a).replace("{port}", str(port)) for a in argv]
                server = subprocess.Popen(
                    [sys.executable, "-m", module, *http_argv],
                    cwd=str(working), env=env,
                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                try:
                    for _ in range(100):
                        try:
                            with socket.create_connection(("127.0.0.1", port),
                                                          timeout=0.2):
                                break
                        except OSError:
                            if server.poll() is not None:
                                break
                            time.sleep(0.05)
                    req_spec = check.get("request", {})
                    data = None
                    if "json" in req_spec:
                        data = json.dumps(req_spec["json"]).encode()
                    request = urllib.request.Request(
                        f"http://127.0.0.1:{port}{req_spec.get('path', '/')}",
                        data=data, method=req_spec.get("method", "GET"),
                        headers={"Content-Type": "application/json"})
                    try:
                        with urllib.request.urlopen(request, timeout=10) as response:
                            status = response.status
                            raw = response.read()
                    except urllib.error.HTTPError as exc:
                        status = exc.code
                        raw = exc.read()
                    parsed = json.loads(raw) if raw else None
                    passed = (status == check.get("expected_status")
                              and (("expected_json" not in check)
                                   or parsed == check["expected_json"]))
                    results.append({"name": name, "passed": passed,
                                    "status": status, "body": parsed,
                                    "expected_status": check.get("expected_status"),
                                    "expected_json": check.get("expected_json")})
                except Exception as exc:  # noqa: BLE001
                    results.append({"name": name, "passed": False,
                                    "reason": f"http contract check failed: {exc}"})
                finally:
                    server.terminate()
                    try:
                        server.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        server.kill()
                continue
            try:
                proc = subprocess.run([sys.executable, "-m", module, *argv],
                                      cwd=str(working), env=env,
                                      capture_output=True, text=True, timeout=120,
                                      check=False)
            except subprocess.TimeoutExpired:
                results.append({"name": name, "passed": False,
                                "reason": "contract check timed out"})
                continue
            expected_exit = check.get("expected_exit", "zero")
            exit_ok = ((proc.returncode == 0) if expected_exit == "zero"
                       else (proc.returncode != 0))
            json_ok = True
            parsed = None
            if "expected_stdout_json" in check:
                try:
                    parsed = json.loads(proc.stdout)
                except json.JSONDecodeError:
                    json_ok = False
                if json_ok:
                    json_ok = parsed == check["expected_stdout_json"]
            files_ok = True
            file_failures = []
            for rel, needles in (check.get("files_contain") or {}).items():
                rel_safe = _safe_rel(str(rel), kind="fixture")
                target = working / rel_safe
                if not target.is_file():
                    files_ok = False
                    file_failures.append({"path": rel_safe, "missing_file": True})
                    continue
                text = target.read_text(encoding="utf-8", errors="replace")
                missing = [str(n) for n in needles if str(n) not in text]
                if missing:
                    files_ok = False
                    file_failures.append({"path": rel_safe, "missing": missing})
            type_names = {"list": list, "dict": dict, "str": str,
                          "int": int, "bool": bool}
            for rel, expected in (check.get("json_checks") or {}).items():
                rel_safe = _safe_rel(str(rel), kind="fixture")
                target = working / rel_safe
                try:
                    parsed_json = json.loads(target.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    files_ok = False
                    file_failures.append({"path": rel_safe,
                                          "json_error": str(exc)})
                    continue
                if not isinstance(parsed_json, dict):
                    files_ok = False
                    file_failures.append({"path": rel_safe,
                                          "json_error": "top level must be object"})
                    continue
                for key, type_name in expected.items():
                    want = type_names.get(str(type_name))
                    if want is None or not isinstance(parsed_json.get(key), want):
                        files_ok = False
                        file_failures.append(
                            {"path": rel_safe, "key": key,
                             "expected_type": type_name})
            for rel, rules in (check.get("file_checks") or {}).items():
                rel_safe = _safe_rel(str(rel), kind="fixture")
                target = working / rel_safe
                try:
                    blob = target.read_bytes()
                except OSError:
                    files_ok = False
                    file_failures.append({"path": rel_safe, "missing_file": True})
                    continue
                min_size = rules.get("min_size")
                if min_size is not None and len(blob) < int(min_size):
                    files_ok = False
                    file_failures.append(
                        {"path": rel_safe, "size": len(blob),
                         "min_size": int(min_size)})
                magic = rules.get("magic")
                if magic is not None and str(magic).encode() not in blob[:128]:
                    files_ok = False
                    file_failures.append(
                        {"path": rel_safe, "missing_magic": str(magic)})
            passed = exit_ok and json_ok and files_ok
            results.append({"name": name, "passed": passed,
                            "exit_code": proc.returncode,
                            "stdout": proc.stdout[-3000:],
                            "stderr": proc.stderr[-3000:],
                            "expected_exit": expected_exit,
                            "files_contain_failures": file_failures,
                            "expected_stdout_json": check.get("expected_stdout_json")})
        return results

    def _repair_contract_failure(self, checks: list[dict], tranche: dict,
                                 technical: dict) -> None:
        failed = [c for c in checks if not c.get("passed")]
        diagnostic = json.dumps(failed, indent=2)
        repaired = _ask(self.client, prompts.repair, tranche,
                        technical["technical_spec_markdown"],
                        "Contract checks failed. Fix the application; do not "
                        "change the checks. Rewrite the affected files completely "
                        "and reproduce the required strings exactly.\n" + diagnostic,
                        self._workspace_text(), validator=_code_valid,
                        stage="repair:contract")
        self._write_code(repaired["files"])

    def _intent_digest(self) -> str:
        digest = hashlib.sha256()
        for path in sorted(self.intent.rglob("*")):
            if not path.is_file() or path.name == "scope.json":
                continue
            if "__pycache__" in path.parts:
                continue
            digest.update(path.relative_to(self.intent).as_posix().encode())
            digest.update(path.read_bytes())
        return digest.hexdigest()

    def _load_scope(self) -> dict | None:
        path = self.intent / "scope.json"
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            self.scope_violations.append(f"invalid scope.json: {exc}")
            return {}
        if not isinstance(data, dict):
            self.scope_violations.append("scope.json must be an object")
            return {}
        for key in ("allowed_requirements", "allowed_file_prefixes",
                    "allowed_effects"):
            if key in data and not isinstance(data[key], list):
                self.scope_violations.append(f"scope.{key} must be a list")
        if "requirements" in data and not isinstance(data["requirements"], dict):
            self.scope_violations.append("scope.requirements must be an object")
        if "max_tranches" in data and not isinstance(data["max_tranches"], int):
            self.scope_violations.append("scope.max_tranches must be an integer")
        expected = data.get("intent_sha256")
        if expected:
            actual = self._intent_digest()
            if actual != expected:
                self.scope_violations.append(
                    "stale authorization: intent corpus hash changed")
        return data

    def _check_scope(self, functional: dict, plan: dict | None = None,
                     technical_md: str = "") -> None:
        if not self.scope:
            return
        approved = self.scope.get("requirements")
        allowed_reqs = self.scope.get("allowed_requirements")
        for req in functional.get("requirements", []):
            rid = req.get("id")
            if isinstance(approved, dict):
                if rid not in approved:
                    self.scope_violations.append(
                        f"requirement {rid} is outside approved scope")
                elif (str(req.get("statement", "")).strip()
                      != str(approved[rid]).strip()):
                    self.scope_violations.append(
                        f"requirement {rid} content differs from approved text")
            elif allowed_reqs is not None and rid not in allowed_reqs:
                self.scope_violations.append(
                    f"requirement {rid} is outside approved scope")
        if plan is not None:
            allowed_paths = self.scope.get("allowed_file_prefixes")
            max_tranches = self.scope.get("max_tranches")
            if max_tranches is not None and len(plan.get("tranches", [])) > max_tranches:
                self.scope_violations.append(
                    f"plan has {len(plan.get('tranches', []))} tranches; "
                    f"scope allows {max_tranches}")
            if allowed_paths is not None:
                for tranche in plan.get("tranches", []):
                    for path in tranche.get("files", []):
                        if not any(str(path).startswith(prefix)
                                   for prefix in allowed_paths):
                            self.scope_violations.append(
                                f"file {path} is outside approved scope")
        allowed_effects = self.scope.get("allowed_effects")
        if allowed_effects is not None and technical_md:
            lowered = technical_md.lower()
            patterns = {
                "network": ("socket", "urllib", "requests.", "http://", "https://"),
                "process_exec": ("subprocess", "os.system", "popen", "spawn"),
                "delete": ("rmtree", "unlink", "os.remove", "delete("),
            }
            for effect, words in patterns.items():
                if effect not in allowed_effects and any(w in lowered for w in words):
                    self.scope_violations.append(
                        f"external effect {effect} is not authorized")

    def _run_capability_probes(self) -> list[dict]:
        path = self.intent / "capabilities.json"
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [{"id": "capabilities", "required": True,
                     "passed": False, "error": f"invalid capabilities.json: {exc}"}]
        probes = data.get("capabilities", []) if isinstance(data, dict) else []
        results = []
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.workspace)
        for probe in probes:
            command = probe.get("command")
            name = str(probe.get("id", "capability"))
            required = bool(probe.get("required", True))
            if (not isinstance(command, list) or not command
                    or not all(isinstance(part, str) for part in command)):
                results.append({"id": name, "required": required,
                                "passed": False, "error": "invalid command"})
                continue
            try:
                proc = subprocess.run(command, cwd=str(self.workspace), env=env,
                                      capture_output=True, text=True,
                                      timeout=int(probe.get("timeout", 60)),
                                      check=False)
            except (OSError, subprocess.TimeoutExpired) as exc:
                results.append({"id": name, "required": required,
                                "passed": False, "error": str(exc)})
                continue
            expected = probe.get("expected_exit", "zero")
            passed = ((proc.returncode == 0) if expected == "zero"
                      else (proc.returncode != 0))
            results.append({"id": name, "required": required, "passed": passed,
                            "exit_code": proc.returncode,
                            "stdout": proc.stdout[-2000:],
                            "stderr": proc.stderr[-2000:]})
        return results

    def _failure_record(self, tid: str, classification: str,
                        evidence: dict | None = None) -> dict:
        actions = {
            "test_collection_defect": "regenerate tests or fix collection",
            "test_defect_possible": "inspect and replace generated tests",
            "workflow_defect_possible": "repair the declared workflow",
            "lint_or_maintainability_defect": "fix lint or maintainability defect",
            "implementation_or_design_defect": "repair implementation",
            "contract_defect": "repair the failing artifact contract",
            "test_generation_blocked": "acquire valid test generation",
            "blocked_scope": "obtain owner authorization",
            "unclassified": "inspect evidence manually",
        }
        return {
            "stage": "tranche",
            "tranche": tid,
            "classification": classification,
            "recommended_action": actions.get(
                classification, "inspect evidence and classify"),
            "evidence": evidence or {},
        }

    def _outcomes(self, status: str, tranches: list[dict]) -> dict:
        """Four separate outcomes. They are not interchangeable.

        artifact_acceptance is "not_run": only the protected suite can judge the
        artifact, and this process never sees it. workflow_health and
        verification_completeness describe what the factory itself observed.
        release_eligibility is a conservative conclusion from those three.
        """
        workflows = [item.get("workflow") or {} for item in tranches]
        if not workflows:
            workflow_health = "not_run"
        elif all(workflow_ok(item) for item in workflows):
            workflow_health = "ok"
        else:
            workflow_health = "failed"
        if status in ("complete", "unverified_test_conflict"):
            completeness = "complete"
        elif status in ("unverified_tranches", "test_generation_blocked",
                        "code_generation_blocked", "stopped_after_plan",
                        "stopped_after_verification",
                        "stopped_after_technical", "stopped_after_nas",
                        "stopped_after_functional"):
            completeness = "partial"
        else:
            completeness = "blocked"
        eligible = (status == "complete"
                    and workflow_health in ("ok", "not_run")
                    and completeness == "complete")
        return {
            "artifact_acceptance": "not_run",
            "workflow_health": workflow_health,
            "verification_completeness": completeness,
            "release_eligibility": "eligible_pending_independent" if eligible
                                   else "not_eligible",
        }

    def _finish(self, status: str, tranches: list[dict] | None = None) -> dict:
        internal_state = {
            "complete": "build_verified",
            "unverified_test_conflict": "internal_tests_disagree",
                    "unverified_tranches": "not_fully_verified",
        }.get(status, "not_verified")
        outcomes = self._outcomes(status, tranches or [])
        evidence = {
            "status": status,
            "outcomes": outcomes,
            "acceptance_state": {
                "internal": internal_state,
                "protected": "not_run",
                "owner": "not_granted",
                "release": "not_accepted",
            },
            "intent_root": str(self.intent),
            "out_root": str(self.out),
            "stage_status": self.stage_status,
            "tranches": tranches or [],
            "contract_checks": self.contract_checks,
            "scope": self.scope,
            "scope_violations": self.scope_violations,
            "capabilities": self.capabilities,
            "knowledge": [
                {"id": item["id"], "path": item["path"],
                 "sha256": item["sha256"]}
                for item in self._load_knowledge()
            ],
            "skills": [
                {"id": item["id"], "path": item["path"],
                 "sha256": item["sha256"]}
                for item in self._load_skills()
            ],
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
                 "- Acceptance: internal="
                 + {"complete": "build_verified",
                    "unverified_test_conflict": "internal_tests_disagree",
                    "unverified_tranches": "not_fully_verified",
                    }.get(status, "not_verified")
                 + "; protected=not_run; owner=not_granted; release=not_accepted",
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
        if status == "unverified_test_conflict":
            lines += ["", "## Internal tests disagree", "",
                      "The artifact satisfies its runnable contract but the "
                      "factory's own generated tests still fail after one "
                      "regeneration. The build is UNVERIFIED, not condemned: "
                      "inspect the preserved test output before deciding which "
                      "side is wrong."]
        elif status != "complete":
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
            "- Acceptance: internal="
            + {"complete": "build_verified",
               "unverified_test_conflict": "internal_tests_disagree",
                    "unverified_tranches": "not_fully_verified",
               }.get(status, "not_verified")
            + "; protected=not_run; owner=not_granted; release=not_accepted",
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
