# Tranche planning — architectural assessment and first experiment

Status: **design only.** No planner code has been written. This document is the
deliverable the review asked for: what exists, what is missing, the proposed
model, the first experiment, and its minimal implementation.

---

## 1. Read-only assessment of the current factory

### What already exists

| Mechanism | Where | State |
|---|---|---|
| Feature extraction | `stage_inventory`, `stage_functional` | Working: claims → `REQ-*` |
| Normative spec + architecture model | `stage_nas` → `NAS-*`, `AKM-CMP/IF/DEC/RISK` | Working |
| Technical design + planned files | `stage_technical` → `files[]` with responsibilities | Working |
| Verification strategy | `stage_verification` (before planning) | Working |
| Plan generation | `prompts.plan` → `tranches[]` | Working, but see below |
| Plan validation | `_plan_valid`, `_tranche_ready` | Partial: ordering and readiness only |
| Execution | `build_tranche` loop over `plan["tranches"]` | **Already cumulative** — one workspace, later tranches see earlier code |
| Per-tranche verification | generated pytest suite in `tests/<TID>/` + workflow + lint | Working, with the round-17 ordering fix |
| Independent acceptance | protected suite, outside the assignment | Working, never given to the builder |

### The decisive finding about the plan stage

The plan prompt does not merely allow dependency-aware decomposition — it
**mandates the opposite of the model the review proposes**:

> "The FIRST tranche MUST be a runnable end-to-end walking skeleton of the primary
> workflow… Do not make the first tranche internal-only scaffolding (exception
> hierarchies, package skeletons, placeholder modules)."

That instruction is the reason a coding harness or a scheduler cannot be planned
correctly today: the factory is forbidden from producing foundation tranches, so
for genuinely complex systems it must invent an end-to-end slice that does not
exist yet, or compress everything into one tranche and hope.

### What is missing

1. **Tranche types.** No foundation / capability / extension distinction.
2. **Milestones.** `plan["tranches"]` is a flat list; the first operational MVP is
   not a modelled event, and `_plan_valid` cannot express "the first two tranches
   are foundations and the MVP is T3".
3. **Preservation obligations.** Nothing records *what must keep working*. The
   evidence that earlier tranches still work would be their own suites, which are
   retained on disk (`tests/<TID>/`) but never re-run.
4. **Dependency model.** `depends_on` records tranche order only. There is no
   distinction between feature dependencies and engineering prerequisites, and no
   record of what must be *designed* early versus *implemented* early.
5. **Temporary substitutes.** `docs/` and the acceptance ladder have no notion of
   a stub with a replacement obligation. This is exactly how EXP-09's `lorafit`
   passed 9/9 while its trainer was stubbed (recorded in round 13 of the research
   log) — the suite never claimed otherwise, but the artefact was described as a
   working app.
6. **Replanning trigger.** A tranche that discovers a missing dependency has no
   defined action. Today it either burns repairs or fails.

### Measured behaviour of current plans

From the recorded colormath and docx2rtf runs: 1–3 tranches for 15–19 obligations;
every construction failure in rounds 16–18 occurred **inside** a tranche's
code/test reconciliation, not at a tranche boundary. So plan granularity, on
those classes, was not the limiting factor — but no class tested so far has
needed more than 3 tranches, and no class has required a foundation tranche.
That is a sampling gap, not evidence that planning does not matter.

---

## 2. Proposed tranche model

A tranche is a **dependency-coherent, independently verifiable increment**. It
need not deliver user-facing functionality.

| Type | Purpose | Acceptance |
|---|---|---|
| Foundation | primitives, interfaces, infrastructure, reusable mechanisms | contracts and technical behaviour verified in isolation |
| Capability | an integrated, observable capability | end-to-end behaviour verified for that capability |
| Extension | more or better behaviour on accepted capabilities | new obligations met **and** prior accepted obligations preserved |

A **milestone** is a separate record. MVP is the milestone at which the
application is first useful end-to-end; it may follow several foundation
tranches. Milestones and tranches have a many-to-many relationship.

### Record schema (proposed)

