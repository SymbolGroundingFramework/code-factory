import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "tasks", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_state_machine_and_persistence(tmp_path):
    db = tmp_path / "tasks.sqlite3"
    first = run("--db", str(db), "add", "--title", "write")
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout) == {"id": 1, "title": "write",
                                        "status": "pending"}
    second = run("--db", str(db), "add", "--title", "review")
    assert json.loads(second.stdout)["id"] == 2

    started = run("--db", str(db), "start", "1")
    assert started.returncode == 0, started.stderr
    assert json.loads(started.stdout)["status"] == "active"
    done = run("--db", str(db), "done", "1")
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["status"] == "done"

    listed = run("--db", str(db), "list")
    rows = json.loads(listed.stdout)
    assert [(r["id"], r["status"]) for r in rows] == [
        (1, "done"), (2, "pending")]

    deleted = run("--db", str(db), "delete", "2")
    assert json.loads(deleted.stdout) == {"deleted": 2}
    assert [r["id"] for r in json.loads(run("--db", str(db), "list").stdout)] == [1]


def test_invalid_transitions_and_unknowns(tmp_path):
    db = tmp_path / "tasks.sqlite3"
    run("--db", str(db), "add", "--title", "x")
    done_pending = run("--db", str(db), "done", "1")
    assert done_pending.returncode != 0
    assert done_pending.stderr.strip()
    assert done_pending.stdout.strip() == ""
    unknown = run("--db", str(db), "start", "99")
    assert unknown.returncode != 0
    assert unknown.stderr.strip()
    blank = run("--db", str(db), "add", "--title", "  ")
    assert blank.returncode != 0
    assert blank.stderr.strip()
