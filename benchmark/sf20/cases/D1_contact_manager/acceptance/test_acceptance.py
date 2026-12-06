import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "contacts", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_crud_search_and_persistence(tmp_path):
    db = tmp_path / "contacts.sqlite3"
    first = run("--db", str(db), "add", "--name", "Ada Lovelace",
                "--email", "ada@example.com", "--phone", "555-0100")
    assert first.returncode == 0, first.stderr
    contact = json.loads(first.stdout)
    assert contact["id"] == 1
    second = run("--db", str(db), "add", "--name", "Grace Hopper",
                 "--email", "grace@example.com", "--phone", "555-0200")
    assert json.loads(second.stdout)["id"] == 2

    listed = run("--db", str(db), "list")
    assert listed.returncode == 0, listed.stderr
    assert [c["name"] for c in json.loads(listed.stdout)] == [
        "Ada Lovelace", "Grace Hopper"]

    found = run("--db", str(db), "list", "--query", "grace")
    assert [c["id"] for c in json.loads(found.stdout)] == [2]
    found_phone = run("--db", str(db), "list", "--query", "0100")
    assert [c["id"] for c in json.loads(found_phone.stdout)] == [1]

    updated = run("--db", str(db), "update", "1", "--phone", "555-9999")
    assert updated.returncode == 0, updated.stderr
    assert json.loads(updated.stdout)["phone"] == "555-9999"
    assert json.loads(updated.stdout)["name"] == "Ada Lovelace"

    deleted = run("--db", str(db), "delete", "2")
    assert deleted.returncode == 0, deleted.stderr
    assert json.loads(deleted.stdout) == {"deleted": 2}
    remaining = run("--db", str(db), "list")
    assert [c["id"] for c in json.loads(remaining.stdout)] == [1]


def test_invalid_and_unknown_fail(tmp_path):
    db = tmp_path / "contacts.sqlite3"
    bad = run("--db", str(db), "add", "--name", "X", "--email", "bad",
              "--phone", "1")
    assert bad.returncode != 0
    assert bad.stderr.strip()
    assert bad.stdout.strip() == ""
    missing = run("--db", str(db), "update", "99", "--name", "Y")
    assert missing.returncode != 0
    assert missing.stderr.strip()
    assert missing.stdout.strip() == ""
    gone = run("--db", str(db), "delete", "99")
    assert gone.returncode != 0
    assert gone.stderr.strip()
