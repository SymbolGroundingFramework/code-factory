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
    return subprocess.run([sys.executable, "-m", "dupfind", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def test_finds_groups_and_ignores_unique(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "a.bin").write_bytes(b"same-bytes")
    (tmp_path / "nested" / "b.bin").write_bytes(b"same-bytes")
    (tmp_path / "unique.bin").write_bytes(b"different")
    (tmp_path / "empty1").write_bytes(b"")
    (tmp_path / "empty2").write_bytes(b"")
    result = run(str(tmp_path))
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    groups = {g["sha256"]: g for g in data["groups"]}
    same = hashlib.sha256(b"same-bytes").hexdigest()
    empty = hashlib.sha256(b"").hexdigest()
    assert same in groups and empty in groups
    assert groups[same]["paths"] == ["a.bin", "nested/b.bin"]
    assert groups[same]["size"] == 10
    assert groups[empty]["paths"] == ["empty1", "empty2"]
    assert len(data["groups"]) == 2


def test_missing_path_fails(tmp_path):
    result = run(str(tmp_path / "missing"))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
