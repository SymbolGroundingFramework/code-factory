# The code factory — a technical white paper

**Version 0.9.0 · revision 2 · 2026-12-07 · James Lee Stakelum**

This paper describes what the released system does, why it is built that way, and
what has actually been measured. It is written for people who will evaluate,
extend or criticise it — not for people who want a quick start, which the README
covers.

Every numerical claim below was checked against the current source or a preserved
artifact while preparing this revision. Where a claim is a design decision, it says
so. Where the system cannot do something, it is listed rather than omitted.

---

## 1. The problem

An LLM can write a program when someone hands it a task. It is much less reliable
at delivering a *system* from the kind of input a person actually has: a folder of
notes, essays, transcripts, an old prototype, and a paragraph of intent. Between
that input and working software sit several transformations, and each can silently
lose something:

- requirements are summarised, and the summary drops an exit code or a filename;
- an architecture is invented, and the next stage quietly reinterprets it;
- code is generated against a half-remembered design, and the forgotten part is
  the part nobody tests;
- tests are generated from the same understanding that produced the code, so they
  agree with it and miss the same defect;
- a repair loop edits working code to satisfy a wrong test, and a correct artifact
  gets worse.

The factory's job is to make those transformations **explicit, checkable and
recoverable**, and to refuse to claim more than it can show. It is not trying to be
a better code generator. It is trying to be a reliable *process* around one.

## 2. Design stance

Five principles, each adopted after a measured failure rather than because it
sounded right.

**1. Separate what you know from what you claim.** A run that verified its own
tests has established something much weaker than "the software is correct". The
system reports four independent outcomes and never infers acceptance from its own
verification (§4.1).

**2. Never let a verifier acquire authority it has not earned.** Generated tests and
generated reviewers were wrong in both directions — passing broken code, failing
correct code. They may produce evidence; they may not define requirements, invent
symbols, or trigger repairs without a cited obligation (§3.2).

**3. Preserve evidence before anything else.** Three runs ended without usable
evidence: two crashed leaving nothing, one produced a perfect artifact and reported
`error`. A crash now writes what is known before it escapes (§4.3).

**4. Prefer the smallest mechanism that addresses an observed defect.** Seven
proposed mechanisms were built, measured and retired rather than kept for
completeness (§5.4).

**5. Structure is not free.** Every stage added is a chance to lose information.
Additions were tested against the same frozen specifications the simpler path
already handled; most of them lost.

## 3. Architecture

### 3.1 Stages and artifacts

The pipeline is a sequence of transformations over one `--out` directory; each
writes a durable artifact before the next begins.

| Stage | Produces | Validates |
|---|---|---|
| inventory | `00_inventory.json`, `00_coverage.json` | corpus segments, claim extraction |
| functional | `01_functional_spec.md` | requirements carry source references |
| architecture | `02_nas.md`, `02_akm.json` | obligations `MUST/SHOULD/MAY`, components, interfaces |
| technical | `03_technical_spec.md` | exact identifiers from the source survive |
| verification | `04_verification_strategy.md` | every obligation has a check |
| planning | `05_plan.json`, `05_implementation_plan.md` | tranches ordered; first tranche implementation-ready |
| gap analysis | `05_gap_analysis_final.json` | contradictions reconciled or escalated |
| traceability | `06_traceability.json` | requirement → obligation → check |
| construction | `workspace/`, `tests/<T>/` | per tranche: tests, code, workflow, lint |
| evidence | `07_evidence.json`, `08_report.md` | outcomes, costs, hashes |

Two choices are worth naming.

**The intent corpus is never rewritten.** Stages read from it and write new
artifacts. When a later stage needs the original wording — to recover an exit code
a summary dropped — it can reach the source. `_contract_literals()` exists because
synthesis stages summarise, and summarising is lossy.

**Construction is cumulative.** Tranches build in one workspace, so tranche *n+1*
sees the code of tranche *n*. That is how accepted work can be preserved — and how
a bad repair can damage it, which is why repairs are snapshot-guarded and tests are
regenerated before code is touched.

### 3.2 Guard rails, and what each is for

| Guard | Prevents |
|---|---|
| contract literals | a specification silently dropping identifiers the source states |
| syntax check at generation time | a file with a syntax error reaching the test runner |
| stub rejection | `raise NotImplementedError` or `# TODO` shipping as an implementation |
| product-symbol check | product code referencing a symbol its own modules do not define |
| scoped test audit | generated tests exercising internals instead of the contract |
| cost ceiling and iteration budgets | runaway repair loops |

