"""Rebuild benchmark cases with the CURRENT factory and re-judge them.

`regression.py` only re-runs acceptance against builds that already exist, so it
reports history. This harness asks the live question: given the same frozen
intent and the same hidden acceptance, does today's factory still produce an
artifact that passes on the first build?

For each case it writes a fresh out dir (never reusing cached stage artifacts),
runs the factory, then runs the independent acceptance suite against the new
workspace, and records:

  - factory self-report status (complete / blocked / failed / stopped)
  - independent acceptance passed/failed
  - agreement between the two (the factory's verdict accuracy)
  - cost, tranches, wall time

Usage:
    py -3.12 benchmark/rebuild_regression.py --cases A1_hello C1_unit_conversion
    py -3.12 benchmark/rebuild_regression.py --all --limit 6
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
import winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FACTORY = ROOT.parent
CASES = ROOT / "sf20" / "cases"


def machine_env(name: str) -> str | None:
    """Read a machine-level environment variable without printing it."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Session Manager"
                            r"\Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
            return value
    except OSError:
        return None


def run(cmd: list[str], cwd: Path, env: dict, timeout: int,
        label: str) -> subprocess.CompletedProcess:
    started = time.time()
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True,
                          text=True, timeout=timeout, check=False)
    print(f"    {label}: exit={proc.returncode} in {time.time() - started:.0f}s",
          flush=True)
    return proc


def parse_build(stdout: str) -> dict:
    match = re.search(r"\{.*\}", stdout or "", re.S)
    if not match:
        return {"status": "no_json"}
    try:
        payload = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {"status": "bad_json"}
    return {
        "status": payload.get("status", "unknown"),
        "cost_usd": (payload.get("usage") or {}).get("cost_usd"),
        "tranches": len(payload.get("tranches") or []),
        "repairs": payload.get("repairs"),
        "elapsed_s": payload.get("elapsed_s"),
    }


def accept(case: Path, out: Path, env_base: dict) -> dict:
    workspace = (out / "workspace").resolve()
    env = env_base.copy()
    env["PYTHONPATH"] = str(workspace)
    env["FACTORY_WORKSPACE"] = str(workspace)
    env["FACTORY_OUT"] = str(out.resolve())
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = run([sys.executable, "-m", "pytest", "-q", str(case / "acceptance"),
                "--tb=no", "-p", "no:cacheprovider"],
               cwd=out.resolve(), env=env, timeout=600, label="acceptance")
    text = (proc.stdout or "") + (proc.stderr or "")
    passed = int((re.search(r"(\d+) passed", text) or [0, 0])[1])
    failed = int((re.search(r"(\d+) failed", text) or [0, 0])[1])
    errors = int((re.search(r"(\d+) error", text) or [0, 0])[1])
    return {"passed": passed, "failed": failed, "errors": errors,
            "exit": proc.returncode,
            "failing": sorted(set(re.findall(r"^FAILED\s+(\S+)", text,
                                            re.MULTILINE))),
            "tail": "\n".join(text.strip().splitlines()[-6:])}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="*", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--max-cost-usd", default="1.5")
    ap.add_argument("--stamp", default=time.strftime("%Y%m%d-%H%M%S"))
    args = ap.parse_args()

    available = sorted(p.name for p in CASES.iterdir() if p.is_dir())
    wanted = available if args.all else args.cases
    if not wanted:
        raise SystemExit("pass --cases ... or --all")
    unknown = [c for c in wanted if c not in available]
    if unknown:
        raise SystemExit(f"unknown cases: {unknown}")
    if args.limit:
        wanted = wanted[: args.limit]

    env_base = os.environ.copy()
    key = env_base.get("OPENROUTER_API_KEY") or machine_env("OPENROUTER_API_KEY")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY not found in process or machine env")
    env_base["OPENROUTER_API_KEY"] = key

    stamp = args.stamp
    rows = []
    for name in wanted:
        case = CASES / name
        if not (case / "intent").is_dir() or not (case / "acceptance").is_dir():
            print(f"{name}: skipped (no intent/acceptance)", flush=True)
            continue
        out = case / f"out_rebuild_{stamp}"
        print(f"[{name}] building -> {out.name}", flush=True)
        build_proc = run([sys.executable, "-m", "code_factory.cli", "build",
                          "--intent", str(case / "intent"), "--out", str(out),
                          "--max-cost-usd", args.max_cost_usd,
                          "--timeout", "300"],
                         cwd=FACTORY, env=env_base, timeout=args.timeout,
                         label="build")
        built = parse_build(build_proc.stdout)
        if not (out / "workspace").is_dir():
            result = {"passed": 0, "failed": 0, "errors": 0, "exit": -1,
                      "failing": [], "tail": "no workspace produced"}
        else:
            result = accept(case, out, env_base)
        artifact_ok = result["exit"] == 0 and result["passed"] > 0
        self_ok = built.get("status") == "complete"
        rows.append({
            "case": name,
            "build_status": built.get("status"),
            "artifact_pass": "PASS" if artifact_ok else "FAIL",
            "passed": result["passed"],
            "failed": result["failed"],
            "errors": result["errors"],
            "verdict_agrees": "yes" if artifact_ok == self_ok else "no",
            "cost_usd": built.get("cost_usd"),
            "tranches": built.get("tranches"),
            "failing": " ".join(result["failing"])[:300],
        })
        print(f"[{name}] {rows[-1]['artifact_pass']} "
              f"{result['passed']} passed / {result['failed']} failed; "
              f"factory said {built.get('status')} "
              f"(agree={rows[-1]['verdict_agrees']}); ${built.get('cost_usd')}",
              flush=True)

    csv_path = ROOT / f"rebuild_{stamp}.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]) if rows else
                                ["case"])
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / f"rebuild_{stamp}.json").write_text(
        json.dumps({"stamp": stamp, "rows": rows}, indent=2), encoding="utf-8")

    total = len(rows)
    ok = sum(1 for r in rows if r["artifact_pass"] == "PASS")
    agree = sum(1 for r in rows if r["verdict_agrees"] == "yes")
    print(f"\nfirst-build acceptance {ok}/{total} | verdict agreement "
          f"{agree}/{total} | results: {csv_path}", flush=True)
    return 0 if total and ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
