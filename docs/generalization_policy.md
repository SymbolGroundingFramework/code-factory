# Generalization Policy

The house tour is a test case, not the product. A change is adopted only if it
improves the factory for unrelated applications.

## Required for every factory change

1. **Observed defect** — reproducible evidence from a real run.
2. **Root-cause layer** — factory, specification, acceptance, application,
   environment/toolchain, or unavailable capability.
3. **Why general** — the mechanism contains no app name, domain term, benchmark
   ID, or house-tour-specific branch.
4. **Smallest mechanism** — validation, state, contract, or prompt change; no new
   framework unless the defect cannot be fixed otherwise.
5. **Regression/negative test** — proves the defect is detected or prevented.
6. **Unrelated-application check** — at least one non-house-tour case or the full
   SF-50 regression; no regression allowed.
7. **Evidence** — before/after behavior, cost, and remaining limitations.

If a fix only helps the house tour, it is app knowledge, not a factory fix. Put it
in the spec or knowledge pack.

## Anti-overfitting rules

- No application names, filenames, requirement IDs, or domain words in factory
  code or prompts.
- No “if house_tour” branches.
- Prompt changes must be structural (exact output, per-op fields, verification
  method), not a recital of one benchmark.
- Contract probes must be generic: CLI exit/stdout, HTTP status/body, file-content
  assertions.
- A benchmark-specific acceptance test may not be copied into the factory.

## Classification

| Layer | Example | Action |
|---|---|---|
| Factory | test validator rejects conftest | general fix + regression |
| Specification | ambiguous `used` semantics | owner decision |
| Acceptance | duplicate-path fixture contradicts spec | correct fixture |
| Application | wrong report headings | repair or rebuild, no hand patch |
| Environment | ComfyUI not running | start/qualify tool, report |
| Capability | no video-to-video workflow | declare unavailable |

## Metrics to track across apps

- build success rate;
- protected acceptance pass rate;
- `test_generation_blocked` and collection failures;
- repairs per tranche;
- contract-probe failures;
- cost per accepted deliverable;
- owner interventions;
- regression failures;
- repeated defect classes.

A change that lowers one app’s cost but raises another’s failure rate is not an
improvement.