One guard needs a note because its scope changed. The symbol check originally
applied to every `.py` file a stage returned, including generated tests. In round
18 that was found to be wrong: a generated test referencing `lab_to_lch` caused the
validator to reject **correct product code** and dead-end a build. The guard now
skips any path classified by `is_test_path()`, and the code stage ignores test
files returned in a code response (logging the count) because tests are authored by
the test stage. Generated tests are candidate verification; they do not define
product contracts.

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
independent acceptance suite can set it, and the factory never sees that suite — a
verifier that can see the oracle will optimise for it. This field is what prevents
a false success: earlier versions collapsed everything into one `status`, and a
failing artifact could be reported as `complete`.

### 4.2 Terminal statuses

`_finish()` emits: `failed`, `failed_contract`, `blocked_scope`,
`blocked_capability`, `blocked_by_gap_analysis`, `test_generation_blocked`,
`contract_repair_ineffective`, and the `stopped_after_{functional,nas,technical,
verification,plan}` family. `run_status()` derives `complete`,
`unverified_test_conflict` or `unverified_tranches` from the tranche outcomes, and
a crash writes `error`. A test asserts that every status maps to a definite
completeness and eligibility value, so a new status cannot be added without
deciding what it means.

Two statuses are deliberately unusual. `unverified_test_conflict` means the
artifact runs and compiles but the factory's own tests disagree — the honest report
is "I cannot verify this", not "this failed". `unverified_tranches` means a tranche
could not be generated while the rest of the artifact stands.

### 4.3 Durable evidence

`run()` wraps the pipeline: any exception writes `07_evidence.json` with the
exception, traceback tail, stage status and surviving files, then re-raises. Caller
behaviour is unchanged; the output directory is no longer ambiguous afterwards.

## 5. Evidence

### 5.1 The release gate

Published against a gate written before the measurement:

| Gate | Required | Measured |
|---|---|---|
| Verdict agreement with an independent judge | ≥ 9/10 over two campaigns | **11/12** |
| False successes | 0 | **0** |
| Completion without uncontrolled crashes | ≥ 90% | **12/12** |

Twelve builds across six benchmark cases, rebuilt from frozen intent and judged by
each case's protected acceptance. Campaign `r33` scored 5/6 acceptance and 5/6
agreement; campaign `r34` scored 6/6 and 6/6.

On how verdicts are counted: a run is scored **agreeing** when its status and the
independent judge point the same way. Conservative reports — a correct artifact
labelled `unverified_test_conflict`, or a build honestly blocked with no artifact —
count as disagreement when the artifact was in fact correct. That is the safe
direction; the gate's hard requirement is the other direction: **zero false
successes**, meaning a failing artifact labelled `complete`, across both campaigns.

This gate is evidence about six small benchmark applications on one machine with one
model. It does not establish universal release readiness, and the paper does not
claim that.

### 5.2 Specification convergence

The declared criterion: a class is **converged** when a first build passes its
protected acceptance with independent authors and **both builders**, and no
question was added to the template.

| Class | Acceptance tests | One-call builder | Factory |
|---|---|---|---|
| duplicate-file finder | 7 | 9/9 builds perfect (3 specs × 3) | 3/3 perfect (three specs) |
| colour-space converter | 19 | 19/19 on all three authors | 19/19 on all three authors |
| semantic-version resolver | 34 | A1 33, A2 **34**, A3 33 | A1 **34**, A2 **34**; A3 not built |

The criterion is met for each class, but the table must be read at the level of
*author/specification combinations*, not as repeated-attempt reliability:

- SemVer's minimal builder was perfect on one of three specifications, not all
  three; the factory was not asked to build the third author's specification.
- The factory's SemVer A2 run reported `error` while its artifact passed 34/34 — a
  regeneration path raised after the code was written. That path was guarded
  afterwards; the artifact was never in doubt, but the verdict was.
- Colour-space converged for the factory only after two attempts that produced no
  usable artifact (`error`, then `failed`); the successful builds came after
  contract-authority and code-retry corrections. One determinism campaign on that
  class recorded six builds scoring 19, 19, 19, 19, 16, 19 — one imperfect attempt
  out of six.

So convergence is demonstrated at the specification level on three classes. It is
not a claim that any given build will succeed.

### 5.3 What the requirement information is worth

This is a **requirement-information ablation**, not a template-question ablation.
Removing a category of information from the requirements, re-authoring with the
unchanged template and judging with the unchanged acceptance measures the value of
*that information*. It does not isolate the causal contribution of any single T1
question, and no experiment here does that. (Colour-space converter, 19 tests,
control 19/19 on three authors.)

