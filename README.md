# Code Factory

A local, specification-driven software factory. It reads a folder of INTENT
documents, reconstructs requirements, produces NAS/AKM and a technical design,
plans dependency-ordered tranches, generates tests and code, runs real tests and
a workflow, repairs failures within bounds, and reports what was actually
verified.

This repository is the factory itself, not a generated application.

## Status

Working for small Python applications under independent acceptance. Not yet a
general-purpose factory for complex, brownfield or long-horizon systems. See
[Limits and known issues](#limits-and-known-issues).

## Requirements

- Windows 11 (primary), Python 3.12 recommended (`py -3.12`)
- `pytest` for factory tests and generated test suites
- An OpenRouter API key
- Default model: `deepseek/deepseek-v4.1-flash-1017`

Runtime code uses the Python standard library. No database, Docker, GitHub or
remote repository is required.

## Setup

Set the key in the environment; never commit it:

```cmd
set OPENROUTER_API_KEY=sk-or-...
```

Optional overrides:

```cmd
set OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

## Quick start

From this repository root:

```cmd
py -3.12 -m code_factory build --intent demo\intent --out demo\out
```

Inspect:

```text
demo\out\SUMMARY.md       short owner-facing result
demo\out\08_report.md     detailed evidence
demo\out\workspace\       generated application
demo\out\tests\           frozen generated tests
```

Run the generated application, for example:

```cmd
cd demo\out\workspace
py -3.12 -m wordfreq --help
```

## Command options

```text
py -3.12 -m code_factory build --intent DIR --out DIR [options]

--model MODEL            OpenRouter model (default deepseek/deepseek-v4.1-flash-1017)
--max-repairs N          bounded repair attempts per tranche (default 2)
--max-tranches N         stop after N tranches
--max-cost-usd N         finite reported-spend ceiling (default 5.0)
--max-output-tokens N    per-call output limit
--timeout N              HTTP timeout seconds
--stop-after STAGE       functional|nas|technical|verification|plan|build
--force                  ignore cached stage artifacts
```

Run `py -3.12 -m code_factory --help` for the current list.

## What a run produces

```text
00_inventory.json            files, hashes, formats, support disposition
00_coverage.json             discovery/parse/segment/claim coverage
corpus/segments.jsonl        bounded segments with line ranges
corpus/claims.json           atomic claims with source refs and status
01_functional_spec.md        functional description + requirements
01_active_context.json       current authority; rejected/superseded excluded
02_nas.md / 02_nas.json      normative obligations
02_akm.json                  components, interfaces, decisions
03_technical_spec.md         technical design
04_verification_strategy.md  verification approach
05_implementation_plan.md    tranche DAG and ordered steps
05_gap_analysis.json         requirements-to-design/plan gaps
tests/<tranche>/             frozen tests, plan, scope report
workspace/                   generated application
07_evidence.json             calls, costs, test/workflow/lint results
08_report.md                 detailed report
SUMMARY.md                   concise owner-facing result
progress.jsonl               milestone progress
```

## How to judge a run

Do not trust a green generated test suite by itself. The reliable gate is an
**independent acceptance suite** you author before the build and keep outside
`workspace/`.

A build can be `verified` internally and still fail external acceptance. Treat
`SUMMARY.md`/`08_report.md` as evidence to inspect, not as a guarantee.

## Tests

Factory tests:

```cmd
py -3.12 -m pytest -q tests
```

Expected: 48 passing.

## Repository layout

```text
code_factory/     factory source
tests/            factory tests
docs/             frozen specification, philosophy, NAS/AKM templates
benchmark/        benchmark definitions, specs and independent acceptance
demo/intent/      small example intent corpus
```

Benchmark outputs are intentionally not committed.

## Benchmarks

- `benchmark/sf50_benchmark.md` — broad application curriculum
- `benchmark/sf20h_benchmark.md` — LLM/coding-harness applications
- `benchmark/sf_hc24_benchmark.md` — coding-harness mechanisms
- `benchmark/sf_adv24_benchmark.md` — exact contracts, architecture, recovery
- `benchmark/sequence_planning_benchmark.md` — branching, revision, resume
- `benchmark/sf_lh20_benchmark.md` — gated long-horizon backlog

Each case keeps `intent/` and `acceptance/`; generated `out*/` is disposable.

## Recent mechanisms (2026-12)

Three defects found by building a real assignment (a photo-to-video house film
app) are now mechanisms rather than notes:

- **Contract-literal preservation.** Synthesis stages summarise, and summarising
  silently drops exact identifiers — module names, subcommands, flags, output
  filenames, stable error codes. `contract_literals()` extracts those from prose
  intent (backticked names, `--flags`, `*.json` filenames, `UPPER_CASE` codes),
  the technical stage is *grounded* with that list, and a bounded repair runs if
  the spec still omits any. Measured: a spec that dropped 14 identifiers was
  repaired; a later spec stopped declaring named commands "OPEN / not present in
  the supplied claims" entirely.
- **Syntax is validated at generation time.** `_code_valid` previously checked
  only paths and the local-attribute rule, so a file with a syntax error was
  written to disk and only failed at pytest. Both validators now `ast.parse`
  every `.py` file and report path plus line.
- **Markdown fences are stripped.** Models wrap file bodies in ```python even
  when asked for raw content; unstripped, that is a line-1 syntax error and the
  tranche was declared `test_generation_blocked`, which reads like a model
  failure rather than a formatting one.

Details, measurements and remaining gaps:
[docs/contract_grounding.md](docs/contract_grounding.md).

## Limits and known issues

- Python target only. No PDF/DOCX/image ingestion.
- Small applications only; no demonstrated brownfield or long-horizon work.
- Desktop GUI interaction is untested; browser tests use Playwright.
- Generated tests are frequently wrong. Independent acceptance is the real gate.
- Some contract details still drift, e.g. exact HTTP status in one strict-API
  benchmark returns 200 instead of 201.
- **Applications that shell out to external tools are at the edge of what it can
  build.** Three builds of one such assignment (a CLI that drives ffmpeg and
  ComfyUI, with cross-command contracts) failed at different points: a per-pixel
  vs per-frame luma definition (authoring), a technical spec declaring named
  commands OPEN so `run` absorbed `assemble` and disagreed with its own tests
  (fixed by grounding), and a test generator emitting invalid syntax (fixed).
  Each failure was informative; none of the builds produced a passing app.
- Tranche count is unstable across spec edits: one rewrite collapsed a 7-tranche
  plan to 3, multiplying the blast radius of a single tranche failure.
- No durable job ledger, branch/merge integration, or concurrent change support.
- No live OpenRouter check is included in every benchmark; mocks are used for
  deterministic acceptance.
- Spend is checked from reported cumulative cost; one call may overshoot before
  the next is blocked.
- Generated code runs locally with normal user privileges. Path checks are not a
  sandbox.

## Owner workflow

One command is intended:

```text
specify intent -> authorize scope -> build/test/repair -> inspect report
```

No Git check-ins, pull requests, branches or routine approvals are required.
Git may be used internally for checkpoints; this repository does not require a
remote.

## Troubleshooting

- `No module named code_factory`: run from the repository root, or add it to
  `PYTHONPATH`.
- `OPENROUTER_API_KEY is not set`: set the environment variable in the same
  shell; restart the terminal after a persistent `setx`.
- `finish_reason: length`: lower scope or raise `--max-output-tokens`; the
  default model has reasoning disabled.
- Generated tests fail but the app behaves correctly: inspect
  `08_report.md`; run independent acceptance before changing the app.
