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
    return subprocess.run([sys.executable, "-m", "tranchemgr2", "--plan",
                           str(plan_path), "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=120, check=False)


def test_valid_tranches_and_regression_stop(tmp_path):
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
    out = tmp_path / "good"
    result = run(plan, out)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"status": "complete",
                                         "tranches": ["T1", "T2"]}
    assert (out / "stats.py").is_file()

    broken = {"tranches": [
        plan["tranches"][0],
        {"id": "T2", "files": [
            {"path": "test_break.py", "content":
             "def test_break():\n    assert False\n"}]},
        {"id": "T3", "files": [
            {"path": "later.py", "content": "X = 1\n"}]},
    ]}
    out2 = tmp_path / "bad"
    result = run(broken, out2)
    assert result.returncode != 0
    assert result.stderr.strip()
    assert (out2 / "calc.py").read_text(encoding="utf-8").startswith("def add")
    assert not (out2 / "later.py").exists()