| Information removed | Score | Cost |
|---|---|---|
| command surface | 4/19 | −15 |
| exit-code table | 7–9/19 | −10 … −12 |
| output data shape | 13/19 | −6 |
| numeric precision rule | 17/19 | −2 |

The information that determines *how a program is invoked and how it fails* is
worth an order of magnitude more than the information that determines *how numbers
print*.

### 5.4 Negative results

Each was implemented, measured against frozen acceptance, and retired:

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
specification did not improve outcomes, and sometimes harmed them. What did help
was **correcting a wrong normative rule** in the requirements, and fixing the
verdict layer.

## 6. Failure taxonomy

Observed failures classified during the programme, with what fixed them:

| Class | Example | What fixes it |
|---|---|---|
| Construction defect | a converter drops a table-cell delimiter | better implementation, or a stronger oracle |
| Specification *defect* (not omission) | a rule mandating a space that corrupts adjacent text | correct the rule at the source |
| Specification omission | adjustment formulas named but never given | state them; a question rarely helps |
| Oracle defect | a test asserting a shape the requirement does not imply | validate the suite against a reference |
| Verdict defect | a failing artifact reported as `complete` | separate outcomes; keep tests out of contracts |
| Builder limitation | a 34-test class built at 33/34 because one rule was missed | acceptable; the miss is visible |

In this sample no failure was **classified** as requirement ambiguity. That is a
statement about the classifications made, not proof that the requirements were
unambiguous: the classifier was the same person who wrote the requirements, the
classes are small, and a requirement genuinely ambiguous in a way the author
resolved silently would not appear in this table at all.

## 7. Toward complex systems — implemented versus proposed

Everything above concerns applications small enough to build in one or a few
tranches. The longer-term objective is larger systems, and the mechanisms for that
are at different levels of maturity. Separating them is the point of this section.

**Implemented and measured.** Cumulative construction (one workspace, tranches in
order); a normative architecture artifact (`02_nas.md`) with component and interface
modelling (`02_akm.json`); traceability from requirement to check
(`06_traceability.json`); per-tranche verification with a preserved suite per
tranche. Preservation-by-rerun of earlier tranche suites is **not** implemented.

**Designed, not implemented.** `docs/ATOMIC_DECOMPOSITION.md` proposes atomic
engineering responsibilities — schema, an AU-01…AU-09 decomposition for a document
converter, a dependency model, and a tranche plan that permits foundation tranches
before any usable milestone. `docs/TRANCHE_PLANNING.md` proposes the tranche record
with types (foundation / capability / extension), preservation obligations and
separate milestone acceptance. The only part of either that exists in code is
`--plan-file`, which lets an operator supply a validated plan instead of letting
the model invent one.

**Tested and rejected.** Delivering atomic contracts as extra intent text made
results worse (median 12 vs 15 on the same class). That is a result about one
delivery of the idea, not about the idea; a constructor that consumed contracts as
structured input rather than prose was not built.

**Unqualified proposals.** Foundation-tranche acceptance without an integration
check, automatic replanning when a tranche discovers a missing prerequisite, and
per-task reasoning effort are all unqualified. Each is recorded with the experiment
that would settle it, and none is enabled by default.

## 8. Delivery and installation

Packaging is a library call (`code_factory/delivery.py`), not yet a step of
`build`. It copies a package out of a workspace, writes `pyproject.toml` and
`README.md`, then runs the packaged interface **from the packaged directory** and
records the result. That distinction matters: "constructed successfully" and
"installs and answers its interface" are different claims.

| Application | Packaged location | Install smoke | Acceptance against the installed copy |
|---|---|---|---|
| docx→rtf converter | `C:\apps\docx2rtf` | `--version` ok | **15/15** |
| image compositor | `C:\apps\imgcomp` | `--version` ok | **20/20** |
| colour-space converter | `C:\apps\colormath` | `--version` ok | **19/19** |
| semantic-version resolver | `C:\apps\semver` | `semver 1.0.0` | **34/34** |

Those four are packaged and verified. Every other application built during the
programme — including the six benchmark cases and the duplicate-file finder — exists
as a verified workspace in its experiment directory and is **not** packaged. The
`C:\apps` paths are outside this repository; the packaging code is inside it.

## 9. Limits and threats to validity

- **"complete" means the factory's tests passed.** For any claim about correctness,
  run an independent acceptance suite.
- **The verification layer is the weak one.** Seven mechanisms were tried; none
  reliably distinguishes a test that checks an obligation from a test that merely
  exists.
- **Small samples.** Three converged classes, three authors each, one or two builds
  per cell in most conditions. This is evidence of first-build correctness on those
  classes, not a rate estimate.
