# House Tour Exterior v0 — Factory Result

**Status: FAILED protected acceptance.** The factory produced an application, but
it does not satisfy the frozen report contract and its generated tests are red.

## Inputs

- Photos: `C:\temp\listing` (34 files: 10 JPG, 24 PNG; exteriors, interiors,
  duplicates and staged images).
- House facts: `fixtures/house.json` (owner-confirmed: one story, rectangle,
  gable, attached right carport, street-side front, detached rear-left shed,
  front-right screened porch; dimensions are model units, not measured).

## Runs

| Run | Calls | Cost | Build | Protected acceptance |
|---|---|---|---|---|
| out | 11 | $0.0341 | failed T1 | 1/3 |
| out2 | 12 | $0.0370 | failed T1 | 1/3 |

Total known cost: **$0.0711**.

## What passed

- `no_exterior_fails_before_blender`: correct nonzero exit, no build JSON.
- `blender_failure_is_not_success`: correct nonzero exit, no video.

## What failed

`test_fake_blender_builds_tour` fails on `report.md` headings. The spec requires:

```text
Source inventory
Assumptions
Observed vs inferred
Tool invocation
Outputs
Unknowns
```

The generated report uses different headings (`Inputs`, `Photo classification`,
`Engine choice`, `Frame count`, ...). The application otherwise produced
`house.blend`, `tour.mp4`, `scene.py`, `manifest.json`, `build.json` under the
fake Blender.

## Generated-test defects

Build T1 failed both runs:

- 9 failed tests, 5 collection errors in the latest run;
- failures include scene camera-side/render-settings/interior-geometry assertions;
- collection errors in photo classification tests.

This is the same generated-test reliability problem seen in SP1, SP2, H12 and
HC-01.

## Root causes

1. **Report contract not enforced.** A natural-language heading requirement is
   not mechanically checked before `verified`; the model paraphrased headings.
2. **Generated tests are unreliable for tool-oriented apps.** They assert internal
   scene details and fail collection.
3. **No `file_contains` contract probe.** CLI/HTTP probes exist, but output-file
   content contracts do not.

## Not run

- Real Blender render of the generated scene.
- ComfyUI enhancement (stage 2).
- Any 3D/visual acceptance.

These were not reached because the build and protected acceptance failed.

## Smallest next corrections

1. Add a deterministic `file_contains` contract check type for required report
   headings/output sections; feed failures to one bounded repair.
2. Treat exact heading strings as a contract, not prose.
3. Keep the app unchanged; do not patch generated source by hand.
4. Then rerun the same acceptance, then one real Blender smoke render.

## Knowledge-pack runs

A curated `intent/knowledge/` pack was added: validated LTX I2V workflow,
conversion notes, ComfyUI tool contract, LTX details and the knowledge audit.

| Run | Calls | Cost | Outcome |
|---|---|---|---|
| out3 | 8 | $0.0184 | blocked by gap analysis: five unspecified semantics |
| out4 | 10 | $0.0281 | tests rejected: no `test_*` functions |
| out5 | 4 | $0.0136 | technical rejected: `.jpg` fixture extension |
| out6 | 10 | $0.0345 | tests rejected again: no `test_*` functions |
| out7 | 10 | $0.0323 | `test_generation_blocked`; knowledge pack loaded (17 refs); acceptance 1/3 |
| out8 | 12 | $0.0379 | reached code; build failed T1; acceptance 1/3 |
| out9 | 15 | $0.0552 | two tranches; T1 verified, T2 failed; acceptance 1/3 |
| out10 | 10 | $0.0394 | T1 test collection defect: missing `_helpers` |
| out11 | 12 | $0.0418 | tests regenerated; app runtime `IndexError`; acceptance 1/3 |
| out12 | 12 | $0.0401 | capability probes: Blender passed, ComfyUI optional failed; T1 failed; acceptance 1/3 |
| out13 | 11 | $0.0413 | T1 contract detected report-heading violation; one repair failed; acceptance 1/3 |
| out14 | 8 | $0.0267 | gap analysis blocked on OUT cleanup and real-smoke semantics |
| out15 | 15 | $0.0517 | T1 verified; T2 failed; manifest shape wrong; acceptance 1/3 |
| out16 | 8 | $0.0248 | gap blocked: artifact precedence ambiguity |
| out17 | 9 | $0.0287 | gap blocked: scene path/OUT_DIR detail |
| out18 | 12 | $0.0431 | manifest top level not object; repair ineffective; acceptance 1/3 |
| out19 | 13 | $0.0468 | manifest object fixed; **protected acceptance 3/3**; build red on 2 generated tests |
| out23 | 16 | $0.0634 | fake acceptance 3/3; real MP4 232 KB/600 frames; **real visual sanity FAIL** |
| out24 | 9 | $0.0320 | gap blocked: dangling REQ-015 |
| out25 | 8 | $0.0302 | gap blocked: real-smoke evidence schema |
| out26 | 13 | $0.0474 | real Blender `primitive_cone_add(radius=...)` TypeError |
| out27 | 12 | $0.0450 | real self-check fails: camera aim delta=2.139 |
| out28 | 8 | $0.0300 | test generation blocked |
| out29 | 10 | $0.0321 | app rejects `screened_porch` string as non-bool |
| out30 | 8 | $0.0321 | gap blocked: frame-count/report contract ambiguity |

Root cause of the camera-aim abort: the check used `orbit_radius` instead of the
actual camera-to-center distance, undercounting the vertical component. This is a
verification false positive, not a bad camera.

Real Blender produced 600 frames, a 94 KB `.blend`, and a 232 KB MP4. But the
sampled frame has only ~27 colors and luminance stddev ~1.2: a near-uniform gray
image. The camera/geometry is effectively inside or facing a blank surface.
Technical artifact acceptance is not visual acceptance.

Owner decisions resolved the five semantics. The factory still cannot generate a
valid test tranche for this tool-oriented application. No accepted app.

`test_generation_blocked` is now a first-class outcome: it stops before code,
does not spend repair cycles, and records the exact validator error.

After allowing test support files (`conftest.py`, helpers), out8 passed test
validation and reached code. Its generated app still fails protected acceptance:
the fake-Blender invocation exits 1, and the report uses non-spec headings.

## Limitation

This result does not establish multimedia pipeline capability. It establishes
that the factory can generate a plausible multi-module orchestrator but cannot
yet make it satisfy a frozen report contract or produce trustworthy generated
tests for a 3D-tool application.

| out37 | 8 | n/a | assignment intake; T1 test_generation_blocked |


| out38 | 14 | $0.0588 | frames named frame_%04d.png0001.png; real missing frame |
| out39 | 13 | $0.0537 | frames fixed; MP4 missing; first/middle frames byte-identical |


| out40 | 13 | $0.0544 | gable prism; report headings fail; frames visible roof |
| out41 | 12 | n/a | lower camera; near-uniform gray; no MP4 |


| out42 | 12 | n/a | one-frame house mass/roof visible; 252 colors, stddev 28.8; frames differ; no MP4; roof overhang ~2x |


| out43 | 8 | $0.0324 | gap blocked: smoke_record vs fake T3 verification |


| repair-1 | 9 | n/a | narrow roof repair preserved camera; roof still 63x33.6; no MP4 |

