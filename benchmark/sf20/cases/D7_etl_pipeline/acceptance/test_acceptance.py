import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "etl", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_transform_and_reject_rows(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text(
        "id,name,amount\n"
        "1, Alice ,1.5\n"
        "2,Bob,2\n"
        "3,,3\n"
        "4,Carol,-1\n"
        "1,Duplicate,4\n"
        "x,Eve,5\n"
        "6, Frank ,0\n",
        encoding="utf-8")
    out = tmp_path / "out.json"
    result = run("--in", str(source), "--out", str(out))
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["read"] == 7
    assert summary["written"] == 3
    assert summary["rejected"] == 4
    assert [e["line"] for e in summary["errors"]] == [4, 5, 6, 7]
    assert all(e["reason"] for e in summary["errors"])
    assert json.loads(out.read_text(encoding="utf-8")) == [
        {"id": 1, "name": "Alice", "amount": 1.5},
        {"id": 2, "name": "Bob", "amount": 2.0},
        {"id": 6, "name": "Frank", "amount": 0.0},
    ]


def test_header_only_and_bad_header(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_text("id,name,amount\n", encoding="utf-8")
    out = tmp_path / "out.json"
    result = run("--in", str(source), "--out", str(out))
    assert result.returncode == 0, result.stderr
    assert json.loads(out.read_text(encoding="utf-8")) == []
    assert json.loads(result.stdout)["written"] == 0

    bad = tmp_path / "bad.csv"
    bad.write_text("id,who,amount\n1,A,1\n", encoding="utf-8")
    failed = run("--in", str(bad), "--out", str(out))
    assert failed.returncode != 0
    assert failed.stderr.strip()
    assert failed.stdout.strip() == ""


def test_missing_input_fails(tmp_path):
    result = run("--in", str(tmp_path / "missing.csv"),
                 "--out", str(tmp_path / "out.json"))
    assert result.returncode != 0
    assert result.stderr.strip()
