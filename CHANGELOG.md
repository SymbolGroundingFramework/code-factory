# Changelog

## 0.9.0 — 2026-12-07

First published release. Research release: usable, gated on measured verdict
accuracy, explicit about what it has not demonstrated.

### Release gate met

- Verdict agreement with an independent judge: **11/12** over two campaigns
- False successes: **0**
- Completion without uncontrolled crashes: **12/12**

### Added

- **Separated outcomes** in evidence: `artifact_acceptance` (always `not_run`
  inside the factory), `workflow_health`, `verification_completeness`,
  `release_eligibility`. A single status field previously let a failing artifact
  be reported as `complete`.
- **Durable error evidence**: a crashing run writes `07_evidence.json` with the
  exception, traceback tail, stage status and surviving files before re-raising.
- **Delivery helper** (`code_factory/delivery.py`): packages an accepted
  workspace and runs the packaged interface from the installed location.
- **Reasoning-effort resolver** (`code_factory/reasoning.py`): resolves a
  requested effort against the provider's advertised capabilities; an unsupported
  level is rejected, `nearest` and `none` policies are explicit. Measured: no
  accuracy gain on two tasks, and `high` exhausted the output budget on 2 of 3
  repair attempts.
- **Semantic oracle** (`code_factory/semantic_oracle.py`): converts a known
  fixture and decodes the output with a factory-owned reader. Qualified against a
  correct and a defective artifact before use.
- **Plan files**: `--plan-file` loads and validates a declared implementation
  plan instead of generating one.
- **Status vocabulary**: `unverified_test_conflict` and `unverified_tranches` join
  `complete` and `failed`, so a run that cannot verify its artifact says so
  instead of guessing.

### Changed

- Test regeneration runs **before** code repair when the artifact already runs and
  compiles: editing working code to satisfy a wrong generated test was damaging
  correct artifacts.
- A code response rejected by the validator is retried once with the rejection
  text, then fails the tranche rather than the run.
- Generated tests no longer define product contracts: the validator skips suite
  files and the code stage ignores test files it is handed.
- Gap analysis no longer blocks a build on contradictions between artefacts it
  wrote itself; blocking is reserved for owner decisions and self-contradictory
  requirements (`--gap-policy block` restores the old behaviour).

### Measured and not adopted

Recorded here so they are not rebuilt from hope:

- feature-coverage gate — identical score distributions over 3+3 builds
- prose obligation reviewer — 5–12% false positives, missed the known defect
- executable obligation probes — 0 detection on a known-defective artifact
- round-trip test instruction in the prompt — never implemented by the generator
- atomic-contract decomposition as intent text — median 12 vs 15 on the same class
- per-task reasoning effort — no gain, higher cost, budget exhaustion at `high`

### Known gaps

- "complete" means the factory's own tests passed, not that the software is
  correct. Independent acceptance remains the only trustworthy judge.
- One benchmark class (docx→rtf) is unresolved: builders drop table-cell
  delimiters. Retained as a hard regression case.
- Windows only in practice; one model; one provider family.
- Build-to-build variance is significant: the same specification can differ by a
  few acceptance tests between runs.
