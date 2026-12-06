import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "jobs", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_retry_and_idempotent_runs(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    assert json.loads(run("--db", str(db), "add", "--name", "a",
                          "--action", "ok").stdout)["id"] == 1
    assert json.loads(run("--db", str(db), "add", "--name", "b",
                          "--action", "fail_once").stdout)["id"] == 2
    assert json.loads(run("--db", str(db), "add", "--name", "c",
                          "--action", "fail").stdout)["id"] == 3

    first = run("--db", str(db), "run")
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout) == {
        "processed": 3, "done": 1, "failed": 1, "pending": 1}

    second = run("--db", str(db), "run")
    assert second.returncode == 0, second.stderr
    assert json.loads(second.stdout) == {
        "processed": 1, "done": 1, "failed": 0, "pending": 0}

    third = run("--db", str(db), "run")
    assert json.loads(third.stdout) == {
        "processed": 0, "done": 0, "failed": 0, "pending": 0}

    status = run("--db", str(db), "status")
    assert json.loads(status.stdout) == {"pending": 0, "done": 2, "failed": 1}


def test_invalid_action_and_missing_db(tmp_path):
    db = tmp_path / "jobs.sqlite3"
    bad = run("--db", str(db), "add", "--name", "x", "--action", "explode")
    assert bad.returncode != 0
    assert bad.stderr.strip()
    assert bad.stdout.strip() == ""
    missing = run("--db", str(tmp_path / "absent.db"), "run")
    assert missing.returncode != 0
    assert missing.stderr.strip()
    blank = run("--db", str(db), "add", "--name", "  ", "--action", "ok")
    assert blank.returncode != 0
    assert blank.stderr.strip()
