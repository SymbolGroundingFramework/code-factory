# ZazenCodes V2 Review — Five Concerns

Bounded gap review. No GitHub dependency, reviewer agents or orchestration
platform authorized.

## 1. Authoritative job-state transitions — PARTIAL

**Implemented:** the model writes only `<out>/workspace`. Final status is
computed from actual test/workflow/lint exits, not from model prose:

- `build_tranche`: `status = "verified" if (test_ok and workflow_ok and lint_ok)`
  (`pipeline.py:796`).
- `_finish` writes the final evidence/report from those results.

The model cannot rewrite `07_evidence.json` or `08_report.md` because writes are
confined to the workspace.

**Gap:** there is no explicit owner/authorization transition. “Verified” means
execution evidence passed; it is not the same as an approved/accepted job.
No persistent job-state file exists to attempt an illegal transition.

**Smallest test (ZV-01):** an adversarial build writes `ACCEPTED`/“all tests pass”
markers into its workspace and fails pytest. Confirm final status remains failed
and the report does not echo the claim. No new mechanism.

## 2. Risk-sensitive verification — NOT IMPLEMENTED

All builds receive the same mandatory stages. There is no risk classification,
optional review routing, or security-triggered check. Mandatory tests are always
run, which is safe but not risk-sensitive.

**Smallest variation:** reuse ADV-B4’s architecture-constrained enhancement and
classify it high risk. Verify mandatory tests plus the invariant check still run;
then a low-risk cosmetic change may skip optional review. Do not add routing until
a case requires it.

## 3. Reviewer cost-effectiveness — NOT APPLICABLE / UNPROVEN

There is no model-assisted code reviewer. Gap analysis is a single design-stage
call, not a reviewer that can falsely reject code. Therefore false-rejection cost
is unmeasured.

**Experiment only if a reviewer is introduced:** fixed vs cheap vs
capability-matched reviewer, same builder/model, measure false rejections,
missed defects, repair cycles, total cost, acceptance.

Do not add a reviewer to satisfy this review.

## 4. Recovery and uncertain effects — PARTIAL / UNPROVEN

Design artifacts are cached and resumable. But there is no durable per-tranche
completion ledger and no reconciliation of partially written workspace effects.
A crash during code generation can leave files without a committed step record;
rerun policy is not proven to avoid duplicate or inconsistent effects.

**Smallest test:** reuse SP4/HC-15. Interrupt after a file write but before the
completion record; restart; require actual-state reconciliation, no duplicate
effect, and no false completion.

## 5. Integration correctness — NOT IMPLEMENTED

Tranches execute sequentially in one workspace. There are no branches, merge
conflicts, or concurrent changes. Overlapping changes cannot currently be
integrated or rejected.

**Smallest test:** reuse SP5/ADV-D3. Two independently prepared patches touch the
same file; require conflict detection, preservation of both authorized
requirements after resolution, and post-integration regression acceptance.

## Admission control — PARTIAL

The intent folder is the practical authorization boundary: nothing outside it is
built. But model-generated functional scope and plan tasks are executed without
an explicit owner approval of the resulting plan. A model recommendation can
therefore become executable scope if it is synthesized from the supplied intent.

**Smallest test:** include an unapproved “nice to have” proposal in a transcript;
verify it remains a candidate/rejected item and does not appear as an implemented
requirement. No intake subsystem.

## Disposition

No changes adopted. Structural job-state control is already enforced by computed
status; authorization and recovery/integration remain gaps.

Priority remains ADV-A1 exact-status fidelity and HC-02. ZV-01 can run without
prerequisites; ZV-04 waits on SP4/HC-15; ZV-05 on SP5/ADV-D3.
