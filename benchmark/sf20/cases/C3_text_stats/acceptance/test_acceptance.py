import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "textstats", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def test_counts_and_top(tmp_path):
    source = tmp_path / "in.txt"
    source.write_text("The cat and the dog.\nThe cat!\n", encoding="utf-8")
    result = run("--in", str(source))
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["lines"] == 2
    assert data["words"] == 7
    assert data["characters"] == len(source.read_text(encoding="utf-8"))
    assert data["unique_words"] == 4
    assert data["top"][0] == {"word": "the", "count": 3}
    assert data["top"][1] == {"word": "cat", "count": 2}
    assert [item["word"] for item in data["top"][2:]] == ["and", "dog"]


def test_empty_file_and_missing(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    result = run("--in", str(empty))
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["lines"] == 0 and data["words"] == 0
    assert data["top"] == []
    missing = run("--in", str(tmp_path / "missing.txt"))
    assert missing.returncode != 0
    assert missing.stderr.strip()
    assert missing.stdout.strip() == ""
