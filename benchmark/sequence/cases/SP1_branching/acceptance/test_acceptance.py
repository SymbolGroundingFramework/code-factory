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
    return subprocess.run([sys.executable, "-m", "flowrun", "--plan",
                           str(plan_path), "--out", str(out)],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_branching_and_intermediate_results(tmp_path):
    out = tmp_path / "out"
    plan = {"tasks": [
        {"id": "T1", "op": "const", "value": "hello", "depends_on": []},
        {"id": "T2", "op": "upper", "input": "${T1}", "depends_on": ["T1"]},
        {"id": "T3", "op": "const", "value": "world", "depends_on": []},
        {"id": "T4", "op": "concat", "parts": ["${T2}", "${T3}"],
         "depends_on": ["T2", "T3"]},
        {"id": "T5", "op": "write", "path": "sub/out.txt", "input": "${T4}",
         "depends_on": ["T4"]},
    ]}
    result = run(plan, out)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["executed"] == 5
    assert data["outputs"]["T4"] == "HELLOworld"
    assert data["files"] == ["sub/out.txt"]
    assert (out / "sub" / "out.txt").read_text(encoding="utf-8") == "HELLOworld"
    order = data["order"]
    assert order.index("T1") < order.index("T2") < order.index("T4")
    assert order.index("T3") < order.index("T4") < order.index("T5")


def test_cycle_and_unknown_placeholder_rejected(tmp_path):
    cycle = {"tasks": [
        {"id": "T1", "op": "upper", "input": "${T2}", "depends_on": ["T2"]},
        {"id": "T2", "op": "upper", "input": "${T1}", "depends_on": ["T1"]},
    ]}
    result = run(cycle, tmp_path / "out")
    assert result.returncode != 0
    assert result.stderr.strip()

    unknown = {"tasks": [
        {"id": "T1", "op": "upper", "input": "${MISSING}", "depends_on": []},
    ]}
    result = run(unknown, tmp_path / "out2")
    assert result.returncode != 0
    assert result.stderr.strip()
