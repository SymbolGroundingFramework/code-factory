import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "backup", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_create_verify_restore_roundtrip(tmp_path):
    source = tmp_path / "src"
    (source / "nested").mkdir(parents=True)
    (source / "a.txt").write_bytes(b"alpha")
    (source / "nested" / "b.bin").write_bytes(bytes(range(16)))
    archive = tmp_path / "backup.zip"

    created = run("create", "--source", str(source), "--archive", str(archive))
    assert created.returncode == 0, created.stderr
    assert json.loads(created.stdout) == {"created": True, "files": 2}
    assert archive.exists()

    verified = run("verify", "--archive", str(archive))
    assert verified.returncode == 0, verified.stderr
    assert json.loads(verified.stdout) == {"valid": True, "files": 2}

    target = tmp_path / "restored"
    restored = run("restore", "--archive", str(archive), "--target", str(target))
    assert restored.returncode == 0, restored.stderr
    assert json.loads(restored.stdout) == {"restored": True, "files": 2}
    assert (target / "a.txt").read_bytes() == b"alpha"
    assert (target / "nested" / "b.bin").read_bytes() == bytes(range(16))


def test_corrupt_archive_and_nonempty_target_fail(tmp_path):
    source = tmp_path / "src"
    source.mkdir()
    (source / "a.txt").write_text("a", encoding="utf-8")
    archive = tmp_path / "backup.zip"
    run("create", "--source", str(source), "--archive", str(archive))
    corrupt = tmp_path / "corrupt.zip"
    corrupt.write_bytes(archive.read_bytes()[:10])
    verify = run("verify", "--archive", str(corrupt))
    assert verify.returncode != 0
    assert verify.stderr.strip()
    assert verify.stdout.strip() == ""

    target = tmp_path / "restored"
    target.mkdir()
    (target / "keep.txt").write_text("keep", encoding="utf-8")
    restore = run("restore", "--archive", str(archive), "--target", str(target))
    assert restore.returncode != 0
    assert restore.stderr.strip()
    assert (target / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_missing_inputs_fail(tmp_path):
    missing = run("create", "--source", str(tmp_path / "nope"),
                  "--archive", str(tmp_path / "x.zip"))
    assert missing.returncode != 0
    assert missing.stderr.strip()
    absent = run("verify", "--archive", str(tmp_path / "absent.zip"))
    assert absent.returncode != 0
    assert absent.stderr.strip()


def test_zip_slip_member_is_rejected(tmp_path):
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.writestr("../escape.txt", "bad")
    target = tmp_path / "restored"
    result = run("restore", "--archive", str(archive), "--target", str(target))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (tmp_path / "escape.txt").exists()
