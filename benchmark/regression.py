"""Run independent acceptance for every benchmark case with a built workspace.

Usage: py -3.12 benchmark/regression.py
Writes benchmark/regression_results.csv and prints a summary.
This is an execution harness, not a factory component.
"""
from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "sf20" / "cases"


def natural(path: Path):
    return [int(part) if part.isdigit() else part
            for part in re.split(r"(\d+)", path.name)]


def latest_build(case: Path) -> Path | None:
    builds = []
    for path in case.iterdir():
        if not path.is_dir() or not path.name.startswith("out"):
            continue
        if not (path / "workspace").is_dir():
            continue
        evidence = path / "07_evidence.json"
        if evidence.is_file():
            import json
            status = json.loads(evidence.read_text(encoding="utf-8")).get("status", "")
            if str(status).startswith("stopped"):
                continue
            if str(status).startswith("blocked"):
                continue
        builds.append(path)
    return max(builds, key=natural) if builds else None


def main() -> int:
    rows = []
    for case in sorted(p for p in CASES.iterdir() if p.is_dir()):
        acceptance = case / "acceptance"
        build = latest_build(case)
        if not acceptance.is_dir() or build is None:
            continue
        workspace = (build / "workspace").resolve()
        env = os.environ.copy()
        env["PYTHONPATH"] = str(workspace)
        env["FACTORY_WORKSPACE"] = str(workspace)
        env["FACTORY_OUT"] = str(build.resolve())
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(acceptance)],
            cwd=str(build), env=env, capture_output=True, text=True,
            timeout=300, check=False)
        passed = int((re.search(r"(\d+) passed", proc.stdout) or [0, 0])[1])
        failed = int((re.search(r"(\d+) failed", proc.stdout) or [0, 0])[1])
        rows.append({
            "case": case.name,
            "build": build.name,
            "exit": proc.returncode,
            "passed": passed,
            "failed": failed,
            "acceptance": "PASS" if proc.returncode == 0 else "FAIL",
        })
        print(f"{case.name:24} {build.name:8} {rows[-1]['acceptance']:4} "
              f"{passed} passed, {failed} failed")

    out = ROOT / "regression_results.csv"
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else
                                ["case", "build", "exit", "passed", "failed",
                                 "acceptance"])
        writer.writeheader()
        writer.writerows(rows)
    total = len(rows)
    ok = sum(1 for row in rows if row["exit"] == 0)
    print(f"\n{ok}/{total} cases pass independent acceptance -> {out}")
    return 0 if total and ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
