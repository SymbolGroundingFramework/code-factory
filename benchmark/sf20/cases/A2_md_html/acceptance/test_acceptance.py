import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "mdhtml", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_converts_core_markdown(tmp_path):
    source = tmp_path / "in.md"
    source.write_text(
        "# Title\n\nHello **bold** and *italic* "
        "[link](https://example.com).\n\n- one\n- two\n",
        encoding="utf-8")
    out = tmp_path / "out.html"
    result = run("--in", str(source), "--out", str(out))
    assert result.returncode == 0, result.stderr
    html = out.read_text(encoding="utf-8")
    assert html.lower().startswith("<!doctype html>")
    assert "<h1>Title</h1>" in html
    assert "<strong>bold</strong>" in html
    assert "<em>italic</em>" in html
    assert '<a href="https://example.com">link</a>' in html
    assert "<ul>" in html and "<li>one</li>" in html and "<li>two</li>" in html
    assert "<p>" in html


def test_missing_input_fails_without_output(tmp_path):
    out = tmp_path / "out.html"
    result = run("--in", str(tmp_path / "missing.md"), "--out", str(out))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not out.exists()


def test_escapes_html_characters(tmp_path):
    source = tmp_path / "in.md"
    source.write_text("A <tag> & B\n", encoding="utf-8")
    out = tmp_path / "out.html"
    assert run("--in", str(source), "--out", str(out)).returncode == 0
    html = out.read_text(encoding="utf-8")
    assert "&lt;tag&gt;" in html and "&amp;" in html
