# Code Factory Run Report

- Status: `failed`
- Acceptance: internal=not_verified; protected=not_run; owner=not_granted; release=not_accepted
- Intent: `C:\code_factory\benchmark\multimedia\house_tour\intent`
- Output: `C:\code_factory\benchmark\multimedia\house_tour\out8`
- Model calls: 12
- Reported cost USD: 0.037909
- Unknown cost: False

## Stage artifacts

- `00_inventory.json`
- `01_functional_spec.md`
- `02_nas.md`
- `02_akm.json`
- `03_technical_spec.md`
- `04_verification_strategy.md`
- `05_implementation_plan.md`
- `06_traceability.json`
- `05_plan.json`
- `05_gap_analysis.json`
- `00_coverage.json`
- `corpus/claims.json`
- `06_lessons.jsonl`

## Gap analysis

- Gaps recorded: 10
- Summary: The NAS and technical specification carry REQ-001..REQ-017 into components, interfaces, and contracts with good fidelity on the exact source contracts (CLI surface, shlex-split `--blender` prefix, fixed argv tail, non-recursive extension filter, keyword tables, exterior precedence, case-insensitive `staged`, `used` semantics, gate-before-Blender, manifest shape, output layout, integer `frames`, and the fake-Blender-plus-real-smoke acceptance policy). The plan's T1/T2/T3 tranches map cleanly onto those contracts and add negative-path tests. The material gaps are: (1) the technical spec resolves the undefined `house.json` schema (OPEN-1) by mandating that the generator accept the path and not fail on unknown keys, which is an owner-unauthorized reading of an open question; (2) the spec resolves OPEN-2 (`report.md` content) by prescribing a summary of scan/classification/gate/artifacts, again without owner authority; (3) the spec resolves OPEN-3 (frame count) by having the scene generator pick a value in range, which is an unauthorized selection of observable behavior; (4) the spec adds exit codes 2/3/4 and a `manifest.json`-before-gate ordering that are not in the approved material and are not flagged as inferred; (5) the spec's `build.json` `blend`/`video` values are marked INFERRED but the plan's acceptance asserts them as exact strings, hardening an inference into a contract; (6) the spec's classification matching is defined on the lowercased filename including extension, while the source says 'filename containing' — a reading that is defensible but not owner-authorized and not flagged; (7) the plan's T1 step 5 hardcodes 480 frames in the scene script, which is a concrete resolution of OPEN-3 and also risks violating the 20–30 s range if the actual rendered count differs; (8) the plan's T1 acceptance asserts `frames == 3` from the stub, which is fine, but the spec's `frames` derivation from `frames/frame_*.png` is not exercised against a real Blender run in any tranche, leaving REQ-016's integer fidelity only fake-tested; (9) the spec's `--house` readability check (exit 2) is an added behavior not in the approved material; (10) the spec's `report.md` written on gate failure is an added behavior not in the approved material. None of these contradict an owner-approved decision outright, but several select materially different observable behavior (exit codes, report content, frame count, house.json tolerance) without owner authority, which the instructions classify as blocking.
- `GAP-001` [material] technical: Technical spec Section 8 and Section 12 OPEN-1 state the generator 'must not fail on unknown keys' for `house.json`. The approved material (functional open_questions: 'Schema of house.json is not described') does not authorize this tolerance behavior; it is a design choice that resolves an open question without owner authority. → Either obtain an owner decision on `house.json` handling, or mark the tolerance behavior explicitly as an inferred implementation assumption (not a contract) and keep OPEN-1 unresolved in the spec and plan.
- `GAP-002` [material] technical: Technical spec Section 10 prescribes `report.md` content ('short human-readable summary of the scan, classification counts, gate outcome, and artifact list') while OPEN-2 says content/format is unspecified. This resolves an open question by adopting a reading without owner authority. → Keep `report.md` existence as the only contract; move the content description to a non-normative note or obtain an owner decision.
- `GAP-003` [material] technical: Technical spec Section 12 OPEN-3 says 'The scene generator picks a value in range' for frame count N, and Section 8 requires 480–720 frames. The approved material does not authorize the generator to choose N; it only constrains 20–30 s at 24 fps. This selects observable behavior without owner authority. → Either obtain an owner decision on the exact frame count (or a deterministic rule), or state that the frame count is an inferred implementation choice and keep OPEN-3 open.
- `GAP-004` [material] technical: Technical spec Section 4 introduces exit codes 2 (argument error), 3 (gate failure), and 4 (Blender failure) and a `--house` readability check. The approved material only specifies 'nonzero exit before Blender' for the gate and 'exit 0' on success; the specific codes and the `--house` readability check are added behavior not in the source. → Mark exit codes 2/3/4 and the `--house` readability check as inferred implementation details, or obtain an owner decision on the exit-code contract.
- `GAP-005` [material] technical: Technical spec Section 7 requires `manifest.json` and `report.md` to be written on gate failure. The approved material only says the gate exits nonzero before Blender; it does not specify manifest/report writing on failure. This is an added observable behavior. → Flag the gate-failure manifest/report writing as an inferred behavior, or obtain an owner decision.
- `GAP-006` [material] technical: Technical spec Section 10 marks `build.json` `blend` and `video` values as INFERRED ('house.blend', 'tour.mp4'), but the plan's T1 acceptance asserts these exact strings. The source only shows `"..."`; the plan hardens an inference into a contract. → Either obtain an owner decision on the exact `blend`/`video` values, or relax the plan acceptance to assert the keys exist and are strings, keeping the exact values as an inferred assumption.
- `GAP-007` [minor] technical: Technical spec Section 5 defines classification matching as substring containment on the lowercased filename including extension, while the source says 'filename containing'. The extension-inclusion reading is defensible but not owner-authorized and is not flagged as inferred. → Flag the extension-inclusion reading as an inferred assumption, or obtain an owner decision on whether the extension participates in keyword matching.
- `GAP-008` [material] plan: Plan T1 step 5 hardcodes 480 frames in the generated scene script, which is a concrete resolution of OPEN-3 and also risks violating the 20–30 s range if the actual rendered count differs from 480. The spec's `frames` derivation from `frames/frame_*.png` is only exercised against the fake stub (T1 acceptance asserts `frames == 3`), never against a real Blender run. → Remove the hardcoded 480 from the plan step or mark it as an inferred choice; add a real-Blender smoke-render check (T3) that asserts `build.json` `frames` equals the actual `frames/frame_*.png` count and falls in 480–720.
- `GAP-009` [material] tests: REQ-016 requires `frames` to be an integer equal to the actual rendered count. The plan's T1/T2 tests only verify this against the fake stub's known count; no tranche verifies integer fidelity or actual-count derivation against a real Blender run, and T3 only documents a manual record template. → Add to T3 a concrete smoke-render acceptance step that runs real Blender, reads `build.json`, and asserts `frames` is an int equal to the number of `frames/frame_*.png` files and within 480–720.
- `GAP-010` [material] NAS: NAS Section 8 OPEN-1/OPEN-2/OPEN-3 are carried as open items, but the NAS Section 4 claims 'No unmapped obligations' and Section 5 decisions DEC-001..DEC-006 do not include the open-item resolutions that the technical spec adopts (house.json tolerance, report content, frame-count choice). The NAS and technical spec are inconsistent about whether these are open or resolved. → Align NAS and technical spec: either keep OPEN-1/2/3 open in both and mark the technical spec's resolutions as inferred, or add explicit owner-authorized decisions to both.

## Tranches

- `T1`: failed (repairs 2, test exit 1, workflow exit 0, lint exit 0, stagnated)

## Test runs

- exit `1`, timeout `False`
- exit `1`, timeout `False`
- exit `1`, timeout `False`

## Files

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
