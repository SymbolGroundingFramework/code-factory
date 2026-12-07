# Attempt Records

Immutable snapshots and assessments for the house-tour benchmark.

## Two-axis scoring

**Application quality:** functional acceptance, correctness, usability, visual
fidelity, maintainability.

**Factory performance:** construction success, reuse, diagnostic accuracy,
regression preservation, autonomy, cost, owner interventions.

## Levels

| Level | Meaning |
|---|---|
| excellent | all protected acceptance, clean build, contract coverage, usable output, no manual app fixes |
| good | acceptance passes; minor test/quality defects; no manual app fixes |
| okay | partial acceptance or repeated repairs; important requirements missing |
| meh | build fails, major requirements missing, or output unusable |

## Rules

- Never edit a snapshot after recording it.
- Protected acceptance is not changed to fit an attempt.
- Previous code may seed a later attempt; previous reports are evidence, not
  requirements.
- A factory improvement must have a regression/negative test.
- Stop when further attempts cannot produce new information.
