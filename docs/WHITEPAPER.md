# The code factory — a technical white paper

**Version 0.9.0 · 2026-12-07 · James Lee Stakelum**

This paper describes what the released system does, why it is built that way, and
what has actually been measured. It is written for people who will evaluate,
extend or criticise it — not for people who want a quick start, which the README
covers.

Where a claim here is empirical, the number comes from a preserved run. Where it
is a design decision, it says so. Where the system cannot do something, it is
listed rather than omitted.

---

## 1. The problem

An LLM can write a program when someone hands it a task. It is much less reliable
at delivering a *system* from the kind of input a person actually has: a folder of
notes, essays, transcripts, an old prototype, and a paragraph of intent. Between
that input and working software sit several transformations, and each of them can
silently lose something:

- requirements are summarised, and the summary drops an exit code or a filename;
- an architecture is invented, and the next stage quietly reinterprets it;
- code is generated against a half-remembered design, and the part that was
  forgotten is the part nobody tests;
- tests are generated from the same understanding that produced the code, so they
  agree with it and miss the same defect;
- a repair loop edits working code to satisfy a wrong test, and a correct artifact
  gets worse.

The factory's job is to make those transformations **explicit, checkable and
recoverable**, and to refuse to claim more than it can show. It is not trying to be
a better code generator. It is trying to be a reliable *process* around one.

## 2. Design stance

Five principles, each of which was adopted after a measured failure rather than
because it sounded right.

**1. Separate what you know from what you claim.** A run that verified its own
tests has established something much weaker than "the software is correct". The
system therefore reports four independent outcomes, and never infers acceptance
from its own verification (section 4).

**2. Never let a verifier acquire authority it has not earned.** Generated tests
and generated reviewers were repeatedly wrong in both directions — passing broken
code, failing correct code. They may produce evidence; they may not define
requirements, invent symbols, or trigger repairs without a cited obligation.

**3. Preserve evidence before anything else.** Three runs in development ended
without usable evidence: two crashed leaving nothing, one produced a perfect
artifact and reported `error`. A crash now writes what is known before it escapes.

**4. Prefer the smallest mechanism that addresses an observed defect.** Six
proposed mechanisms were built, measured and retired rather than kept for
completeness. Their numbers stay in the record so they are not rebuilt from hope.

**5. Structure is not free.** Every stage added to the pipeline is a chance to lose
information. Additions were tested against the same frozen specifications that the
simpler path already handled; most of them lost.

## 3. Architecture

### 3.1 Stages and artifacts

The pipeline is a sequence of transformations over one `--out` directory, each
writing a durable artifact before the next begins.

| Stage | Produces | Validates |
|---|---|---|
| inventory | `00_inventory.json`, `00_coverage.json` | corpus segments, claim extraction |
| functional | `01_functional_spec.md` | requirements carry source references |
| architecture | `02_nas.md`, `02_akm.json` | obligations `MUST/SHOULD/MAY`, components and interfaces |
| technical | `03_technical_spec.md` | exact identifiers from the source survive (contract literals) |
| verification | `04_verification_strategy.md` | every obligation has a check |
| planning | `05_plan.json`, `05_implementation_plan.md` | tranches ordered, first tranche implementation-ready |
| gap analysis | `05_gap_analysis_final.json` | contradictions reconciled or escalated |
| traceability | `06_traceability.json` | requirement → obligation → check |
| construction | `workspace/`, `tests/<T>/` | per tranche: tests, code, workflow, lint |
| evidence | `07_evidence.json`, `08_report.md` | outcomes, costs, hashes |

Two design choices are worth naming.

**The intent corpus is never rewritten.** Stages read from it and write new
artifacts. When a later stage needs the original wording — to recover an exit code
that a summary dropped — it can reach the source. This is why
`_contract_literals()` exists: synthesis stages summarise, and summarising is
lossy.

**Construction is cumulative.** Tranches build in one workspace, so tranche *n+1*
sees the code of tranche *n*. That is the mechanism by which accepted work can be
preserved — and the mechanism by which a bad repair can damage it, which is why
repairs are snapshot-guarded and why tests are regenerated before code is touched.

### 3.2 Guard rails, and what each one is for