```json
{
  "id": "T3",
  "type": "foundation | capability | extension",
  "objective": "one sentence, engineering outcome",
  "tranche_acceptance": ["independently verifiable conditions for THIS tranche"],
  "requirement_refs": ["REQ-004", "NAS-011"],
  "akm_refs": ["AKM-CMP-002", "AKM-IF-003"],
  "prerequisites": {"tranches": ["T1", "T2"], "design_decisions": ["DEC-004"]},
  "deliverables": {"files": ["pkg/registry.py"], "schemas": [], "config": []},
  "atomic_contracts": [
    {"id": "C-01", "statement": "register(name, fn) rejects duplicates with "
     "ValueError", "verify": "unit test C-01"}
  ],
  "integration": {"status": "isolated | integrated | end_to_end",
                  "check": "python -m harness --self-test"},
  "temporary_substitutes": [
    {"artifact": "model adapter", "substitute": "deterministic fake",
     "replacement_obligation": "T5 must exercise the real HTTP client",
     "evidence_limit": "does not establish real model integration"}
  ],
  "preservation": {
    "obligations": ["all REQ-001..REQ-003 behaviour accepted in T1/T2"],
    "evidence": ["tests/T1", "tests/T2"]
  },
  "milestone_contribution": ["MVP"],
  "risks": ["claiming concurrency without transactional claim semantics"],
  "state": "planned | constructed | verified | accepted"
}
```

Milestone record: `{"id": "MVP", "definition": "...", "requires_tranches": ["T1"...], "acceptance": [...]}`.

### Acceptance ladder (distinct states, never inferred from one another)

1. **constructed** — files exist and compile.
2. **verified** — the tranche's own suite passes.
3. **integrated** — declared integration check passes in the cumulative workspace.
4. **accepted** — verified ∧ integrated ∧ preservation obligations pass.
5. **milestone achieved** — every tranche the milestone requires is accepted and
   the milestone's own end-to-end check passes.
6. **release accepted** — deployment/operational criteria (out of scope here).

A foundation tranche may reach (4) while the application is not operational. That
is the correction the review asked for, and it must be visible in the report:
`accepted (foundation)` is not `working application`.

---

## 3. Dependency and milestone model

Two graphs, deliberately separate:

- **Feature graph** — which user-visible capabilities require which others
  (derived from NAS `requirement_refs` and the functional workflows).
- **Engineering graph** — which components, interfaces, state invariants and
  mechanisms must exist before a capability can be implemented (derived from AKM
  `components`, `interfaces`, `edges`).

Overlap is partial by design: transactional job claiming is invisible to the user
but is an engineering prerequisite of concurrency.

Each node carries two flags the current schema cannot express:

- `design_early` — the interface/decision must exist before the MVP even if the
  implementation is deferred.
- `implement_early` — the implementation itself must precede the MVP.

Stub rule: a substitute is legal only with an explicit
`replacement_obligation`, and evidence produced against a substitute may not be
counted toward acceptance of the real integration. This is the rule the LoRA app
needed and did not have.

---

## 4. Example plans

### 4.1 Simple utility — colormath (one tranche)

```json
{"tranches": [{"id": "T1", "type": "capability",
  "objective": "sRGB/CIELAB/CIELCh conversion and hex I/O over the full CLI",
  "acceptance": ["19 protected tests"], "milestone_contribution": ["MVP"],
  "preservation": {"obligations": []}}],
 "milestones": [{"id": "MVP", "requires_tranches": ["T1"]}]}
```

One tranche is correct here; the evidence (three authors, 19/19) shows no benefit
from splitting. The planner must be allowed to say "one tranche".

### 4.2 Complex system — bounded coding harness (foundation tranches before MVP)

| ID | Type | Objective | Acceptance | Milestone |
|---|---|---|---|---|
| T1 | foundation | model adapter, config, structured records, error model | adapter contract tests against a deterministic fake | — |
| T2 | foundation | tool registry, file and process tools, permission boundary | tool contracts; unauthorised effects rejected | — |
| T3 | foundation | agent loop: dispatch, observation, bounded continuation | scripted multi-step task completes under the fake adapter | — |
| T4 | capability | durable sessions, checkpoints, replay, interruption recovery | interrupted run resumes from recorded state | — |
| T5 | capability | first autonomous coding task against the **real** adapter | independent evaluation of a bounded assignment | **MVP** |
| T6 | extension | requirements, architecture, planning, preservation, repair | builds and extends a multi-component app without losing accepted behaviour | — |

T4 additionally carries `temporary_substitutes: []` — its recovery evidence is
real filesystem state, not a fake — while T1–T3 carry the fake-adapter
substitution with a replacement obligation at T5. Early integration is attempted
after T2 (adapter output parsed by the tool dispatcher) without claiming an MVP.

