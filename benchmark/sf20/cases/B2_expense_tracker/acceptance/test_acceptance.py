import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "expenses", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_add_list_summary_persist(tmp_path):
    db = tmp_path / "expenses.db"
    first = run("--db", str(db), "add", "--date", "2026-01-02",
                "--category", "food", "--amount", "12.50")
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)["id"] == 1
    second = run("--db", str(db), "add", "--date", "2026-01-03",
                 "--category", "travel", "--amount", "10")
    assert json.loads(second.stdout)["id"] == 2
    third = run("--db", str(db), "add", "--date", "2026-01-04",
                "--category", "food", "--amount", "10")
    assert json.loads(third.stdout)["id"] == 3

    listed = run("--db", str(db), "list")
    assert listed.returncode == 0, listed.stderr
    rows = json.loads(listed.stdout)
    assert [r["id"] for r in rows] == [1, 2, 3]
    assert rows[0]["amount"] == 12.5

    summary = run("--db", str(db), "summary")
    assert summary.returncode == 0, summary.stderr
    assert json.loads(summary.stdout) == {"food": 22.5, "travel": 10.0}


def test_invalid_input_fails(tmp_path):
    db = tmp_path / "expenses.db"
    result = run("--db", str(db), "add", "--date", "not-a-date",
                 "--category", "food", "--amount", "1")
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
    bad_amount = run("--db", str(db), "add", "--date", "2026-01-01",
                     "--category", "food", "--amount", "-3")
    assert bad_amount.returncode != 0
    assert bad_amount.stderr.strip()
