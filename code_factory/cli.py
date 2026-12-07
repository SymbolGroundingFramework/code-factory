"""Command line entry point for the code factory."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from code_factory import inventory
from code_factory.llm import DEFAULT_MODEL, LLMError, OpenRouterClient
from code_factory import __version__
from code_factory.pipeline import Factory, FactoryError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="code_factory")
    parser.add_argument("--version", action="version",
                        version=f"code_factory {__version__}")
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
    # Two factory builds died on 300-second request timeouts with ~40k-token
    # inputs (EXP-11 S2b, EXP-13 A1). The client retries twice, so a real stall
    # costs three long waits; the default is raised so a slow-but-valid request
    # is not mistaken for a dead one.
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--temperature", type=float, default=0.2,
                   help="sampling temperature; exposed because determinism was "
                        "measured at 0.0 and it did NOT make repeated builds "
                        "identical (see results/DETERMINISM-EXP-11)")
    p.add_argument("--max-output-tokens", type=int, default=32768)
    p.add_argument("--max-cost-usd", type=float, default=5.0)
    p.add_argument("--force", action="store_true", help="ignore cached stage artifacts")
    p.add_argument("--plan-file",
                   help="JSON implementation plan to use instead of generating one")
    p.add_argument("--semantic-oracle", action="store_true",
                   help="run a qualified decode-and-compare check on converted "
                        "output and repair once if content does not survive")
    p.add_argument("--roundtrip-tests", action="store_true",
                   help="require one decode-and-compare test for converter "
                        "applications (MEASURED NULL: the test generator ignored "
                        "the rule over 3 builds; kept for reference)")
    p.add_argument("--test-coverage-gate", action="store_true",
                   help="ask the test stage once to cover constructs the intent "
                        "states literally (MEASURED NULL: identical medians to "
                        "the default over 3+3 builds; kept for reference only)")
    p.add_argument("--gap-policy", choices=["block", "downgrade"],
                   default="downgrade",
                   help="build and let the acceptance suite judge (default), or "
                        "stop before construction on a surviving gap")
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
                              max_cost_usd=args.max_cost_usd,
                              temperature=args.temperature)
    factory = Factory(intent, out, client, max_repairs=args.max_repairs,
                      max_tranches=args.max_tranches, stop_after=args.stop_after,
                      gap_policy=args.gap_policy,
                      test_coverage_gate=args.test_coverage_gate,
                      roundtrip_tests=args.roundtrip_tests,
                      semantic_oracle=args.semantic_oracle,
                      plan_file=args.plan_file,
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