| Guard | Prevents |
|---|---|
| contract literals | a specification silently dropping identifiers the source states |
| syntax check at generation time | a file with a syntax error reaching the test runner |
| stub rejection | `raise NotImplementedError` shipping as an implementation |
| structure guard (symbol drift) | a generated test declaring a public symbol the code must have |
| scoped test audit | generated tests exercising internals instead of the contract |
| cost ceiling | a runaway repair loop |
| iteration budgets | repairs that change nothing |

None of these is novel. What matters is that each one maps to an observed defect,
and that the system reports which ones fired.

## 4. The verification model

### 4.1 Four outcomes, not one

`07_evidence.json` carries:

```json
{"artifact_acceptance": "not_run",
 "workflow_health": "ok | failed | not_run",
 "verification_completeness": "complete | partial | blocked",
 "release_eligibility": "eligible_pending_independent | not_eligible"}
```

`artifact_acceptance` is always `not_run` from inside the factory. Only an
independent acceptance suite can set it, and the factory never sees that suite —
by design, because a verifier that can see the oracle will optimise for it. This
one field is what prevents a false success: earlier versions collapsed everything
into `status`, and a failing artifact could be reported as `complete`.

### 4.2 Terminal statuses

`complete`, `unverified_test_conflict`, `unverified_tranches`, `failed`,
`failed_contract`, `blocked_scope`, `blocked_capability`,
`blocked_by_gap_analysis`, `test_generation_blocked`, `code_generation_blocked`,
`contract_repair_ineffective`, the `stopped_after_*` family, and `error`.

Each maps to a definite completeness and eligibility value; the mapping is covered
by a test so a new status cannot be added without deciding what it means. Two are
deliberately unusual: `unverified_test_conflict` means the artifact runs and
compiles but the factory's own tests disagree — the honest report is "I cannot
verify this", not "this failed". `unverified_tranches` means a tranche could not be
generated while the rest of the artifact stands.

### 4.3 Durable evidence

`run()` wraps the pipeline: any exception writes `07_evidence.json` with the
exception, traceback tail, stage status and surviving files, then re-raises. The
caller's behaviour is unchanged; the directory is no longer ambiguous afterwards.

## 5. Evidence

### 5.1 The release gate

Published against a gate written before the measurement:

| Gate | Required | Measured |
|---|---|---|
| Verdict agreement with an independent judge | ≥ 9/10 over two campaigns | **11/12** |
| False successes | 0 | **0** |
| Completion without uncontrolled crashes | ≥ 90% | **12/12** |

Twelve builds across six benchmark cases (hello-world up to a job processor with
durable state), rebuilt from frozen intent and judged by each case's protected
acceptance suite.

### 5.2 Specification convergence

The factory exists to test whether a fixed 26-question specification template
supports independent construction of unrelated applications. Three classes reached
functional equivalence on the first build, with three independently authored
specifications each and two builders (a one-call builder and this factory), with no
question added to the template:

| Class | Acceptance tests | One-call builder | Factory |
|---|---|---|---|
| duplicate-file finder | 7 | 9/9 builds perfect | 3/3 perfect |
| colour-space converter | 19 | 19/19 ×3 authors | 19/19 ×3 authors |
| semantic-version resolver | 34 | 33, 34, 33 | 34/34 ×2 |

### 5.3 What the template's questions are worth

Removing one information category from the requirements, re-authoring with the
frozen template, and judging with the unchanged acceptance (colour-space
converter):

| Category removed | Score | Cost |
|---|---|---|
| command surface | 4/19 | −15 |
| exit-code table | 7–9/19 | −10 … −12 |
| output data shape | 13/19 | −6 |
| numeric precision rule | 17/19 | −2 |

The questions that pin *how a program is invoked and how it fails* carry an order
of magnitude more weight than the one that pins *how numbers print*.

### 5.4 Negative results

Each was implemented, measured against the same frozen acceptance, and retired:

