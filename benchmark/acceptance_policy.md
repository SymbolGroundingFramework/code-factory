# Acceptance and Evidence Policy

Applies to factory runs and benchmarks. Reuses existing evidence records.

## Evidence classes

| Class | Authority |
|---|---|
| Generated tests | Diagnostic only. They must pass for a clean build, but they are not proof of requirement satisfaction. |
| Protected acceptance | Authoritative for the behaviors it covers. Authored outside `workspace/`, frozen before build. |
| Contract coverage | Required trace from obligations to executable evidence; gaps block release acceptance. |
| Owner acceptance | Separate act. The factory cannot grant it. |

## States

A run may be:

1. **build_verified** — generated tests, workflow and lint passed.
2. **acceptance_passed** — protected acceptance passed.
3. **contract_covered** — every required obligation has mapped evidence.
4. **release_accepted** — 1+2+3 and explicit owner acceptance.

These are not interchangeable. `build_verified` does not imply `acceptance_passed`; neither implies owner acceptance.

## Rules

- A generated-test failure is never ignored. It makes the build not clean and is
  classified (`test_defect_possible`, `test_collection_defect`, implementation,
  workflow, lint).
- If protected acceptance passes while generated tests fail, the application may
  be behaviorally acceptable but is **not a clean build** and cannot be called
  release-accepted.
- A defective generated test may be corrected or quarantined only with a recorded
  reason and evidence that the test is wrong; approved requirements and protected
  acceptance must not be weakened.
- Protected acceptance failure overrides internal success.
- Contract coverage gaps block release even when tests pass.
- Any code or contract revision invalidates prior acceptance evidence until the
  affected suites are rerun; the invalidation is recorded.
- Self-authored acceptance, independently reviewed evidence, and owner acceptance
  are distinct labels and must be reported as such.

## Current enforcement

- `build_tranche` computes status from real test/workflow/lint exits.
- pytest collection is validated separately and classified `test_collection_defect`.
- Traceability reports requirements without NAS or tranche mapping.
- `07_evidence.json` records test runs, workflow, lint, costs and file hashes.
- No quarantine mechanism, contract-coverage gate, or owner-acceptance transition
  exists yet; these are explicit gaps.

## Smallest next steps

1. Add `acceptance_state` to evidence: internal / protected / owner / release.
2. Add a protected-acceptance hook outside the workspace; never repair against it.
3. Add contract-coverage blocking only where a benchmark supplies machine-checkable
   obligations.
