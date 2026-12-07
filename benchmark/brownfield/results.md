# Brownfield Three-Release Experiment

Small unfamiliar existing module, enhanced across three fresh factory runs.

## Baseline

`calc.py` provided `add(a,b)` and `sub(a,b)`; baseline tests passed before any
change.

## Releases

| Release | Requested | Build | Baseline | Cumulative acceptance | Calls / cost |
|---|---|---|---|---|---|
| 1 | add `mul`, `div` (zero -> ValueError) | clean | 2/2 | 2/2 | 10 / $0.0080 |
| 2 | add `pow` | clean | 2/2 | 2/2 | 10 / $0.0075 |
| 3 | add `mod` (zero -> ValueError) | clean | 2/2 | 2/2 | 8 / $0.0049 |

Each release started from the previous `calc.py`, not from scratch, and preserved
all earlier public functions. Total known cost: **$0.0204**.

## Root cause found and fixed

The first attempt ignored the existing `calc.py` and built a parallel `app`
package; its own tests passed while the enhancement was absent.

Fix: existing workspace `.py` files are now included in the active context as
`existing_code`, and technical design must modify them in place, preserve public
functions and avoid a parallel package. This is the smallest brownfield support
change; no new mode or agent.

## Evidence

- baseline: `benchmark/brownfield/baseline/`
- release intents/acceptance: `release2/`, `release3/`, first at `intent/`,
  `acceptance/`
- outputs: `out2/` (release 1), `out3/` (release 2), `out4/` (release 3)

## Limitations

- One small single-module app, not a 3x5OS subsystem.
- No mid-build interruption during a release; SP4 covers process restart, but the
  combination with brownfield change is still unproven.
- No multi-module change-impact analysis; the app has one module.
- The generated tests are not the evidence; protected acceptance is.

## Next

Use the same procedure on a small multi-module app, then an isolated 3x5OS
subsystem. Do not claim architecture-aware impact analysis from this experiment.
