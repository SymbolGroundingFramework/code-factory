import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(sources, out):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "skillharvest", "--sources", str(sources),
         "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=30, check=False)


def test_harvest_creates_candidate_skills_and_provenance(tmp_path):
    sources = tmp_path / "sources"
    sources.mkdir()
    (sources / "blender-camera.md").write_text(
        "# Blender Camera\n\nUse bpy to animate a camera.\n", encoding="utf-8")
    (sources / "comfyui.md").write_text(
        "# ComfyUI Workflow\n\nSubmit a workflow to the API.\n", encoding="utf-8")
    out = tmp_path / "out"
    result = run(sources, out)
    assert result.returncode == 0, result.stderr
    report = json.loads((out / "harvest_report.json").read_text(encoding="utf-8"))
    assert report["sources"] == 2 and report["skills"] == 2
    skill = (out / "skills" / "blender-camera" / "SKILL.md").read_text(encoding="utf-8")
    assert "Status: candidate" in skill and "Qualified: false" in skill
    prov = json.loads((out / "skills" / "blender-camera" / "provenance.json")
                      .read_text(encoding="utf-8"))
    assert Path(prov["source"]).name == "blender-camera.md"
    assert prov["qualified"] is False and prov["sha256"]


def test_duplicates_and_empty_and_missing(tmp_path):
    sources = tmp_path / "sources"
    sources.mkdir()
    text = "# Same\n\nDuplicate body.\n"
    (sources / "a.md").write_text(text, encoding="utf-8")
    (sources / "b.md").write_text(text, encoding="utf-8")
    out = tmp_path / "out"
    result = run(sources, out)
    assert result.returncode == 0, result.stderr
    report = json.loads((out / "harvest_report.json").read_text(encoding="utf-8"))
    assert report["skills"] == 1 and report["duplicates"] == 1

    empty = tmp_path / "empty"
    empty.mkdir()
    result = run(empty, tmp_path / "empty_out")
    assert result.returncode == 0
    report = json.loads((tmp_path / "empty_out" / "harvest_report.json")
                        .read_text(encoding="utf-8"))
    assert report["sources"] == 0

    result = run(tmp_path / "missing", tmp_path / "missing_out")
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (tmp_path / "missing_out" / "harvest_report.json").exists()
