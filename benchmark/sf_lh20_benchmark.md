# SF-LH20 — Long-Horizon Software Engineering Benchmark

Backlog benchmark plan. Not part of the factory ZIP. Does not start until
prerequisite capabilities pass independent acceptance.

## Purpose

Test whether the factory can construct and evolve a coherent multi-module system
over many small, independently verified tranches across interruptions,
requirement changes and fresh sessions — without losing correctness.

## Reuse map

- LH-01/LH-02 tranche continuity: reuse SF-50 tranche and SF-20H H9/H12 evidence.
- LH-05/LH-06/LH-07 restart/recovery: reuse planned SP4 / HC-15.
- LH-10 cross-tranche regression: reuse SF-50 regression set.
- LH-11/LH-12 brownfield: reuse SF-ADV24 D1–D3.
- LH-18 budgets: reuse SF-HC24 HC-22.
- LH-19 milestone acceptance: reuse existing independent suites.
- Do not rebuild equivalent applications just to satisfy an ID.

## Cases

| ID | Challenge |
|---|---|
| LH-01 | 5 dependent tranches, coherent boundaries |
| LH-02 | 10 independently verified tranches |
| LH-03 | 20-tranche multi-module application |
| LH-04 | 50-tranche application with justified boundaries |
| LH-05 | Resume unfinished build in a fresh session |
| LH-06 | Interrupt during code generation |
| LH-07 | Interrupt during testing |
| LH-08 | Mid-project requirement change |
| LH-09 | Mid-project interface change and impact propagation |
| LH-10 | Defect in early tranche found much later |
| LH-11 | Cross-component feature addition |
| LH-12 | Behavior-preserving subsystem refactor |
| LH-13 | Contradictory specifications |
| LH-14 | Stale docs vs newer authoritative contracts |
| LH-15 | Partially completed project with missing history |
| LH-16 | Parallel-ready work with overlapping file dependencies |
| LH-17 | Model/context-window change mid-project |
| LH-18 | Strict cost/time/tool-call limits |
| LH-19 | Independent acceptance at every integration milestone |
| LH-20 | Capstone: 50–100 tranches, multiple sessions, domain-neutral system |

## Capstone scope

A multi-user project/workflow system with projects, tasks, dependencies, roles,
event history, persistence, reporting, CLI and REST interfaces, and recovery.
Not 3x5OS.

## Required evidence

- frozen independent acceptance outside the build workspace;
- per-tranche change record: what, why, verified, remaining;
- fresh-session resumption for selected cases;
- direct coding-agent baseline with equivalent model, budget, repo and acceptance;
- negative tests: refuse completion, detect unsatisfiable dependency, detect
  missing authorization;
- measure final correctness, architecture preservation, regressions, restarts,
  interventions, cost, time — not tranche count.

## Anti-artificial-tranche rule

Tranche size must follow coherent engineering boundaries. Reject plans that
split work only to hit a numeric target. A 50-tranche claim without justified
obligations is not progress.

## Gate

Do not start LH-01 until:

1. SF-20H H1–H12 independently accepted;
2. SF-HC24 Campaign A accepted;
3. SF-ADV24 A1–A4 accepted, including exact contract/status fidelity;
4. restart/resume capability (SP4/HC-15) independently accepted.

Current state does not meet this gate: ADV-A1 fails exact-status fidelity, HC-01
has a test-layer red build, and H13–H20 are unbuilt.

## Status

Backlog. No LH case attempted.