- **One model, one machine, one provider family.** No cross-platform run. Reasoning
  behaviour is resolved against the provider's advertised capabilities rather than
  assumed, and is disabled by default.
- **Shared authorship.** The requirements and the acceptance suites were written by
  the same person. Four oracle defects were caught only by validating each suite
  against a reference implementation first; a shared author is a shared blind spot.
- **One benchmark class remains unsolved** (docx→rtf: builders drop a table-cell
  delimiter although every specification states the rule). Retained as a hard
  regression case, not hidden.
- **Variance is significant.** The same specification can differ by a few acceptance
  tests between runs, which is why the gate is measured over two campaigns.

## 10. Extending the factory

- **A new stage** is a method on `Factory` that reads prior artifacts and writes one
  via `_save_text`/`_save_json`; add it to `ARTIFACTS`. Validate its output with a
  function that raises `FactoryError` — validators are the only place a stage can be
  caught being wrong.
- **A new terminal status** must be added to `_outcomes` and to the status-mapping
  test; the test exists to force that decision.
- **A new guard** should cite the defect it prevents in its docstring and fail
  closed: when in doubt, report `unverified`, never `complete`.
- **A new verification mechanism** must be qualified against a known-good and a
  known-defective artifact before it may influence a verdict. The semantic oracle in
  `code_factory/semantic_oracle.py` is the worked example.

## 11. Roadmap

The next question is not another template question: **can the factory demonstrate
that its verification is meaningful?** The recorded experiment is mutation-based
qualification — inject a contract-relevant defect into a known-good artifact and
require the candidate suite to detect it. A suite that passes the mutant provides no
evidence about that obligation. It is specified in `RELEASE-STATUS.md` and
`RESEARCH-QUESTIONS.md`, and was deliberately not started before the template
question was answered.

Beyond that: packaging as a build step, a cross-platform run, and a second model to
test whether the construction findings are model-specific.

## 12. Reproducing the numbers

Code revision for every number in §5.1: tag **v0.9.0** (`ee25683`). This document is
revision 2, at repository HEAD. Prerequisites: Python 3.12, `pytest`, and an
`OPENROUTER_API_KEY` in the environment for any build (no other runtime
dependencies).

```cmd
py -3.12 -m pytest tests                       # 102 tests

py -3.12 benchmark/rebuild_regression.py ^
    --cases A1_hello A5_csv_clean C1_unit_conversion ^
            C2_json_validator B1_folder_inventory D8_job_processor ^
    --stamp <label>
```

That harness rebuilds each case from `benchmark/sf20/cases/<case>/intent`, runs the
factory, then judges the result with `benchmark/sf20/cases/<case>/acceptance`. It
writes `benchmark/rebuild_<label>.csv` with per-case acceptance and verdict
agreement, which is the source of §5.1.

Experiment manifests: each case directory contains its frozen intent and protected
acceptance; each run's `07_evidence.json` records outcomes, tranche results, costs
and workspace hashes. The research harness that produced §5.2–5.4 (specification
authorship, builders, ablation variants) lives outside this repository and is not
reproducible from it alone; its outputs are summarised in
`docs/RESEARCH-SUMMARY.md`, and no identifier in this paper refers to a run that
does not exist.

---

## Revision note (revision 2, after review)

Changes made in response to the Architect/PM review, without altering the paper's
structure or the factory:

1. Convergence table now states per-specification results and the gaps: SemVer A1
   and A3 at 33/34 for the minimal builder, A3 not built by the factory, A2's
   `error` status on a perfect artifact, and colour-space's two failed factory
   attempts before success.
2. The ablation section is relabelled as requirement-information ablation and
   explicitly disclaims causal attribution to individual T1 questions.
3. §5.1 now defines how verdicts are scored, notes that conservative unverified
   reports count as disagreement, states the false-success requirement explicitly,
   and disclaims universal release readiness.
4. §3.2 reconciles the product-symbol guard with the round-18 contract-authority
   correction (test paths excluded; the code stage ignores returned test files).
5. §6 softens the requirements-ambiguity claim to a statement about classifications
   made, with the shared-author limitation named.
6. New §7 separates implemented, designed-but-not-implemented, tested-and-rejected,
   and unqualified mechanisms for complex-system construction.
7. New §8 records delivery and installation status, distinguishing four packaged and
   install-verified applications from everything merely constructed.
8. §12 gives exact commands, the frozen tag, prerequisites, and states plainly that
   the research harness is external to the repository.
9. Every number was re-checked against the current source and preserved run
   artifacts while preparing this revision; the previous version's claims were
   manuscript-based only.
