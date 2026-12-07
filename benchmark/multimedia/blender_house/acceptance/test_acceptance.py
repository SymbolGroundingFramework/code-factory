import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
HOUSE = Path(__file__).resolve().parent.parent / "fixtures" / "house.json"


def run(out, blender):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "housepng", "--house", str(HOUSE),
         "--out", str(out), "--blender", blender],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=180, check=False)


def test_real_png_and_geometry(tmp_path):
    import pytest
    if os.environ.get("HOUSEPNG_REAL") != "1":
        pytest.skip("real Blender check not enabled")
    blender = os.environ["HOUSEPNG_BLENDER"]
    out = tmp_path / "out"
    result = run(out, blender)
    assert result.returncode == 0, result.stderr
    audit = json.loads((out / "scene_audit.json").read_text(encoding="utf-8"))
    objs = {o["name"].lower(): o["bounds"] for o in audit["objects"]}
    mass = objs["massing"]
    roof = objs["roof"]
    assert abs((mass[1][0] - mass[0][0]) - 30) < 1e-3
    assert abs((mass[1][1] - mass[0][1]) - 16) < 1e-3
    assert abs((roof[1][0] - roof[0][0]) - 33) < 1e-3
    assert abs((roof[1][1] - roof[0][1]) - 17.6) < 1e-3
    assert abs(roof[1][2] - 7.0) < 1e-3
    from PIL import Image, ImageStat
    image = Image.open(out / "house.png").convert("RGB")
    assert image.size == (640, 360)
    assert ImageStat.Stat(image.convert("L")).stddev[0] > 5
    assert len(set(image.getdata())) > 50
