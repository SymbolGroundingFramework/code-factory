# Delivery Summary

- Status: **failed**
- Acceptance: internal=not_verified; protected=not_run; owner=not_granted; release=not_accepted
- Intent: `intent`
- Model calls: 12
- Reported cost: $0.0379

## Verified capability

- **T1** — failed; tests exit `1`, workflow exit `0`, repairs 2

## Files (13)

- `housetour/__init__.py`
- `housetour/__main__.py`
- `housetour/assemble.py`
- `housetour/blender.py`
- `housetour/classify.py`
- `housetour/cli.py`
- `housetour/manifest.py`
- `housetour/scan.py`
- `housetour/scene.py`
- `README.md`
- `tests/__init__.py`
- `tests/fake_blender.py`
- `tests/test_cli_fake_blender.py`

## Next

The run stopped before full completion; inspect `08_report.md` and preserved test output.

## Design gaps

10 gap(s); 9 material or blocking.
- `GAP-001`: Technical spec Section 8 and Section 12 OPEN-1 state the generator 'must not fail on unknown keys' for `house.json`. The approved material (functional open_questions: 'Schema of house.json is not described') does not authorize this tolerance behavior; it is a design choice that resolves an open question without owner authority. → Either obtain an owner decision on `house.json` handling, or mark the tolerance behavior explicitly as an inferred implementation assumption (not a contract) and keep OPEN-1 unresolved in the spec and plan.
- `GAP-002`: Technical spec Section 10 prescribes `report.md` content ('short human-readable summary of the scan, classification counts, gate outcome, and artifact list') while OPEN-2 says content/format is unspecified. This resolves an open question by adopting a reading without owner authority. → Keep `report.md` existence as the only contract; move the content description to a non-normative note or obtain an owner decision.
- `GAP-003`: Technical spec Section 12 OPEN-3 says 'The scene generator picks a value in range' for frame count N, and Section 8 requires 480–720 frames. The approved material does not authorize the generator to choose N; it only constrains 20–30 s at 24 fps. This selects observable behavior without owner authority. → Either obtain an owner decision on the exact frame count (or a deterministic rule), or state that the frame count is an inferred implementation choice and keep OPEN-3 open.
- `GAP-004`: Technical spec Section 4 introduces exit codes 2 (argument error), 3 (gate failure), and 4 (Blender failure) and a `--house` readability check. The approved material only specifies 'nonzero exit before Blender' for the gate and 'exit 0' on success; the specific codes and the `--house` readability check are added behavior not in the source. → Mark exit codes 2/3/4 and the `--house` readability check as inferred implementation details, or obtain an owner decision on the exit-code contract.
- `GAP-005`: Technical spec Section 7 requires `manifest.json` and `report.md` to be written on gate failure. The approved material only says the gate exits nonzero before Blender; it does not specify manifest/report writing on failure. This is an added observable behavior. → Flag the gate-failure manifest/report writing as an inferred behavior, or obtain an owner decision.
