"""Command line entry point for the code factory."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from code_factory import inventory
from code_factory.llm import DEFAULT_MODEL, LLMError, OpenRouterClient
from code_factory.pipeline import Factory, FactoryError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="code_factory")
    parser.add_argument("--version", action="version", version="code_factory 0.1.0")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build", help="build software from an INTENT corpus")
    p.add_argument("--assignment", help="single folder with intent/, knowledge/, skills/")
    p.add_argument("--intent", help="folder of Markdown/text intent files")
    p.add_argument("--knowledge", help="reference folder; not requirements")
    p.add_argument("--skills", help="skill folder; candidate methods, not requirements")
    p.add_argument("--out", required=True, help="output folder for artifacts and workspace")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--max-repairs", type=int, default=2)
    p.add_argument("--max-tranches", type=int)
    p.add_argument("--stop-after", choices=["functional", "nas", "technical",
                                            "verification", "plan", "build"],
                   default="build")
    p.add_argument("--timeout", type=int, default=240)
    p.add_argument("--max-output-tokens", type=int, default=32768)
    p.add_argument("--max-cost-usd", type=float, default=5.0)
    p.add_argument("--force", action="store_true", help="ignore cached stage artifacts")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    assignment = Path(args.assignment).resolve() if args.assignment else None
    if assignment is not None:
        intent = (Path(args.intent).resolve() if args.intent
                  else assignment / "intent")
        if not intent.is_dir() and assignment.is_dir():
            intent = assignment
        knowledge = (Path(args.knowledge).resolve() if args.knowledge
                     else assignment / "knowledge")
        skills = (Path(args.skills).resolve() if args.skills
                  else assignment / "skills")
    else:
        if not args.intent:
            print(json.dumps({"status": "error",
                              "error": "either --assignment or --intent is required"}))
            return 2
        intent = Path(args.intent).resolve()
        knowledge = args.knowledge
        skills = args.skills
    out = Path(args.out).resolve()
    if intent == out or str(out).startswith(str(intent) + "\\"):
        print(json.dumps({"status": "error",
                          "error": "output folder must not be inside the intent corpus"}))
        return 2
    if not intent.is_dir():
        print(json.dumps({"status": "error", "error": f"intent folder not found: {intent}"}))
        return 2
    client = OpenRouterClient(model=args.model, timeout=args.timeout,
                              max_tokens=args.max_output_tokens,
                              max_cost_usd=args.max_cost_usd)
    factory = Factory(intent, out, client, max_repairs=args.max_repairs,
                      max_tranches=args.max_tranches, stop_after=args.stop_after,
                      force=args.force, knowledge=knowledge,
                      skills=skills)
    try:
        evidence = factory.run()
    except (FactoryError, LLMError) as exc:
        print(json.dumps({"status": "error", "error": str(exc),
                          "out": str(out)}, indent=2))
        return 1
    summary = {
        "status": evidence["status"],
        "out": str(out),
        "artifacts": {key: str(out / name) for key, name in
                      (("inventory", "00_inventory.json"),
                       ("functional", "01_functional_spec.md"),
                       ("nas", "02_nas.md"),
                       ("akm", "02_akm.json"),
                       ("technical", "03_technical_spec.md"),
                       ("verification", "04_verification_strategy.md"),
                       ("implementation_plan", "05_implementation_plan.md"),
                       ("traceability", "06_traceability.json"),
                       ("report", "08_report.md"))},
        "usage": {"calls": client.usage.calls,
                  "input_tokens": client.usage.input_tokens,
                  "output_tokens": client.usage.output_tokens,
                  "cost_usd": client.usage.cost_usd,
                  "unknown_cost": client.usage.unknown_cost},
        "tranches": [{"id": t["id"], "status": t["status"]}
                     for t in evidence.get("tranches", [])],
    }
    print(json.dumps(summary, indent=2))
    return 0 if evidence["status"] in ("complete", "stopped_after_functional",
                                       "stopped_after_nas", "stopped_after_technical",
                                       "stopped_after_verification",
                                       "stopped_after_plan") else 1


if __name__ == "__main__":
    sys.exit(main())
