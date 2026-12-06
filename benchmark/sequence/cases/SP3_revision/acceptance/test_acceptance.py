import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(plan, revision, out):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    plan_path = out.parent / "plan.json"
    rev_path = out.parent / "revision.json"
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    rev_path.write_text(json.dumps(revision), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "replanner", "--plan", str(plan_path),
         "--revision", str(rev_path), "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=60, check=False)


def base_plan():
    return {"tasks": [
        {"id": "T1", "op": "write", "path": "base.txt", "text": "B",
         "depends_on": []},
        {"id": "T2", "op": "require", "path": "needs.txt",
         "depends_on": ["T1"]},
        {"id": "T3", "op": "write", "path": "done.txt", "text": "D",
         "depends_on": ["T2"]},
    ]}


def test_failed_task_replaced_and_preserved_effects(tmp_path):
    out = tmp_path / "out"
    revision = {"failed_task": "T2", "replacement": [
        {"id": "T2a", "op": "write", "path": "needs.txt", "text": "fixed",
         "depends_on": ["T1"]}]}
    result = run(base_plan(), revision, out)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["status"] == "complete" and data["revisions"] == 1
    assert (out / "base.txt").read_text(encoding="utf-8") == "B"
    assert (out / "needs.txt").read_text(encoding="utf-8") == "fixed"
    assert (out / "done.txt").read_text(encoding="utf-8") == "D"
    assert "T2" not in data["order"] and "T2a" in data["order"]
    assert data["order"].index("T1") < data["order"].index("T2a")


def test_no_matching_revision_fails(tmp_path):
    out = tmp_path / "out"
    revision = {"failed_task": "T9", "replacement": []}
    result = run(base_plan(), revision, out)
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (out / "done.txt").exists()
