import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "logscan", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=60, check=False)


def test_counts_levels_and_malformed(tmp_path):
    source = tmp_path / "app.log"
    source.write_text(
        "2026-01-01 INFO started\n"
        "2026-01-01 ERROR broke\n"
        "2026-01-02 WARN slow\n"
        "2026-01-02 INFO done\n"
        "not a log line\n"
        "\n"
        "2026-01-03 TRACE unknown\n",
        encoding="utf-8")
    result = run("--in", str(source))
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["lines"] == 7
    assert data["malformed"] == 3
    assert data["by_level"] == {"DEBUG": 0, "INFO": 2, "WARN": 1, "ERROR": 1}


def test_level_filter_and_errors(tmp_path):
    source = tmp_path / "app.log"
    source.write_text("2026-01-01 INFO a\n2026-01-01 ERROR b\n", encoding="utf-8")
    filtered = run("--in", str(source), "--level", "ERROR")
    assert filtered.returncode == 0, filtered.stderr
    data = json.loads(filtered.stdout)
    assert data["by_level"] == {"ERROR": 1}
    assert data["lines"] == 2 and data["malformed"] == 0
    bad_level = run("--in", str(source), "--level", "TRACE")
    assert bad_level.returncode != 0
    assert bad_level.stderr.strip()
    assert bad_level.stdout.strip() == ""
    missing = run("--in", str(tmp_path / "missing.log"))
    assert missing.returncode != 0
    assert missing.stderr.strip()
