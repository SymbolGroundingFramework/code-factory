import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])
HERE = Path(__file__).resolve().parent
HOUSE = HERE.parent / "fixtures" / "house.json"


def make_photos(tmp_path, names):
    photos = tmp_path / "photos"
    photos.mkdir()
    for name in names:
        (photos / name).write_bytes(b"\x89PNG\r\n\x1a\n")
    return photos


def run(photos, out, blender, house=HOUSE):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "housetour", "--photos", str(photos),
         "--house", str(house), "--out", str(out), "--blender", blender],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=120, check=False)


def test_fake_blender_builds_tour(tmp_path):
    photos = make_photos(tmp_path, ["front.png", "back-yard.png",
                                    "carport.png", "drone.png",
                                    "kitchen.png", "kitchen-BEST__staged.png"])
    out = tmp_path / "out"
    fake = HERE.parent / "fake_blender.py"
    result = run(photos, out, f'"{sys.executable}" "{fake}"')
    assert result.returncode == 0, result.stderr
    data = json.loads((out / "build.json").read_text(encoding="utf-8"))
    assert data["status"] == "built"
    assert (out / "house.blend").is_file()
    assert (out / "tour.mp4").is_file()
    assert (out / "scene.py").is_file()
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    by_name = {item["path"]: item for item in manifest["photos"]}
    assert by_name["front.png"]["role"] == "exterior"
    assert by_name["kitchen.png"]["role"] == "interior"
    assert by_name["kitchen-BEST__staged.png"]["staged"] is True
    assert by_name["kitchen.png"]["used"] is False
    report = (out / "report.md").read_text(encoding="utf-8")
    for heading in ("Source inventory", "Assumptions", "Observed vs inferred",
                    "Tool invocation", "Outputs", "Unknowns"):
        assert heading in report


def test_real_blender_video_is_encoded(tmp_path):
    import pytest
    if os.environ.get("HOUSETOUR_REAL") != "1":
        pytest.skip("real Blender video check not enabled")
    photos = Path(os.environ["HOUSETOUR_PHOTOS"])
    blender = os.environ["HOUSETOUR_BLENDER"]
    out = tmp_path / "real"
    result = run(photos, out, blender)
    assert result.returncode == 0, result.stderr
    video = out / "tour.mp4"
    assert video.is_file() and video.stat().st_size > 100_000
    head = video.read_bytes()[:64]
    assert b"ftyp" in head, head
    assert (out / "house.blend").is_file()
    frames = sorted((out / "frames").glob("*.png"))
    assert frames
    from PIL import Image, ImageStat
    sample = Image.open(frames[len(frames) // 2]).convert("RGB")
    stat = ImageStat.Stat(sample.convert("L"))
    assert stat.stddev[0] > 5, f"render is near-uniform: stddev={stat.stddev[0]}"
    assert len(set(sample.getdata())) > 50, "render has too few colors"
    assert frames[0].read_bytes() != frames[len(frames) // 2].read_bytes(), \
        "camera is static: first and middle frames are byte-identical"
    audit = json.loads((out / "scene_audit.json").read_text(encoding="utf-8"))
    objs = {o["name"].lower(): o["bounds"] for o in audit["objects"]}
    massing = objs["massing"]
    roof = objs["roof"]
    mass_w = massing[1][0] - massing[0][0]
    mass_d = massing[1][1] - massing[0][1]
    roof_w = roof[1][0] - roof[0][0]
    roof_d = roof[1][1] - roof[0][1]
    assert roof_w <= mass_w * 1.1 + 1e-6, (roof_w, mass_w)
    assert roof_d <= mass_d * 1.1 + 1e-6, (roof_d, mass_d)
    assert audit["house_visible"] is True


def test_no_exterior_fails_before_blender(tmp_path):
    photos = make_photos(tmp_path, ["kitchen.png", "office.png"])
    out = tmp_path / "out"
    fake = HERE.parent / "fake_blender.py"
    result = run(photos, out, f'"{sys.executable}" "{fake}"')
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (out / "build.json").exists()


def test_blender_failure_is_not_success(tmp_path):
    photos = make_photos(tmp_path, ["front.png"])
    out = tmp_path / "out"
    fail = HERE.parent / "fake_blender_fail.py"
    result = run(photos, out, f'"{sys.executable}" "{fail}"')
    assert result.returncode != 0
    assert '"status": "built"' not in result.stdout
    assert not (out / "tour.mp4").exists()


