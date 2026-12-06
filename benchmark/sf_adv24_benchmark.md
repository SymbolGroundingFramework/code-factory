# SF-ADV24 — Advanced Capability Benchmark

Separate from the factory specification and other benchmarks. Tests difficult
construction with exact contracts, architecture, recovery and existing code.

## Overlap consolidation

Do not rebuild equivalent cases:

- ADV-B1 dependency planner → extend/reuse SF-20H H10.
- ADV-B2 recursive decomposer → reuse SF-20H H12.
- ADV-C2 crash recovery → planned SP4 / HC-15.
- ADV-D1/D2/D3 existing-code work → new; no existing equivalent.
- ADV-E3 failure-driven repair → new app; factory repair loop is not the same test.
- ADV-F1 persistent planner → planned SP4.
- ADV-F2/F3/F4 long-horizon → new.
- ADV-A1/A2/A3/A4, B3/B4, C1/C3/C4, D4, E1/E2/E4 new.

## Collection

A: A1 strict JSON API; A2 rules engine; A3 multi-format converter; A4 financial CLI.
B: B1 build planner (reuse H10); B2 recursive decomposer (reuse H12); B3 strict multi-module; B4 architecture-constrained enhancement.
C: C1 transactional queue; C2 crash-recoverable batch; C3 concurrent reservations; C4 idempotent consumer.
D: D1 legacy bug repair; D2 refactor; D3 cross-module feature; D4 dependency upgrade.
E: E1 coverage auditor; E2 root-cause assistant; E3 repair workflow; E4 multi-level regression.
F: F1 persistent planner (reuse SP4); F2 multi-session assistant; F3 multi-tranche builder; F4 evolution simulator.

## Rules

Independent acceptance before build; actual execution; no weakened tests; no
new architecture; workspace safety; mock LLM unless live integration is the
subject; classify failures by layer; preserve regressions.

## Status

ADV-A1 strict JSON API: **FAIL independent acceptance 1/2**. `POST /orders`
returns HTTP 200 instead of the required 201; request/response shape and error
paths pass. Build is clean. Cause: implementation ignores exact success status
despite the contract. HTTP-route extraction was added to Stage 0, and
non-terminating workflows no longer fail builds, but the status defect persists.

All other cases not started.
