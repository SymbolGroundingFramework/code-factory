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
    return subprocess.run([sys.executable, "-m", "units", *args],
                          cwd=str(WORKSPACE), env=env, capture_output=True,
                          text=True, timeout=30, check=False)


def convert(value, source, target):
    result = run("--value", str(value), "--from", source, "--to", target)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["unit"] == target
    return data["value"]


def test_length_conversions():
    assert convert(1, "km", "m") == 1000
    assert convert(1, "mi", "km") == 1.609344
    assert math.isclose(convert(1, "ft", "m"), 0.3048, rel_tol=1e-12)
    assert math.isclose(convert(1, "in", "cm"), 2.54, rel_tol=1e-12)


def test_mass_conversions():
    assert convert(1, "kg", "g") == 1000
    assert math.isclose(convert(1, "lb", "kg"), 0.45359237, rel_tol=1e-12)
    assert math.isclose(convert(1, "oz", "g"), 28.349523125, rel_tol=1e-12)


def test_temperature_conversions():
    assert convert(0, "c", "f") == 32
    assert convert(100, "c", "k") == 373.15
    assert math.isclose(convert(32, "f", "c"), 0, abs_tol=1e-9)
    assert math.isclose(convert(273.15, "k", "c"), 0, abs_tol=1e-9)


def test_invalid_input_fails():
    for args in [("--value", "1", "--from", "km", "--to", "kg"),
                 ("--value", "1", "--from", "parsec", "--to", "m"),
                 ("--value", "abc", "--from", "m", "--to", "km")]:
        result = run(*args)
        assert result.returncode != 0
        assert result.stderr.strip()
        assert result.stdout.strip() == ""
