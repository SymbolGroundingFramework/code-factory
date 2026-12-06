# Maintainability and Program-Design Review

Bounded review. No new stage, reviewer, or owner Git workflow.

## 1. Detailed program design — PARTIAL

**Implemented:** technical design includes component responsibilities, public
symbols per file, interface contracts (`inputs -> outputs, errors`), data/error
sections, workflow and test strategy. Plan readiness adds inputs, outputs,
interfaces, dependencies, verification and integration.

**Gap:** no explicit type definitions, function signatures, state ownership,
call relationships, or per-tranche low-level design artifact. `build_tranche`
goes from tests directly to code/repair; there is no design step at SF-07.

**Smallest evaluation:** MQ-02 on one non-trivial case: baseline technical
design vs. an enriched copy adding signatures/state ownership/call paths.
Compare independent acceptance, files changed, repairs and cost. Do not add a
mandatory stage.

## 2. Evolutionary maintainability — UNTESTED

**Implemented:** tranche plans, regression suite, architecture gap analysis.
**Not implemented:** repeated follow-up enhancements to the same application.
SF-LH20 is gated and unstarted.

**Smallest evaluation (MQ-01):** after LH gate, take one accepted 3–5 module app
and apply 10 related changes. Measure files touched per change, duplication,
cross-module edits, regressions and repair cost. No artificial tranches.

## 3. Architecture vs program-design conformance — PARTIAL

**Implemented:** NAS/AKM, pre-build gap analysis, traceability.
**Gap:** no post-code check that implementation matches program-design contracts
(signatures, state ownership, call direction). Lint/tests do not verify design.

**Smallest evaluation:** MQ-05 style: two correct implementations, one with
explicit contracts honored, one with duplicated logic; issue an unfamiliar
enhancement. Measure localization and regressions. No LLM style score.

## 4. Independent test sensitivity — PARTIAL, with direct evidence

Independent acceptance is outside the build and has caught real defects. Example:
ADV-A1 acceptance requires `201` for creation; the app returns `200`, and the
suite fails. That demonstrates the test detects this defect against the live
baseline, not only after repair.

**Gap:** no systematic mutation check that every protected suite fails on the
known-defective baseline before repair.

**Smallest evaluation (MQ-04):** for the next repair case, run frozen acceptance
against the defective baseline, record failure; apply repair; require original
failure gone and prior tests unchanged. One case, no new infrastructure.

## 5. Maintainability evidence — UNTESTED

No follow-up engineering assignment has been used to measure maintainability.
Static metrics or reviewer opinion are not accepted as evidence.

**Smallest evaluation:** MQ-03 with an established business rule change; count
unnecessary cross-module edits and duplicate logic. This is a subset of MQ-01
and can reuse an accepted app.

## MQ mapping

| Case | Maps to | Status |
|---|---|---|
| MQ-01 evolutionary maintainability | SF-LH20 / ADV-F3 | gated, not started |
| MQ-02 program-design effectiveness | new A/B on one case | unstarted |
| MQ-03 shotgun-surgery resistance | ADV-D3 / MQ-01 | unstarted |
| MQ-04 test sensitivity | ADV-E3 / ADV-A1 baseline | runnable now |
| MQ-05 design-debt challenge | SF-ADV24 D-series | unstarted |

## Disposition

No changes adopted. Owner Git/PR workflow remains unnecessary; internal Git is
optional. Current priorities remain ADV-A1 exact-status fidelity and HC-02.

MQ-04 is the cheapest next evaluation and can use the existing ADV-A1 failure as
its defective baseline.
