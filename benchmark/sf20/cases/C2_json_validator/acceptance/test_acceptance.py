import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "jsonfmt", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def test_formats_and_preserves_order(tmp_path):
    source = tmp_path / "in.json"
    source.write_text('{"b": 1, "a": [true, null, "x"]}', encoding="utf-8")
    result = run("--in", str(source))
    assert result.returncode == 0, result.stderr
    text = result.stdout
    assert text.endswith("\n")
    assert text.index('"b"') < text.index('"a"')
    assert json.loads(text) == {"b": 1, "a": [True, None, "x"]}
    assert '\n  "b"' in text


def test_indent_and_check(tmp_path):
    source = tmp_path / "in.json"
    source.write_text('{"a": 1}', encoding="utf-8")
    indented = run("--in", str(source), "--indent", "4")
    assert indented.returncode == 0
    assert '\n    "a": 1' in indented.stdout
    checked = run("--in", str(source), "--check")
    assert checked.returncode == 0
    assert checked.stdout == ""


def test_invalid_and_missing_fail(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    result = run("--in", str(bad))
    assert result.returncode != 0
    assert result.stderr.strip()
    assert result.stdout.strip() == ""
    missing = run("--in", str(tmp_path / "missing.json"))
    assert missing.returncode != 0
    assert missing.stderr.strip()
    negative = run("--in", str(bad), "--indent", "-2")
    assert negative.returncode != 0
    assert negative.stderr.strip()
