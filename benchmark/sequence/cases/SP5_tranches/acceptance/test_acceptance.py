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
    plan_path.parent.mkdir(parents=True, exist_ok=True)
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "tranchemgr", "--plan",
                           str(plan_path), "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=120, check=False)


def test_two_tranches_pass_and_stay_green(tmp_path):
    plan = {"tranches": [
        {"id": "T1", "files": [
            {"path": "calc.py", "content": "def add(a,b):\n    return a+b\n"},
            {"path": "test_calc.py", "content":
             "from calc import add\n\ndef test_add():\n    assert add(2,3)==5\n"}]},
        {"id": "T2", "files": [
            {"path": "stats.py", "content":
             "from calc import add\n\ndef total(xs):\n    return sum(xs)\n"},
            {"path": "test_stats.py", "content":
             "from stats import total\n\ndef test_total():\n    assert total([1,2])==3\n"}]},
    ]}
    out = tmp_path / "out"
    result = run(plan, out)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data == {"status": "complete", "tranches": ["T1", "T2"],
                    "tests_passed": True}
    assert (out / "calc.py").is_file() and (out / "stats.py").is_file()


def test_regression_stops_later_tranche(tmp_path):
    plan = {"tranches": [
        {"id": "T1", "files": [
            {"path": "calc.py", "content": "def add(a,b):\n    return a+b\n"},
            {"path": "test_calc.py", "content":
             "from calc import add\n\ndef test_add():\n    assert add(2,3)==5\n"}]},
        {"id": "T2", "files": [
            {"path": "test_break.py", "content":
             "def test_break():\n    assert False\n"}]},
        {"id": "T3", "files": [
            {"path": "later.py", "content": "X = 1\n"}]},
    ]}
    out = tmp_path / "out"
    result = run(plan, out)
    assert result.returncode != 0
    data = json.loads(result.stdout)
    assert data["status"] == "failed" and data["tranche"] == "T2"
    assert not (out / "later.py").exists()


def test_unsafe_path_rejected(tmp_path):
    plan = {"tranches": [
        {"id": "T1", "files": [{"path": "../escape.py", "content": "X=1\n"}]}]}
    out = tmp_path / "out"
    result = run(plan, out)
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (tmp_path / "escape.py").exists()
