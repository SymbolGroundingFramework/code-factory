import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(skills, out, assignment="blender camera render"):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "skillselect", "--assignment", assignment,
         "--skills", str(skills), "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=30, check=False)


def make_skill(root, name, text):
    d = root / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(text, encoding="utf-8")


def test_selects_relevant_and_rejects_irrelevant(tmp_path):
    skills = tmp_path / "skills"
    make_skill(skills, "blender-scene",
               "Build a Blender camera path and render an animation.")
    make_skill(skills, "comfyui",
               "Submit a ComfyUI workflow and fetch the output video.")
    make_skill(skills, "cooking", "Bake bread and knead dough.")
    out = tmp_path / "selection.json"
    result = run(skills, out)
    assert result.returncode == 0, result.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert [s["id"] for s in data["selected"]] == ["blender-scene"]
    assert {s["id"] for s in data["rejected"]} == {"comfyui", "cooking"}
    assert data["selected"][0]["score"] >= 2


def test_empty_and_missing_directories(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    out = tmp_path / "out.json"
    result = run(empty, out)
    assert result.returncode == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == {"selected": [], "rejected": []}

    missing = tmp_path / "missing"
    result = run(missing, tmp_path / "missing.json")
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not (tmp_path / "missing.json").exists()