---

## 5. Experimental protocol

Three classes, held constant across arms:

| Class | App | Why |
|---|---|---|
| simple | colormath | known one-pass success; tests whether tranching adds pure cost |
| medium | docx2rtf or ledger | several dependent components, 2–3 natural increments |
| complex | bounded coding harness | requires foundation tranches before an MVP |

Arms (same requirements, same protected acceptance, same model):

- **A — direct**: current factory, plan prompt unchanged (walking skeleton first,
  single tranche allowed).
- **B — tranche plan**: plan includes types, prerequisites (design vs implement),
  tranche acceptances; execution unchanged.
- **C — tranche plan + preservation**: B plus, on every tranche, re-run all
  previously accepted suites (`tests/T1..Tn-1`) and refuse acceptance on a
  regression.

Measurements, reported for **every attempt**: final protected acceptance;
tranches accepted vs planned; regressions caught; repairs and regenerations;
cost; wall time; human interventions. n ≥ 3 builds per arm per class, medians
with spread. Prediction to falsify: **C > B > A on the complex class, A ≥ C on
the simple class** (orchestration overhead must show as cost, not as a win).

Hard rules: acceptance never weakened; no application-specific planning rules; a
regression in a previously accepted tranche blocks acceptance of the new one.

---

## 6. Minimum implementation for the first experiment

No new subsystem. Five changes inside existing code:

1. **Schema** — extend the plan JSON with `type`, `prerequisites`,
   `temporary_substitutes`, `preservation`, `milestones`; extend `_plan_valid` to
   check them and to allow the first tranche to be a foundation.
2. **Prompt** — replace "first tranche MUST be a walking skeleton" with "the first
   tranche is the smallest coherent increment; if the system needs foundations
   before an observable capability, say so and mark the MVP milestone".
3. **Preservation run** — in `build_tranche`, after the tranche's own suite
   passes, re-run `tests/T1..Tn-1`; any failure blocks acceptance with
   `classification: regression_in_prior_tranche`.
4. **Status vocabulary** — evidence reports `accepted (foundation | capability |
   extension)` and whether the MVP milestone was reached; `unverified_tranches`
   already covers partial completion.
5. **Report** — tranche table with type, acceptance state, preservation result.

Estimated size: one prompt revision, ~120 lines of pipeline, one new report
section. Everything else (cumulative workspace, per-tranche test dirs, protected
acceptance) already exists.

---

## 7. Risks, unresolved decisions, evidence required

| Risk | Why it matters | Mitigation |
|---|---|---|
| Foundation tranches produce no observable behaviour | the factory's whole verification story is behavioural | tranche acceptance must be contract-level and independent; MVP milestone reports separately |
| Preservation checks are expensive | re-running all prior suites per tranche grows quadratically | start with re-running previous *tranche* suites only, measure cost on the complex class |
| The planner invents requirements | the factory has a scope checker for code, not for plans | plan requirements must cite `REQ-`/`NAS-` ids; reject uncited obligations |
| Tranche boundaries become sizing exercises | equal-sized tasks are not coherent increments | schema requires dependency refs, not effort estimates |
| Better plans mask a broken construction loop | rounds 16–18 show the loop is where failures live | arm A stays in every experiment; the colormath benchmark stays active |
| Internal tests judged preservation | they are the least reliable component (5 recorded false verdicts) | preservation evidence must be the *tranche suites*, and a regression verdict must show the failure text; protected acceptance remains authoritative |

Unresolved decisions for the review:

1. May a foundation tranche be **accepted** while no integration check exists yet,
   or must `integration.status: isolated` cap it at verified?
2. When a tranche discovers a missing prerequisite, does the run replan (costly,
   auditable) or fail the tranche (cheap, loses work)?
3. Does the MVP milestone require the *real* integrations with substitutions
   discharged, or may it be declared with substitutes in place (the LoRA case)?

Evidence needed before broader adoption: the A/B/C experiment above on all three
classes, plus at least one class where a foundation tranche is genuinely
unavoidable. Until then tranche planning remains a design, not a capability.

---

## 8. Explicit non-goals for this round

- No planner implementation, no prompt change, no schema change yet.
- The construction-reliability benchmark (EXP-13 A1, six builds) stays the active
  diagnostic; its 6/6 completion and 5/6 fully-passing result is the baseline any
  tranche work must beat or match at no higher cost.
