import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "md2pdf", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_produces_valid_ascii_pdf(tmp_path):
    source = tmp_path / "in.md"
    source.write_text("# Greeting\n\nHello PDF world.\n", encoding="utf-8")
    out = tmp_path / "out.pdf"
    result = run("--in", str(source), "--out", str(out))
    assert result.returncode == 0, result.stderr
    data = out.read_bytes()
    assert data.startswith(b"%PDF-1.4")
    assert data.rstrip().endswith(b"%%EOF")
    assert b"Greeting" in data
    assert b"Hello PDF world." in data


def test_missing_input_fails_without_output(tmp_path):
    out = tmp_path / "out.pdf"
    result = run("--in", str(tmp_path / "missing.md"), "--out", str(out))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not out.exists()
