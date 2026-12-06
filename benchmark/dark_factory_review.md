# Dark Factory Review — Targeted Lessons

Bounded review, no factory redesign. Source, tests and records inspected.

## 1. Behavioral specification quality

**Implemented today:** natural-language functional requirements, source refs,
authority labels, acceptance strings, independent tests.

**Not implemented:** concrete Given/When/Then scenarios in the functional
specification. No Cucumber.

**Evidence:** `prompts.functional_from_claims` asks for requirements and
acceptance, not scenarios; no GWT structure in `01_functional.json`.

**Gap:** scenario-level behavior (ordering, budget, nulls, failure paths) is left
to generated tests and independent acceptance instead of being frozen in intent.

**Smallest experiment:** take H4 (context window). Add three plain
Given/When/Then scenarios to a copy of its intent; keep the same independent
acceptance. Compare contract discrepancies, repairs, cost and acceptance.
No parser or new document type.

## 2. Architecture coherence during construction

**Implemented:** NAS/AKM generation, traceability, one gap-analysis pass before
construction, and bounded plan revision.

**Not implemented:** a post-code or per-integration check that the implementation
still honors NAS/AKM invariants. `build_tranche` runs tests, workflow and lint;
it does not re-read NAS obligations against the delivered code.

**Evidence:** `stage_gap_analysis` runs before build; `build_tranche` has no
architecture-conformance step. Existing tests cover behavior, not invariants.

**Gap:** a functionally correct shortcut can violate a boundary and still pass
unit, workflow and lint checks.

**Smallest experiment:** ADV-B4. Supply one authoritative invariant and a feature
whose easiest implementation breaks it. Independent acceptance checks both
feature and invariant. Observe whether the factory violates or flags it before
adding any new check.

## 3. Factory improvement vs application repair

**Implemented:** benchmark result records classify failures; commit messages
usually separate benchmark cases from factory changes; regression is required.

**Not consistently implemented:** a machine-readable label on every commit or
result row distinguishing application repair from factory change. Current
messages mix case results and factory fixes.

**Evidence:** recent commits include both `SF-20H: H6 ...` and
`fixtures: ...`; `results.csv` has classification but no commit-level link.

**Gap:** review of whether a change was generalizable relies on reading messages.

**Smallest experiment:** for the next five changes add one trailer:
`Factory-Change:` or `App-Repair:`, plus the regression case used. No new
management system.

## 4. Task-appropriate engineering depth

**Implemented:** plan prompt prefers a single tranche for small single-process
CLIs; later tranches may be outlines; execution can stop early.

**Not measured:** the fixed pipeline still runs functional, NAS/AKM, technical,
verification, gap analysis and planning for every app, including Hello World.
There is no lightweight comparison.

**Evidence:** A1 Hello used 12 calls / $0.0157; H1 used 11 calls / $0.0180, with
the same stage count. No measured baseline against a reduced process.

**Gap:** overhead on trivial work is unquantified; we cannot claim adaptive depth.

**Smallest experiment:** run three tiny cases with the current pipeline, and
compare against a one-call direct-code baseline under the same acceptance and
model. Measure calls, cost, time, acceptance and stage overhead. No factory mode
until the data justifies one.

## Disposition

No changes adopted. Experiments are queued behind current priorities:
ADV-A1 exact-status fidelity and HC-02 tool-result reasoning.
