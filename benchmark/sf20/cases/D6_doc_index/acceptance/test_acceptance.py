import json
import os
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "docindex", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_incremental_index_and_search(tmp_path):
    docs = tmp_path / "docs"
    (docs / "sub").mkdir(parents=True)
    (docs / "a.txt").write_text("apple banana apple\n", encoding="utf-8")
    (docs / "sub" / "b.txt").write_text("banana cherry\n", encoding="utf-8")
    (docs / "skip.md").write_text("apple", encoding="utf-8")
    db = tmp_path / "index.sqlite3"

    first = run("--db", str(db), "index", "--dir", str(docs))
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout) == {
        "indexed": 2, "updated": 0, "removed": 0, "total": 2}

    found = run("--db", str(db), "search", "--query", "apple")
    assert found.returncode == 0, found.stderr
    assert json.loads(found.stdout) == [{"path": "a.txt", "score": 2}]

    both = run("--db", str(db), "search", "--query", "apple banana")
    assert json.loads(both.stdout) == [{"path": "a.txt", "score": 3}]

    again = run("--db", str(db), "index", "--dir", str(docs))
    assert json.loads(again.stdout) == {
        "indexed": 0, "updated": 0, "removed": 0, "total": 2}

    time.sleep(0.02)
    (docs / "a.txt").write_text("apple apple apple", encoding="utf-8")
    updated = run("--db", str(db), "index", "--dir", str(docs))
    assert json.loads(updated.stdout)["updated"] == 1

    (docs / "sub" / "b.txt").unlink()
    removed = run("--db", str(db), "index", "--dir", str(docs))
    assert json.loads(removed.stdout)["removed"] == 1
    assert json.loads(run("--db", str(db), "search",
                          "--query", "cherry").stdout) == []


def test_missing_and_invalid_inputs(tmp_path):
    missing = run("--db", str(tmp_path / "i.db"), "index",
                  "--dir", str(tmp_path / "nope"))
    assert missing.returncode != 0
    assert missing.stderr.strip()
    assert missing.stdout.strip() == ""
    db = tmp_path / "empty.db"
    empty_query = run("--db", str(db), "search", "--query", "  ")
    assert empty_query.returncode != 0
    assert empty_query.stderr.strip()
