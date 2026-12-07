# Acceptance Revisions

## v1 — Technical artifact acceptance (original)

Added before the first real render. Checked:

- fake-Blender orchestration;
- JPEG/PNG classification and manifest;
- no-exterior failure;
- Blender nonzero failure;
- artifact presence.

Result: 3/3 fake-Blender acceptance (out19/out23).

This suite did **not** test visual correctness. It must not be represented as
having done so.

## v2 — Real artifact and visual sanity (new)

Added after inspecting out23 frames.

New obligations:

- real Blender run produces 600 frames, `.blend`, MP4 > 100 KB with `ftyp`;
- sampled frame has luminance stddev > 5 and > 50 colors;
- blank/near-uniform renders fail.

Result on out23: real MP4 passed size/header, **failed visual sanity**.

## Authorization status

v2 is a material new acceptance obligation. It is recorded here and pending
explicit owner ratification; it was added to prevent accepting a blank video, not
to weaken the original contract.

## Layered distinction

1. file/format integrity;
2. frame/scene non-blank sanity;
3. scene correctness / landmark fidelity;
4. subjective quality / owner acceptance.

Only levels 1–2 are automated today.
