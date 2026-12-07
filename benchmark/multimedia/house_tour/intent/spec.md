# House Tour — Exterior Virtual Tour (Frozen Benchmark v0)

The software factory must build this application. Do not supply an implementation
plan or source.

## Invocation

```
python -m housetour --photos DIR --house house.json --out DIR [--blender CMD]
```

`--blender` is a command prefix, default `blender`. The application appends:

```
-b --factory-startup --python <scene.py> -- <out_dir>
```

The generated Blender script must create the scene, save `house.blend`, render a
20–30 second exterior tour to `tour.mp4`, and write at least one frame under
`frames/`.

## Photo ingestion

- Read `.jpg`, `.jpeg`, `.png` files directly in `--photos` (not recursive).
- Classify each by filename:
  - exterior: `front`, `back`, `yard`, `carport`, `drone`, `shed`, `porch`,
    `garden`, `house`, `exterior`;
  - interior: `kitchen`, `living`, `bed`, `bath`, `laundry`, `office`, `room`,
    `interior`;
  - otherwise `unknown`.
- Mark any filename containing `staged` as `staged: true`.
- At least one exterior photo is required; otherwise exit nonzero before Blender.
- `manifest.json` records every photo: relative path, role, staged flag, used flag.
  Interior and staged photos must not be used as exterior facade evidence.

## House facts

`house.json` is owner-approved. Fields: `stories`, `footprint.shape`,
`footprint.width_units`, `footprint.depth_units`, `roof`, `carport`, `front`,
`shed`, `screened_porch`, `notes`.

Dimensions are model units, not measured feet. The application must not claim
survey accuracy.

## Scene requirements

- Ground plane, single-story rectangular massing, gable roof, attached right
  carport, front porch, detached rear-left shed.
- Use selected exterior photos as facade reference planes or textures where
  feasible. Do not invent interior geometry.
- Camera path must show front, right/carport, rear, and left sides.
- 640×360, 24 fps, 20–30 seconds. Use a rendering engine available in Blender 5.2
  without external assets.

## Outputs

```
OUT/
  house.blend
  tour.mp4
  frames/frame_0001.png
  scene.py
  manifest.json
  report.md
  build.json
```

`build.json`: `{"status":"built","blend":"...","video":"...","frames":N}`; exit 0.

`report.md` must contain sections: Source inventory, Assumptions, Observed vs
inferred, Tool invocation, Outputs, Unknowns. It must state that geometry is
approximate and interiors are not modeled.

## Failure semantics

Missing/empty photo folder, no exterior photos, invalid house JSON, missing
Blender, Blender nonzero exit, or missing outputs: exit nonzero with readable
stderr, no `"status":"built"`, and no false success. Do not fabricate output
files.

## Constraints

Standard library only for the application. No network. Do not execute generated
code other than the Blender scene through the declared command. Never claim
photorealistic or survey-grade fidelity.
