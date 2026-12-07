# Complex-System Readiness — Gap Analysis

Bounded analysis against current source, tests, contracts and benchmark evidence.
No new architectural obligations are ratified here.

## 1. Coverage matrix

Status: **implemented** (mechanism exists and is exercised), **partial**,
**validated** (independent acceptance evidence), **unproven**, **missing**.

| Foundation | Obligation / failure prevented | Existing mechanism | Status | Smallest missing contract | Falsifiable experiment |
|---|---|---|---|---|---|
| A. Engineering hierarchy | System→subsystem→component→work package; interface ownership; acceptance aggregation | Flat tranches, `depends_on`, readiness, traceability, SP1/SP5b | **Partial** | Parent/child IDs, component ownership, acceptance roll-up | 4–6 component app with explicit interfaces and cumulative acceptance |
| B. Contract/evidence integrity | Exact requirements survive; protected acceptance authoritative; evidence fresh; owner authorization | Active context, owner decisions, acceptance policy, evidence state, MQ-04 | **Partial; observed failures** | Deterministic contract probes; coverage gate; scope approval | SP5/ADV-A1 requalification; stale-evidence revision test |
| C. Architecture-aware evolution | Understand existing code, reuse mechanisms, bounded change, preserve behavior | Code evidence ingestion, AKM, gap analysis | **Unproven/missing operationally** | Change-impact contract; baseline/regression harness | Three-release brownfield enhancement on unfamiliar app |
| D. Capability acquisition | Compilers, emulators, browsers, GUI, profilers declared and validated | Python, pytest, Playwright/Chrome, Tk manual | **Partial** | Capability contract: provider, preconditions, outputs, verification, limitations | Small C build+run under declared compiler; unavailable-capability block |
| E. Construction integration | Isolated changes, conflict detection, deterministic merge, safe parallel work | Separate `out/` workspaces; SP5b sequential tranches | **Partial** | Overlap/conflict check; two-change integration contract | Two patches touching one file; preserve both, regression pass |
| F. Long-horizon continuity | Durable state, operation identity, interruption recovery, effect reconciliation | SP4 state/resume; cached design artifacts | **Partial** | Durable per-tranche ledger; crash-after-effect probe | Interrupt after write, before completion; reconcile on restart |
| G. Verification breadth | Property, differential, integration, visual, performance, failure injection | pytest, Playwright, workflow, lint | **Partial** | Common result schema; method selection per obligation | Formula engine vs reference; property/differential tests |
| H. Research and reuse | Bounded reconnaissance before build-vs-reuse decisions | None systematic | **Missing** | Reconnaissance record with sources, options, stopping rule | CUDA/HIP-style slice: decide reuse vs build with provenance |

## 2. Gap register

### Observed defects (reproducible)

1. **SP5 failure JSON.** Regression path exits nonzero and preserves earlier tranches but omits required `{"status":"failed",...}`; protected acceptance 2/3.
2. **ADV-A1 exact status.** Creation returns 200 instead of 201; acceptance 1/2.
3. **Generated-test unreliability.** SP1, SP2, H12, HC-01 pass acceptance with red generated suites; collection, sorting, spy and assumption errors.
4. **No owner-authorization transition.** Intent folder bounds input, but model-synthesized plan scope executes without approval.
5. **No contract-coverage gate.** Traceability reports gaps; it does not block release.
6. **No durable job ledger or merge/conflict model.** SP4 resumes state, but crash-after-effect and concurrent changes are unproven.

### Hypothetical scaling risks (not yet observed)

- Flat planning fails at hundreds of components.
- Multi-language toolchain assumptions break.
- Performance/visual correctness cannot be judged by current tests.
- Parallel work creates silent integration loss.
- Research is skipped, causing needless rebuild of existing mechanisms.
- Long campaigns accumulate complexity faster than acceptance can detect.

## 3. Minimal readiness roadmap

**P0 — Acceptance and contract closure.** Close SP5/ADV-A1 with deterministic probes; enforce acceptance state, contract coverage and scope approval. Exit: no failed mandatory contract can be recorded as accepted.

**P1 — Hierarchical integration.** Add durable parent/child relationships and acceptance roll-up only after a 4–6 component experiment demonstrates the need. Reuse plan/NAS/AKM.

**P2 — Brownfield evolution.** Three sequential releases on an unfamiliar app with baseline regression, change-impact evidence and fresh-session resume.

**P3 — Toolchain capability contract.** One non-Python build/run; explicit unavailable-capability blocker.

**P4 — Controlled integration.** Two overlapping changes, conflict detection, both requirements preserved.

**P5 — Verification breadth.** Formula-engine slice with property/differential tests and a reference.

**P6 — Long-horizon continuity.** Interrupt/resume plus requirement change, no duplicate effects.

**P7 — Research/reuse.** Bounded reconnaissance record for one specialized domain.

## 4. Six bounded experiments (reuse existing infrastructure)

1. **Contract closure:** SP5 + ADV-A1 with deterministic output/status probes, one repair attempt each.
2. **Brownfield three-release:** small unfamiliar Python app; baseline, enhancement, change, regression, fresh session.
3. **Hierarchical integration:** 4–6 components with explicit interfaces and cumulative acceptance (ADV-B3 style).
4. **Toolchain portability:** compile/run a tiny C program via declared compiler; block if absent.
5. **Semantic verification:** headless formula engine with dependency recalculation, property/differential tests.
6. **Long-horizon continuity:** SP4-style restart plus mid-project requirement change and effect reconciliation.

## 5. Deferred

- Building any of the five giant applications.
- Specialized OS/GPU/spreadsheet/word-processor/AI-OS agents.
- Universal knowledge graph, skill marketplace, multi-agent parallel factory.
- New benchmark families or a benchmark platform.
- Premature hierarchy/merge frameworks before experiments demonstrate need.

## 6. Authorization

No new mandatory obligations are ratified. Experiments 1–6 require owner authorization per run; any consequential architecture change must return to the Chief Architect. The five example domains remain test cases, not factory assumptions.
