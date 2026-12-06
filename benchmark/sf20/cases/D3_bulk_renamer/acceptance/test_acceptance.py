import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "renamer", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_dry_run_and_apply(tmp_path):
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    (tmp_path / "skip.md").write_text("s", encoding="utf-8")
    preview = run("--dir", str(tmp_path), "--pattern", "*.txt",
                  "--prefix", "new_")
    assert preview.returncode == 0, preview.stderr
    data = json.loads(preview.stdout)
    assert data["applied"] is False
    assert [r["from"] for r in data["renames"]] == ["a.txt", "b.txt"]
    assert [r["to"] for r in data["renames"]] == ["new_a.txt", "new_b.txt"]
    assert (tmp_path / "a.txt").exists()
    assert not (tmp_path / "new_a.txt").exists()

    applied = run("--dir", str(tmp_path), "--pattern", "*.txt",
                  "--prefix", "new_", "--apply")
    assert applied.returncode == 0, applied.stderr
    result = json.loads(applied.stdout)
    assert result["applied"] is True and result["count"] == 2
    assert (tmp_path / "new_a.txt").exists()
    assert (tmp_path / "new_b.txt").exists()
    assert (tmp_path / "a.txt").exists() is False


def test_collision_makes_no_changes(tmp_path):
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "new_a.txt").write_text("existing", encoding="utf-8")
    result = run("--dir", str(tmp_path), "--pattern", "*.txt",
                 "--prefix", "new_", "--apply")
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
    assert (tmp_path / "a.txt").exists()
    assert (tmp_path / "new_a.txt").read_text(encoding="utf-8") == "existing"


def test_missing_dir_and_empty_prefix_fail(tmp_path):
    missing = run("--dir", str(tmp_path / "nope"), "--pattern", "*",
                  "--prefix", "x_")
    assert missing.returncode != 0
    assert missing.stderr.strip()
    empty = run("--dir", str(tmp_path), "--pattern", "*", "--prefix", "")
    assert empty.returncode != 0
    assert empty.stderr.strip()
