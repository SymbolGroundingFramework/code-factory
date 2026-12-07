"""Executable obligation probes.

The prose reviewer failed qualification twice: plausible findings, no
correspondence to acceptance, and a known defect it could not see. This module
replaces "read the code and judge it" with "write a test and run it", because a
probe has an objective oracle: it fails or it does not.

The probes are generated from the obligation register and executed against the
artifact in place. They are advisory evidence, never a repair trigger by
themselves.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROBE_SYSTEM = """You write verification probes for an existing implementation.

You receive a list of obligations (id + statement), the package name, and the
public interface (module entry point and CLI). Return JSON only:

{"files": [{"path": "probe_req_001.py", "content": "...full pytest module..."}]}

Rules:
- Each probe test must fail if the obligation is not met, and pass if it is.
- Target the behaviour, not the implementation: invoke the CLI or the public
  entry point, read its output, and assert on what the obligation describes.
- One test per obligation, named test_<id lowercase>.
- Standard library plus the dependencies the implementation already uses.
- The tests run with the implementation on PYTHONPATH and its working directory
  as the current directory.
- No network, no interactive input, no absolute paths.
- Return complete files. No ellipses, no TODOs."""


def load_register(path: Path) -> list[dict]:
    """Read a saved obligation register (from coverage.extract_obligations)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "obligations" in data:
        return data["obligations"]
    if isinstance(data, list):
        return data
    return []


def synthesise(client, register: list[dict], package: str, entry: str,
               limit: int = 12) -> list[dict]:
    obligations = register[:limit]
    user = json.dumps({
        "obligations": obligations,
        "package": package,
        "entry": entry,
    }, indent=2)
    payload = client.complete_json(PROBE_SYSTEM, user)
    files = []
    for item in payload.get("files") or []:
        path = str(item.get("path", "")).replace("\\", "/").lstrip("/")
        content = item.get("content", "")
        if not path.endswith(".py") or ".." in path.split("/"):
            continue
        if content.startswith("```"):
            content = "\n".join(content.splitlines()[1:-1])
        files.append({"path": path, "content": content})
    return files


def run(workspace: Path, files: list[dict], timeout: int = 300) -> dict:
    """Execute the probes against the artifact and report each test's outcome."""
    probe_dir = workspace / "_obligation_probes"
    if probe_dir.exists():
        for path in sorted(probe_dir.glob("*.py")):
            path.unlink()
    else:
        probe_dir.mkdir(parents=True)
    for item in files:
        name = Path(item["path"]).name
        if not re.match(r"^(test_|.*_test)", name):
            # pytest collects test_*.py by default; an uncollected probe is worse
            # than no probe because it reports success by silence.
            name = "test_" + name
        (probe_dir / name).write_text(item["content"], encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(workspace)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(probe_dir), "-q", "--tb=line",
         "-p", "no:cacheprovider"],
        cwd=str(workspace), env=env, capture_output=True, text=True,
        timeout=timeout, check=False)
    text = (proc.stdout or "") + (proc.stderr or "")
    passed = [m.group(1) for m in re.finditer(r"^(probe_\S+?::\S+) PASSED", text,
                                              re.M)]
    failed = sorted(set(re.findall(r"^FAILED\s+(\S+)", text, re.MULTILINE)))
    summary_passed = int((re.search(r"(\d+) passed", text) or [0, 0])[1])
    return {"passed": summary_passed, "failed": len(failed),
            "failing": [name.split("::")[-1] for name in failed],
            "exit": proc.returncode,
            "tail": "\n".join(text.strip().splitlines()[-6:])}
