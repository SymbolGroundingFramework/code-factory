# housetour

A single Python CLI package that classifies house photos by filename, writes a
manifest, generates a Blender scene script, invokes Blender headless to build a
single-story house scene and render a 20-30 s orbit tour, and writes a
deterministic, inspectable output directory.

Python 3.11+, standard library only.

## Usage

```
python -m housetour --photos DIR --house house.json --out DIR [--blender CMD]
```

- `--photos DIR` (required): directory scanned non-recursively for `.jpg`,
  `.jpeg`, `.png` files.
- `--house house.json` (required): path passed through to the scene generator;
  the schema is OPEN-1 and is treated as opaque.
- `--out DIR` (required): output directory; created if absent.
- `--blender CMD` (optional, default `blender`): shell-style command prefix,
  split with `shlex.split` (POSIX rules).

## Exit codes

| Code | Condition |
|---|---|
| 0 | Build succeeded; `build.json` written with `status: "built"`. |
| 2 | Argument error (missing required flag, unreadable `--photos` directory, unreadable `--house` file). INFERRED: the `--house` readability check and the 2/3/4 code assignments are inferred, not owner-authorized. |
| 3 | Gate failure: no exterior photo found. Blender is not invoked. |
| 4 | Blender invocation failed (nonzero subprocess exit, or expected artifacts missing). |

## Output layout

```
OUT/
  manifest.json   # {"photos": [{path, role, staged, used}, ...]} in scan order
  scene.py        # generated Blender scene script
  report.md       # human-readable summary (content is OPEN-2)
  build.json      # {status, blend, video, frames} (written only on success)
  house.blend     # produced by Blender
  tour.mp4        # produced by Blender
  frames/
    frame_0001.png
    ...
```

`build.json`:

```json
{"status": "built", "blend": "house.blend", "video": "tour.mp4", "frames": 480}
```

`blend` and `video` are paths relative to `OUT` (INFERRED from the approved
material; the source only shows `"..."`). `frames` is an integer equal to the
number of `OUT/frames/frame_*.png` files after the Blender run.

## Classification

Applied to the lowercased filename (including extension):

1. `staged` = `"staged"` appears in the lowercased filename.
2. `role` = `exterior` if any exterior keyword appears; else `interior` if any
   interior keyword appears; else `unknown`. Exterior takes precedence.
3. `used` = (`role == "exterior"` and not `staged`).

Exterior keywords: `front`, `back`, `yard`, `carport`, `drone`, `shed`,
`porch`, `garden`, `house`, `exterior`.

Interior keywords: `kitchen`, `living`, `bed`, `bath`, `laundry`, `office`,
`room`, `interior`.

## Fake-Blender acceptance

Deterministic acceptance uses a fake Blender stub:

```
python -m housetour --photos P --house H --out O \
    --blender 'python tests/fake_blender.py'
```

The stub writes `house.blend`, `tour.mp4`, and a known number of
`frames/frame_*.png` files into the `--out` directory passed after `--`, then
exits 0. The harness asserts exit code, `manifest.json` contents, `build.json`
contents (including integer `frames`), and the presence of `scene.py` and
`report.md`.

Run the tests with:

```
python -m unittest tests.test_cli_fake_blender
```

## Manual real-Blender smoke render

A separate real-Blender smoke render must be executed and recorded before any
claim of visual output (REQ-017). This is a manual gate; it is not automated by
the fake-Blender harness. Run the CLI with `--blender blender` (or the full
path to a Blender 5.2 binary) and inspect `OUT/house.blend`, `OUT/tour.mp4`, and
`OUT/frames/`.

## Open items

- **OPEN-1**: `house.json` schema is not described in approved material. The
  generator accepts the path and does not fail on unknown keys; semantics are
  undefined. (INFERRED tolerance.)
- **OPEN-2**: `report.md` content/format is not described. The file must exist;
  content is unspecified. The implementation writes a short human-readable
  summary of the scan, classification counts, gate outcome, and (on success)
  the artifact list. (INFERRED content.)
- **OPEN-3**: Exact frame count N is not fixed by spec (20-30 s at 24 fps =>
  480-720 frames). The scene generator picks `480` (INFERRED implementation
  choice); `frames` in `build.json` equals the actual rendered count.
