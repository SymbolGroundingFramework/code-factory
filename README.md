# Code Factory

A local, specification-driven software factory: an engineering system that turns
project ideas, research material and existing code into complete, independently
verified applications.

It reads a folder of INTENT documents, reconstructs requirements, produces NAS/AKM
and a technical design, plans dependency-ordered tranches, generates tests and
code, runs real tests and a workflow, repairs failures within bounds, and reports
what was actually verified.

This repository is the factory itself, not a generated application.

## Why this exists

A coding harness can complete individual programming tasks and still fail to deliver a system. Requirements get forgotten or reinterpreted, architectural decisions have to be explained again, investigations drift from their objective, and tests pass without establishing that the intended software was built. The operator ends up supplying the architectural memory, the requirements tracking, the coordination and the quality control.

The factory takes responsibility for that larger part of the engineering process. Its central idea is **continuity across the lifecycle**: explicit, maintained relationships between the original intent, the approved requirements, the architecture, the implementation and the verification evidence — so that when something changes or fails, the system can determine which work is affected.

None of the individual techniques is new. Requirements management, architecture modelling, incremental construction, traceability and independent testing are decades old. What is being attempted is a practical way to make them work together inside an LLM-driven process, without a human continually restoring context, enforcing decisions, or noticing that the project has drifted.

## How it works

| Stage | What it establishes |
|---|---|
| **Intent corpus** | It begins before a specification exists: a folder of transcripts, essays, papers, diagrams, existing code and failed attempts. Inventoried with provenance, candidate requirements extracted, contradictions surfaced — and a distinction preserved between historical proposals, current requirements and adopted decisions. |
| **NAS** | The *Normative Architecture Specification*: the obligations the software must satisfy — requirements, interfaces, data contracts, invariants, security boundaries, permitted effects, failure and recovery behaviour, acceptance conditions. Contracts carry three separate states: **specified**, **ratified**, **verified**. |
| **AKM** | The *Architecture Knowledge Model*: how requirements relate to capabilities, mechanisms, components, interfaces, code, tests and evidence — many-to-many, with the decisions, assumptions, alternatives and provenance behind them. It preserves uncertainty: an inferred relationship is not a verified one. |
| **Tranches** | Bounded increments with explicit dependencies, scope and acceptance conditions, beginning with a **walking skeleton**. Each must extend the accumulated application rather than merely pass locally. |
| **Independent acceptance** | The gate is an acceptance suite authored outside the workspace, so a build cannot make a failure disappear by weakening the requirement or editing the test. |

Two constraints make that possible: deterministic mechanisms and durable state — workspace authorisation, command limits, model budgets, recorded decisions — rather than depending on the model to remember an instruction from earlier in the conversation.

## How it will be judged

By complete, unfamiliar applications with independently defined requirements and protected acceptance conditions — including ambiguous source material, changing requirements, interrupted execution and integration failures — compared against capable coding-agent workflows.

The measure that matters most is **how much human supervision is still required**. If the operator still has to restore context, repeat decisions, repair plans and catch unproductive investigations, the problem has not been solved.

The construction strategy is `DSH → software factory → 3x5OS`: the factory is being built with a coding harness, and once it can construct substantial applications reliably it will be used to resume building the AI operating system it was motivated by.

## Status — 0.9.0 (2026-12-07)

Working for small and medium Python applications under independent acceptance,
and now published against a written release gate rather than a judgement call.

| Release gate | Requirement | Measured |
|---|---|---|
| Verdict agreement with an independent judge | ≥ 9/10 over two campaigns | **11/12** |
| False successes | 0 | **0** |
| Completion without uncontrolled crashes | ≥ 90% | **12/12** |

Those numbers come from rebuilding six benchmark cases from frozen intent and
judging each with its protected acceptance suite: one campaign at 5/6 agreement,
the next at 6/6. The failures that were blocking a version were all reporting
defects — a false success, two crashes with no evidence, and statuses that
collapsed four different outcomes into one field — and they are fixed rather than
documented as caveats.

Not yet a general-purpose factory for complex, brownfield or long-horizon
systems. See [Limits and known issues](#limits-and-known-issues).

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

## What a run costs

The committed `benchmark/sf20/results.csv` covers eight of the twenty-four `sf20` cases: **97 model calls, $0.14 in total, $0.017 per case** at the default model. Six of the eight builds completed; seven of the eight passed their independent acceptance suite. Cost is the provider's reported cumulative spend, which `--max-cost-usd` gates between calls — a single call can overshoot before the next is blocked.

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

Expected: 102 passing.

## Repository layout

```text
code_factory/     factory source
tests/            factory tests
docs/             frozen specification, philosophy, NAS/AKM templates
benchmark/        benchmark definitions, specs and independent acceptance
demo/intent/      small example intent corpus
```

Per-case outputs (`out*/`) are disposable and are not committed. The aggregate
results — `benchmark/*.csv`, `benchmark/mq04_results.md` and each suite's
`results.md` — are committed, because they are the evidence.

## Benchmarks

- `benchmark/sf50_benchmark.md` — broad application curriculum
- `benchmark/sf20h_benchmark.md` — LLM/coding-harness applications
- `benchmark/sf_hc24_benchmark.md` — coding-harness mechanisms
- `benchmark/sf_adv24_benchmark.md` — exact contracts, architecture, recovery
- `benchmark/sequence_planning_benchmark.md` — branching, revision, resume
- `benchmark/sf_lh20_benchmark.md` — gated long-horizon backlog
- `benchmark/brownfield/` — three-release experiment on an existing application
- `benchmark/hierarchy/` — four-component integration experiment
- `benchmark/acceptance_policy.md` — how acceptance is authored and protected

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

### Added for 0.9.0

- **Four separate outcomes.** Evidence no longer carries one success field. A run
  reports `artifact_acceptance` (always `not_run` inside the factory — only your
  acceptance suite can set it), `workflow_health`, `verification_completeness` and
  `release_eligibility`. Collapsing them was how a false success happened.
- **Durable evidence on failure.** A run that raises writes an `error` record —
  exception, traceback tail, stage status, surviving files — before re-raising.
  Three earlier runs left either no evidence or a misleading one.
- **Delivery.** `code_factory/delivery.py` packages an accepted workspace
  (`pyproject.toml`, `README.md`) and runs the packaged interface from the
  installed location, recording the smoke result.
- **Reasoning-effort resolver.** `code_factory/reasoning.py` reads the provider's
  advertised reasoning capabilities and refuses an unsupported effort instead of
  letting it silently default to the expensive end. Measured on two tasks,
  reasoning did not improve results and at `high` it consumed the output budget.
- **Recorded nulls.** Four verification mechanisms were built, measured and *not*
  adopted: a feature-coverage gate, a prose obligation reviewer, executable
  probes, and a round-trip test instruction. They are in the repository and in the
  record as negative results, because deleting them would let the next person
  rebuild them.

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

## License

MIT — see [LICENSE](LICENSE).

The generated applications belong to whoever asked for them. This repository is
the factory, not a generated application, and nothing it produces carries this
licence by accident.

## The research behind it

See docs/RESEARCH-SUMMARY.md.

For depth, see [docs/WHITEPAPER.md](docs/WHITEPAPER.md).
