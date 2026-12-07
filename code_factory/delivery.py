"""Delivery: turn an accepted workspace into an installable folder with a smoke test.

The factory's completion notion has been "my build checked out". Delivery is a
different claim: the artifact can be installed and answers its own interface from
the installed location. This module makes that a step rather than a ritual, and
records the smoke result as evidence.

Deliberately small: copy the package, write pyproject and README, run the smoke
command from the packaged directory, report.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def package(workspace: Path, name: str, *, version: str = "1.0.0",
            summary: str = "", usage: str = "", deps: list[str] | None = None,
            package_name: str | None = None,
            out_dir: Path | None = None) -> dict:
    """Copy one package out of a workspace into an installable folder."""
    workspace = Path(workspace)
    package_name = package_name or name
    source = workspace / package_name
    if not source.is_dir():
        raise FileNotFoundError(f"no package {package_name!r} in {workspace}")
    target = Path(out_dir) if out_dir else Path.cwd() / name
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    shutil.copytree(source, target / package_name,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    deps = deps or []
    dependency_lines = "".join(f'    "{item}",\n' for item in deps)
    (target / "pyproject.toml").write_text(
        "[build-system]\n"
        'requires = ["setuptools>=68"]\n'
        'build-backend = "setuptools.build_meta"\n\n'
        "[project]\n"
        f'name = "{name}"\n'
        f'version = "{version}"\n'
        f'description = "{summary[:80]}"\n'
        'requires-python = ">=3.12"\n'
        "dependencies = [\n" + dependency_lines + "]\n\n"
        "[tool.setuptools]\n"
        f'packages = ["{package_name}"]\n',
        encoding="utf-8")

    (target / "README.md").write_text(
        f"# {name}\n\n{summary}\n\n"
        "## Install\n\n```cmd\npy -3.12 -m pip install -e .\n```\n\n"
        "## Use\n\n```cmd\n" + usage + "\n```\n",
        encoding="utf-8")

    smoke = smoke_test(target, package_name)
    return {"path": str(target), "smoke": smoke}


def smoke_test(target: Path, package_name: str) -> dict:
    """Run the packaged interface from the packaged directory."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(target)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, "-m", package_name, "--version"],
                          cwd=str(target), env=env, capture_output=True,
                          text=True, timeout=120, check=False)
    return {"exit": proc.returncode,
            "stdout": (proc.stdout or "").strip()[:200],
            "stderr": (proc.stderr or "")[-300:],
            "ok": proc.returncode == 0 and bool((proc.stdout or "").strip())}


def delivery_record(workspace: Path, result: dict) -> dict:
    """The part of a delivery that belongs in evidence."""
    return {
        "packaged_to": result.get("path"),
        "install_smoke_ok": bool((result.get("smoke") or {}).get("ok")),
        "smoke": result.get("smoke"),
        "workspace": str(workspace),
    }
