import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "hello", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def test_default_greeting():
    result = run()
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Hello, world!\n"


def test_named_greeting():
    result = run("--name", "Ada")
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Hello, Ada!\n"


def test_unknown_option_fails():
    result = run("--bogus")
    assert result.returncode != 0
    assert result.stderr.strip()
