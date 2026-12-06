import csv
import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "csvclean", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_cleans_headers_rows_and_duplicates(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text(
        " Name , Age \n Alice , 30 \n,, \nAlice,30\nBob,25\n",
        encoding="utf-8")
    out = tmp_path / "out.csv"
    result = run("--in", str(source), "--out", str(out))
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary == {"rows_in": 4, "rows_out": 2, "removed": 2}
    with out.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["name", "age"]
    assert ["Alice", "30"] in rows
    assert ["Bob", "25"] in rows
    assert len(rows) == 3


def test_quoted_comma_is_one_field(tmp_path):
    source = tmp_path / "in.csv"
    source.write_text('name,note\n"Smith, John",ok\n', encoding="utf-8")
    out = tmp_path / "out.csv"
    assert run("--in", str(source), "--out", str(out)).returncode == 0
    with out.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[1][0] == "Smith, John"


def test_missing_input_and_duplicate_header_fail(tmp_path):
    out = tmp_path / "out.csv"
    missing = run("--in", str(tmp_path / "missing.csv"), "--out", str(out))
    assert missing.returncode != 0
    assert missing.stderr.strip()
    assert not out.exists()
    duplicate = tmp_path / "dup.csv"
    duplicate.write_text("a,a\n1,2\n", encoding="utf-8")
    result = run("--in", str(duplicate), "--out", str(out))
    assert result.returncode != 0
    assert result.stderr.strip()
