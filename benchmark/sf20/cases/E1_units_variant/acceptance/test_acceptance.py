import json
import math
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run([sys.executable, "-m", "units2", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def convert(value, source, target):
    result = run("--value", str(value), "--from", source, "--to", target)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["unit"] == target
    return data["value"]


def test_speed_conversions():
    assert math.isclose(convert(1, "kph", "mps"), 1000 / 3600, rel_tol=1e-12)
    assert math.isclose(convert(1, "mph", "mps"), 0.44704, rel_tol=1e-12)
    assert math.isclose(convert(100, "kph", "mph"), 62.1371192237334,
                        rel_tol=1e-12)


def test_temperature_conversions():
    assert convert(0, "c", "f") == 32
    assert convert(212, "f", "c") == 100
    assert math.isclose(convert(100, "c", "k"), 373.15, rel_tol=1e-12)


def test_invalid_conversion_fails():
    for args in [("1", "kph", "c"), ("1", "warp", "mps"),
                 ("abc", "kph", "mph")]:
        value, source, target = args
        result = run("--value", value, "--from", source, "--to", target)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert result.stdout.strip() == ""
