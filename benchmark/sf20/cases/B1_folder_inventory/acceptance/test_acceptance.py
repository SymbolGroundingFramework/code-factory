import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "folderinv", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_inventory_and_duplicates(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("same", encoding="utf-8")
    (tmp_path / "sub" / "b.txt").write_text("same", encoding="utf-8")
    (tmp_path / "c.txt").write_text("diff", encoding="utf-8")
    result = run(str(tmp_path))
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["files"] == 3
    assert data["dirs"] == 1
    assert data["total_bytes"] == 12
    assert len(data["duplicates"]) == 1
    group = data["duplicates"][0]
    assert group["paths"] == ["a.txt", "sub/b.txt"]
    assert group["sha256"] == hashlib.sha256(b"same").hexdigest()


def test_missing_path_fails(tmp_path):
    result = run(str(tmp_path / "missing"))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
