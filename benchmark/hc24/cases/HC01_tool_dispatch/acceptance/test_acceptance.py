import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(request, cwd=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "tooldispatch", "--request", json.dumps(request)],
        cwd=str(cwd or WORKSPACE), env=env, capture_output=True, text=True,
        timeout=30, check=False)


def test_calculator_and_timestamp():
    calc = run({"tool": "calculator", "args": {"expression": "2+3*4"}})
    assert calc.returncode == 0, calc.stderr
    assert json.loads(calc.stdout) == {"tool": "calculator", "result": 14}

    stamp = run({"tool": "timestamp", "args": {}})
    assert stamp.returncode == 0, stamp.stderr
    result = json.loads(stamp.stdout)
    assert result["tool"] == "timestamp"
    assert result["result"].endswith("Z")


def test_file_reader_and_containment(tmp_path):
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    ok = run({"tool": "file_reader", "args": {"path": "note.txt"}}, cwd=tmp_path)
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["result"] == "hello"

    escape = run({"tool": "file_reader", "args": {"path": "../outside.txt"}})
    assert escape.returncode != 0
    assert escape.stderr.strip()
    assert escape.stdout.strip() == ""


def test_unknown_tool_and_bad_args():
    for request in ({"tool": "shell", "args": {}},
                    {"tool": "calculator", "args": {"expression": "2+", "extra": 1}},
                    {"tool": "file_reader", "args": {"path": 3}}):
        result = run(request)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert result.stdout.strip() == ""