| Mechanism | Result |
|---|---|
| "state each feature's exact emitted literal" | medians 13 vs 12 — worse |
| "state the arithmetic, not the operation's name" | 16/16/19 vs 19/19/19 |
| atomic engineering contracts as intent text | 13, 15, 15 vs 0, 12, 14 |
| feature-coverage gate | identical distributions over 3+3 builds |
| prose obligation reviewer | 5–12% false positives, missed a known defect |
| executable obligation probes | 0 detection on a known-defective artifact |
| round-trip test instruction in the prompt | never implemented by the generator |

The pattern: adding structure or verification instructions to an adequate
specification does not improve outcomes, and sometimes harms them. What did help
was **correcting a wrong normative rule** in the requirements, and fixing the
verdict layer.

## 6. Failure taxonomy

Every failure classified during the programme fell into one of these:

| Class | Example | What fixes it |
|---|---|---|
| Construction defect | a converter drops a table-cell delimiter | better implementation or a stronger oracle |
| Specification *defect* (not omission) | a rule that mandates a space which corrupts adjacent text | correct the rule at the source |
| Specification omission | adjustment formulas named but never given | state them; a question rarely helps |
| Oracle defect | a test asserting a shape the requirement does not imply | validate the suite against a reference |
| Verdict defect | a failing artifact reported as `complete` | separate outcomes; never let tests define contracts |
| Builder limitation | a 34-test class built at 33/34 because one rule was missed | acceptable; the miss is visible |

No failure in the programme was attributable to ambiguity in the *requirements*.
That is the strongest evidence for the template hypothesis, and the strongest
argument against adding more questions.

## 7. Limits and threats to validity

- **"complete" means the factory's tests passed.** For any claim about correctness,
  run an independent acceptance suite.
- **The verification layer is the weak one.** Seven mechanisms were tried; none
  reliably distinguishes a test that checks an obligation from a test that merely
  exists.
- **Small samples.** Three converged classes, three authors each, one or two builds
  per cell in most conditions. This is evidence of first-build correctness on those
  classes, not a rate estimate.
- **One model, one machine, one provider family.** No cross-platform run has been
  done; reasoning behaviour is resolved against the provider's advertised
  capabilities rather than assumed.
- **The author of the requirements wrote the acceptance suites.** Four oracle
  defects were caught only by validating each suite against a reference
  implementation first. A shared author is a shared blind spot.
- **One benchmark class remains unsolved** (docx→rtf: builders drop a table-cell
  delimiter although every specification states the rule). It is retained as a hard
  regression case, not hidden.
- **Variance is significant.** The same specification can differ by a few acceptance
  tests between runs. Single-build comparisons in this project are anecdotes, which
  is why the gate is measured over two campaigns.

## 8. Extending the factory

- **A new stage** is a method on `Factory` that reads prior artifacts and writes one
  of its own via `_save_text`/`_save_json`; add it to `ARTIFACTS` and to the stage
  list. Validate its output with a function that raises `FactoryError` — validators
  are the only place a stage can be caught being wrong.
- **A new terminal status** must be added to `_outcomes` and to the status-mapping
  test; the test exists to force that decision.
- **A new guard** should cite the defect it prevents in its docstring, and should
  fail closed: when in doubt, report `unverified`, never `complete`.
- **A new verification mechanism** must be qualified against a known-good and a
  known-defective artifact before it may influence a verdict. The semantic oracle
  in `code_factory/semantic_oracle.py` is the worked example.

## 9. Roadmap

The next question is not another template question. It is: **can the factory
demonstrate that its verification is meaningful?** The recorded experiment is
mutation-based qualification — inject a contract-relevant defect into a known-good
artifact and require the candidate suite to detect it. A suite that passes the
mutant provides no evidence about that obligation. That work is specified in
`RELEASE-STATUS.md` and `RESEARCH-QUESTIONS.md` and deliberately not started before
the template question was answered.

Beyond that: packaging as a build step rather than a library call, a cross-platform
run, and a second model to test whether any of the construction findings are
model-specific.

## 10. Reproducing the numbers

```cmd
py -3.12 -m pytest tests                 # 102 tests
py -3.12 benchmark/rebuild_regression.py --cases <case> ...
```

The benchmark harness rebuilds a case from its frozen intent and judges the result
with the case's protected acceptance suite, printing acceptance and verdict
agreement per case. Every table in section 5 was produced by that harness or by the
research harness it grew from.
