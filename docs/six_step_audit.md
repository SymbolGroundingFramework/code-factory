# Six-Step Method Audit

Narrow audit of the factory against the engineering method. No new framework is
proposed; only existing mechanisms and missing handoffs.

## 1. Decompose

**Mechanism:** Stage 0 claims → functional spec → NAS/AKM → technical design →
verification strategy → tranche plan → traceability/gap analysis → optional plan
revision.

**Evidence:** `01_functional_spec.md`, `02_nas.*`, `02_akm.json`,
`03_technical_spec.md`, `04_verification_strategy.md`, `05_plan.json`,
`05_gap_analysis.json`, `06_traceability.json`.

**Trigger:** every build; plan revision when material/blocking gaps exist.

**Completion condition:** plan passes `_plan_valid`; no unresolved blocking gap.

**Known failure paths:** flat decomposition; over-specification; gap analysis can
block on ambiguity that is really an owner decision; later tranches may be
outlines until dispatch.

**Handoff:** plan + technical design reach construction. Adequate, but there is no
durable hierarchy/acceptance roll-up.

## 2. Construct

**Mechanism:** `build_tranche`: generated tests (or command method), code
generation, write files, run pytest/command, workflow, lint.

**Evidence:** `workspace/`, `tests/<tranche>/`, `test_runs`, file hashes.

**Trigger:** plan ready and dependencies built.

**Completion condition:** tranche status `verified` (tests/workflow/lint).

**Known failure paths:** invalid generated tests; fake fixtures diverging from app
validation; command tranches lacking behavior checks.

**Handoff:** code + test results reach evaluation. Adequate.

## 3. Evaluate

**Mechanism:** generated pytest, workflow, lint, contract probes (CLI/HTTP/
file-content/JSON/file-size), external protected acceptance, real-Blender
acceptance.

**Evidence:** `07_evidence.json`, contract results, attempt records, acceptance
logs.

**Trigger:** after code; contracts at tranche or end; external acceptance after
build.

**Completion condition:** currently `verified` is internal only; protected
acceptance is external and not attached to factory state.

**Known failure paths:** tests wrong; contracts late; valid artifact with
unusable content (gray MP4); generated tests red while protected acceptance
passes; visual quality not covered.

**Handoff:** only unclassified pass/fail plus stdout/stderr reaches diagnosis.
**Missing connection:** protected-acceptance result is not a first-class factory
input.

## 4. Diagnose

**Mechanism:** classifications (`test_defect_possible`, `test_collection_defect`,
`contract_defect`, `implementation_or_design_defect`, `blocked_scope`, etc.),
tracebacks in stdout/stderr, evidence.

**Evidence:** `06_lessons.jsonl`, test runs, gap analysis, attempt assessments.

**Trigger:** nonzero tests/workflow/lint/contract or blocked gate.

**Completion condition:** a classification is recorded.

**Known failure paths:** runtime traceback may not reach repair because tests do
not execute the failing path; classification is not passed structurally to
repair; contract repair may be ineffective.

**Handoff:** repair gets raw failure text, not the classification/root cause.
**Missing connection:** no structured failure record with stage, cause, evidence,
and recommended correction class.

## 5. Improve

**Mechanism:** code repair prompt, test regeneration on collection failure,
contract repair retries, plan revision, stagnation detection,
`contract_repair_ineffective`.

**Evidence:** repairs count, changed workspace hashes, reevaluation results.

**Trigger:** failed evaluation.

**Completion condition:** reevaluation passes or bounded attempts exhausted.

**Known failure paths:** same faulty pattern regenerated; repair changes nothing;
no strategy switch to knowledge/capability acquisition or re-decomposition.

**Handoff:** new code goes back to evaluation. **Missing connection:** no
selection among repair / regenerate / re-decompose / acquire knowledge.

## 6. Preserve

**Mechanism:** evidence files, attempt directories, Git commits, knowledge/skills
folders, owner decisions, acceptance revisions.

**Evidence:** immutable `attempts/`, `results.md`, Git history, `CAPABILITY` and
knowledge records.

**Trigger:** each run; manual attempt capture.

**Completion condition:** evidence exists; no enforced "accepted baseline"
promotion.

**Known failure paths:** previous code must be manually copied to seed a new run;
acceptance evidence is not revision-bound; superseded attempts remain but are not
automatically reused or invalidated.

**Handoff:** next build does not automatically consume accepted work.
**Missing connection:** no accepted-baseline manifest or automatic baseline
seeding.

## Missing connections that materially matter

1. **Evaluation → Diagnosis:** protected acceptance and runtime tracebacks must
   become structured failure records, not free text.
2. **Diagnosis → Improvement:** repair must receive the failure class and choose a
   strategy (code repair, test regeneration, re-decomposition, knowledge
   acquisition).
3. **Improvement → Evaluation:** accepted work must be reevaluated against the
   same revision, with evidence freshness.
4. **Preserve → Construct:** an accepted baseline must be selectable as the next
   starting workspace without manual copying.
5. **Evaluation → Decompose:** repeated failure of the same class should trigger
   re-decomposition or capability acquisition, not another identical repair.

## Recommended smallest corrections

1. A structured `failure_record` written per failed evaluation:
   stage, classification, evidence paths, artifact hashes, recommended action.
2. Attach `acceptance_revision` and source/contract hashes to evidence; invalidate
   when they change.
3. A `baseline.json` selecting an accepted attempt; factory seeds workspace from
   it when requested.
4. One strategy switch: after `contract_repair_ineffective` or stagnated repair,
   choose re-decomposition or knowledge acquisition instead of another repair.

## Not recommended

- a six-module state machine;
- a new orchestration layer;
- automatic acceptance promotion;
- replacing existing evidence/attempt records.
