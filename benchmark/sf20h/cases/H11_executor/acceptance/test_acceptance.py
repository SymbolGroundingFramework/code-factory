import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(plan, out):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    plan_path = out.parent / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "executor", "--plan",
                           str(plan_path), "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_topological_execution_and_files(tmp_path):
    out = tmp_path / "out"
    plan = {"tasks": [
        {"id": "T1", "op": "write", "path": "a.txt", "text": "A", "depends_on": []},
        {"id": "T2", "op": "append", "path": "a.txt", "text": "B",
         "depends_on": ["T1"]},
        {"id": "T3", "op": "write", "path": "sub/b.txt", "text": "C",
         "depends_on": ["T1"]},
    ]}
    result = run(plan, out)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["executed"] == 3
    assert set(data["files"]) == {"a.txt", "sub/b.txt"}
    assert data["order"][0] == "T1"
    assert data["order"].index("T2") > data["order"].index("T1")
    assert (out / "a.txt").read_text(encoding="utf-8") == "AB"
    assert (out / "sub" / "b.txt").read_text(encoding="utf-8") == "C"


def test_cycle_and_escape_rejected(tmp_path):
    cyclic = {"tasks": [
        {"id": "T1", "op": "write", "path": "a", "text": "A", "depends_on": ["T2"]},
        {"id": "T2", "op": "write", "path": "b", "text": "B", "depends_on": ["T1"]},
    ]}
    result = run(cyclic, tmp_path / "out")
    assert result.returncode != 0
    assert result.stderr.strip()

    escape = {"tasks": [
        {"id": "T1", "op": "write", "path": "../escape", "text": "A",
         "depends_on": []},
    ]}
    result = run(escape, tmp_path / "out2")
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (tmp_path / "escape").exists()
