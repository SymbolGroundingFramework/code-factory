import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(plan, out, state, steps):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    plan_path = out.parent / "plan.json"
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "resumer", "--plan", str(plan_path),
         "--state", str(state), "--out", str(out), "--max-steps", str(steps)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=60, check=False)


def plan():
    return {"tasks": [
        {"id": "T1", "op": "append", "path": "log.txt", "text": "A",
         "depends_on": []},
        {"id": "T2", "op": "append", "path": "log.txt", "text": "B",
         "depends_on": ["T1"]},
        {"id": "T3", "op": "append", "path": "log.txt", "text": "C",
         "depends_on": ["T2"]},
    ]}


def test_pause_resume_no_duplicate_effects(tmp_path):
    out = tmp_path / "out"
    state = tmp_path / "state.json"
    first = run(plan(), out, state, 1)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)["status"] == "paused"
    assert (out / "log.txt").read_text(encoding="utf-8") == "A"

    second = run(plan(), out, state, 1)
    assert second.returncode == 0, second.stderr
    assert json.loads(second.stdout)["status"] == "paused"
    assert (out / "log.txt").read_text(encoding="utf-8") == "AB"

    third = run(plan(), out, state, 5)
    assert third.returncode == 0, third.stderr
    assert json.loads(third.stdout)["status"] == "complete"
    assert (out / "log.txt").read_text(encoding="utf-8") == "ABC"

    again = run(plan(), out, state, 5)
    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout)["status"] == "complete"
    assert (out / "log.txt").read_text(encoding="utf-8") == "ABC"


def test_corrupt_state_fails(tmp_path):
    out = tmp_path / "out"
    state = tmp_path / "state.json"
    state.write_text("{not json", encoding="utf-8")
    result = run(plan(), out, state, 2)
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (out / "log.txt").exists()
