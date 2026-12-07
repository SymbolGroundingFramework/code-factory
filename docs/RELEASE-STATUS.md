# Release status — is this factory ready to be versioned?

**Answer: no v1.0. And a v0.9 tag would be an overclaim today.** The code is
0.1.0 and should stay in the 0.x line until the verdict layer passes a gate that is
written down here in advance.

## What is solid

| Property | Evidence |
|---|---|
| Unit/integration tests | **95 passing** (`pytest tests`) |
| Code size | 4,386 lines across 12 modules; 1,395 lines of tests |
| Classes converged under the declared protocol | **2** — dedupe (9/9 minimal, 3/3 factory) and colormath (3 authors × both builders) |
| Template | T1 frozen at 26 questions; two proposed additions (T2, T3) trialled and rejected on evidence |
| Ablation | four categories measured; command surface −15, exit codes −10…−12, output shape −6, precision −2 |
| Mechanisms qualified before use | semantic oracle (accepts 15/15, rejects 13/15); reasoning resolver (caps validated against the live catalogue) |
| Negative results recorded | coverage gate, prose review, executable probes, round-trip instruction — all measured nulls, none adopted |

## What is not solid (measured today)

Benchmark regression with the current code, six cases rebuilt from frozen intent:

| Case | Artifact | Factory verdict | Agreement |
|---|---|---|---|
| A1_hello | PASS 3/3 | `unverified_test_conflict` | **no** |
| A5_csv_clean | **FAIL 2/3** | **`complete`** | **no — false success** |
| C1_unit_conversion | PASS 4/4 | `complete` | yes |
| C2_json_validator | PASS 3/3 | `unverified_test_conflict` | **no** |
| B1_folder_inventory | PASS 2/2 | `complete` | yes |
| D8_job_processor | PASS 2/2 | `complete` | yes |

**5/6 acceptance, 3/6 verdict agreement.** One false success (a failing artifact
reported as complete) and two false negatives. Round 18 measured 6/6 and 6/6 on the
same set, so this is either a regression or variance — either way it disqualifies a
release claim.

### Re-run after the round-32 guard (stamp `r33`)

| Case | Artifact | Verdict | Agreement |
|---|---|---|---|
| A1_hello | PASS | complete | yes |
| A5_csv_clean | **PASS** (was the false success) | complete | yes |
| C1_unit_conversion | PASS | complete | yes |
| C2_json_validator | FAIL 1/3 | `test_generation_blocked` | yes — honest failure |
| B1_folder_inventory | PASS | complete | yes |
| D8_job_processor | PASS | `unverified_test_conflict` | no — false negative |

**5/6 acceptance, 5/6 agreement, zero false successes, zero crashes.** The
disqualifying false success is gone; the remaining disagreement is conservative
(a correct artifact called unverified). The gate is still not met — it asks for
≥ 9/10 agreement over two campaigns — but the direction is right and the failure
mode that blocked 0.9 is no longer present in this sample.

The false success is the disqualifying one. A factory that says "complete" about a
failing artifact cannot be run unattended, and that is the only property a version
number would promise.

## Gate for 0.9

All four must hold, measured on two consecutive campaigns:

1. **Verdict accuracy ≥ 9/10 with zero false successes.** False negatives that
   report `unverified` are tolerable; false successes are not.
2. **Completion ≥ 90% of attempts with no crash**, over ≥ 10 builds.
3. **A5 diagnosed**: the mechanism that let a failing artifact be called complete is
   identified and fixed.
4. **Installable deliverable for every passing build**, with a smoke test run from
   the installed location (three such apps exist; automation does not).

## Gate for 1.0

0.9 plus:

5. Three consecutive new application classes reaching the convergence criterion
   with both builders, no template change.
6. A CHANGELOG, a version constant, and an upgrade note per release.
7. A documented support surface: which languages, platforms and provider models
   were tested, and which were not. Today: Windows only, one model, two providers
   observed (Sail Research and others), no cross-platform run.

## Ideas are not exhausted

Ranked by expected value per unit of work:

1. **Diagnose the A5 false success.** Highest value: it is the failure mode that
   blocks any release, and it is one case with a recorded artifact.
2. **Mutation qualification of generated tests** (Q1): inject a contract-relevant
   defect, require the suite to detect it. This is the only route found so far to
   "demonstrate the verification is meaningful" rather than assert it.
3. **Verification manifests** (Q2): make the test stage declare the oracle it
   claims and check that the oracle is actually invoked. Structural, cheap.
4. **Graceful degradation on provider timeout**: turn a dead build into an
   `unverified` artifact instead of an exception. Two crashes so far.
5. **Provider pinning + `require_parameters`** for reproducibility; reasoning
   efforts silently default otherwise.
6. **Atomic decomposition arm C**, if arm B shows a difference.
7. **More ablations** (other classes, other categories) to finish the template
   map.
8. **Packaging automation** so every passing build lands installable.

## Recommendation

Keep the version at 0.1.0. Do the A5 diagnosis next, then the verdict gate; tag
0.9 only when the gate is met twice in a row, and 1.0 only with three converged
classes and a support statement.
