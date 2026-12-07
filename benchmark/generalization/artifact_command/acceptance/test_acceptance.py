import json
import os
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ["FACTORY_WORKSPACE"])


def run(out):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(WORKSPACE)
    return subprocess.run(
        [sys.executable, "-m", "artifactgen", "--out", str(out)],
        cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
        timeout=30, check=False)


def test_artifact_contract(tmp_path):
    out = tmp_path / "artifact.json"
    result = run(out)
    assert result.returncode == 0, result.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data == {"status": "ok",
                    "items": [{"name": "a", "qty": 2}],
                    "total": 2}


def test_invalid_parent_fails(tmp_path):
    out = tmp_path / "missing" / "artifact.json"
    result = run(out)
    assert result.returncode != 0
    assert result.stderr.strip()
    assert not out.exists()
