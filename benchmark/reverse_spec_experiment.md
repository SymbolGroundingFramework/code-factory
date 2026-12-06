# Reverse-Engineered Specification Reference Experiment

Bounded experiment. Not a new documentation framework. Does not modify the
factory until buildability and generalization are demonstrated.

## Gate

Start after the current benchmark checkpoint:

- ADV-A1/A4 independent acceptance, including exact HTTP status and contract fidelity;
- SF-HC24 Campaign A accepted;
- SF-20H H13–H16 accepted;
- restart/resume evidence from SP4/HC-15.

Until then this remains a plan. Current priority stays ADV-A1/HC-02.

## Bounded pilot subsystem

`code_factory/inventory.py` plus its tests and the inventory-related acceptance
path. Small enough to reconstruct completely, large enough to expose missing
contracts (supported extensions, hashing, coverage, omitted bytes, error
handling).

## Reconstruction artifacts

Produce only artifacts the factory already uses:

1. Functional specification.
2. NAS and AKM.
3. Technical design.
4. Verification specification.
5. Dependency-aware implementation plan.

Each statement is labeled:

- **AUTHORITATIVE** — approved requirements/decisions.
- **OBSERVED** — demonstrated by current code/tests/runtime.
- **INFERRED** — plausible design intent, not authority.
- **UNRESOLVED** — ambiguous or contradictory.

Observed behavior is never promoted to normative authority merely because it
exists. Any behavior that looks like a defect is recorded as observed/unresolved,
not as a requirement.

## Buildability test

1. Freeze independent acceptance for the subsystem (interfaces, supported
   extensions, hashing, coverage, error behavior, integration boundary).
2. Give a separate construction attempt only the reconstructed specifications,
   not the original implementation.
3. Require a runnable implementation.
4. Run frozen acceptance.
5. Record omissions, ambiguities, wrong inferences, and failures.
6. Revise templates, not the acceptance, and repeat once.

## Template extraction

Three assets, not one:

- **Document structure templates**: minimum actionable fields per artifact.
- **One completed worked example**: the reconstructed factory subsystem.
- **Transformation contracts**: what must be preserved at each handoff:
  functional → NAS/AKM (obligations, interfaces, errors);
  NAS/AKM → technical (invariants, responsibilities, dependencies);
  technical → plan (dependency order, integration, verification);
  plan → implementation (contracts and outputs);
  implementation → verification (evidence per obligation).

The completed software factory documents remain a reference example, not a
universal architecture. Templates must be domain-neutral.

## Generalization

Repeat the buildability test on one unrelated application. If the templates only
describe the factory well but fail elsewhere, they are not adopted.

## Adoption map (only if evidence supports it)

| Existing stage | Artifact used | Loading rule |
|---|---|---|
| Functional spec | structure template + one example | only for comparable intent shape |
| NAS/AKM | structure template + transformation contract | always for contractual obligations |
| Technical design | completed example + structure template | only when architecture is comparable |
| Verification | transformation contract | always |
| Plan (SF-06) | decomposition example | only for comparable size/dependency shape |
| Execution (SF-07) | reload contracts for current tranche | always |
| Feedback (SF-08) | classify missing/incorrect spec vs code | always |

Selection is stage-specific; never inject all references into every prompt.
Mandatory rules are separate from illustrative examples.

## Deterministic vs model checks

Deterministic where possible: required headings/fields present; IDs traceable;
NAS obligations mapped to requirements; plan dependencies acyclic; acceptance
commands exist. Model-assisted judgment only for semantic sufficiency and
ambiguity classification.

## Integration and measurement

Smallest reversible change: a stage-specific reference block assembled from
existing context mechanisms, behind a flag. No retrieval platform, no new agent.

Compare baseline vs integrated on unseen applications with the same model,
budget and acceptance:

- independent acceptance;
- requirement omissions;
- architectural violations;
- repair cycles;
- cost;
- elapsed time.

Adopt only on generalizable improvement. Otherwise keep the material as
experimental reference knowledge. Record where used, evidence, and retirement
conditions.
