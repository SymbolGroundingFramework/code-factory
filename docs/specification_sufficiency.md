# Specification sufficiency (research track)

**Hypothesis.** Much of the difficulty in autonomous software construction comes
from incomplete engineering specifications, not only from an inability to write
code. This is testable.

**Method.** Take a working application. Reverse-engineer it into a
specification. Hide the implementation. Have the factory rebuild from the
specification alone. Judge the rebuild with the original application's
independently-authored acceptance suite. When it fails, decide — with evidence —
whether the specification or the builder is at fault, amend, and repeat.

The output is an empirically supported answer to "what belongs in a
specification", not another opinion about it.

## Two qualifications that keep this honest

1. **A failed rebuild does not prove the specification was incomplete.** The
   model, the construction process, or the integration may be at fault.
2. **A successful rebuild does not prove the specification was complete.**
   Many implementations can satisfy the same tests, and the tests may not cover
   every behaviour.

The practical finding is narrower and more useful: *which specification
elements are sufficient for a given class of application, rebuilt by this
factory, within these resource limits.*

## Specification levels

Compare the same reference application at increasing detail. Do not assume more
detail is better.

| Level | Contains |
|---|---|
| **S1** | Behaviour: requirements, observable inputs/outputs, exit codes, error behaviour, examples |
| **S2** | S1 + components, responsibilities, dependencies, data flow |
| **S3** | S2 + public function contracts, schemas, error semantics, side effects |
| **S4** | S3 + significant internal operations, state transitions, algorithms, resource limits |
| **S5** | S4 + file structure and implementation detail where evidence justifies it |

Expected shape of the result: S1 suffices for trivial apps; S2–S3 reduce
interface mismatch as complexity grows; S4 matters for numerically or
operationally delicate systems; S5 may *hurt* by over-constraining the builder
and inflating context.

## Failure taxonomy

Every failed rebuild is classified before any spec change is made:

| Class | Meaning | Response |
|---|---|---|
| `specification_omission` | A requirement was never stated | Add it |
| `specification_ambiguity` | Two readings were possible | Disambiguate |
| `construction_failure` | Spec correct, code ignored it | Improve the factory |
| `model_or_tool_limit` | Spec correct, capability insufficient | Change model/tools |
| `integration_failure` | Parts worked, assembly did not | Improve integration |
| `evaluation_defect` | The oracle was wrong or too weak | Fix acceptance |

Do not respond to every failure by adding specification detail; that makes the
experiment circular and ends with a spec that restates the source.

## Controls

- The reference implementation is never copied into the build workspace.
- The acceptance suite is never placed in the assignment.
- Each specification revision is frozen and recorded with its attempt.
- Held-out cases are reserved so the spec cannot be overfitted to the examples
  used during iteration.
- Behavioural equivalence, never textual similarity.

## Metrics

- **pass@1** — acceptance tests passing on the first rebuild.
- **iterations to pass** — amendments required.
- **spec sufficiency** — share of public contracts carrying a test id.
- **compression** — spec size ÷ source size. Above ~1.0 suggests transcription;
  below ~0.2 suggests under-specification.
- **cost and wall time** per attempt, including specification effort.

## Ladder

| Exp | Reference app | New axis |
|---|---|---|
| EXP-01 | task queue CLI (JSON store, 4 commands, exit codes) | cross-command contracts |
| EXP-02 | wrapper around an external process (ffmpeg/ffprobe) | subprocess contracts, parsing, environment |
| EXP-03 | change one behaviour in an existing app | brownfield localization |

One new axis per rung; otherwise a failure does not identify which axis broke.

## Current implementation

`C:\temp\roundtrip\` — harness, reference app, specs, runs. The harness is
deliberately small: it stages a level, invokes the existing factory, evaluates
with the hidden acceptance suite, and records a classified report. No second
factory, no new orchestration layer.
