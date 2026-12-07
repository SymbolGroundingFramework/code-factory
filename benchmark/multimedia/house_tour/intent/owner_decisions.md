# Owner Decisions

Decision: `used` is true for every exterior, non-staged photo and false otherwise.

Decision: `frames` in build.json is an integer count.

Decision: when a filename matches both exterior and interior keywords, exterior wins.

Decision: `staged` matching is case-insensitive.

Decision: `--blender` is a shell-style command prefix split with shlex rules.

Decision: deterministic acceptance may use a fake Blender, but a separate real Blender smoke render is required before claiming visual output.

Decision: never delete pre-existing OUT contents; overwrite only declared artifacts, and stale files may remain.

Decision: project completion requires at least one recorded real-Blender smoke render; a skipped smoke test is not completion.

Decision: photo extensions and exterior/interior keyword matching are case-insensitive.

Decision: the appended <scene.py> argument is realized as <out_dir>/scene.py so scene.py lives under OUT as the spec requires.

Decision: declared artifacts, including report.md and build.json, may be overwritten on rerun; unrelated pre-existing files must survive byte-identical.

Decision: if the real-Blender smoke is skipped, T3 acceptance must fail; a skip is not completion.

Decision: scene.py may embed the house.json path literal and read OUT_DIR from sys.argv after --; both are authorized implementation details.

Decision: house.json must contain stories, footprint.shape, footprint.width_units, footprint.depth_units, roof, carport, front, shed, and screened_porch; dimensions are model units, not measured feet.

Decision: manifest.json is a JSON object whose top-level photos key is an array of objects with path, role, staged and used. It is never a bare list.

Decision: tour.mp4 must be a real encoded MP4 derived from rendered frames, not a stub or placeholder; minimum 100 KB and an ftyp header.

Decision: --blender uses Windows-aware command parsing: quoted paths and backslashes must survive; POSIX shlex stripping of backslashes is invalid on Windows.

Decision: tour.mp4 must be encoded from the rendered frames or produced by Blender FFmpeg; writing a stub or placeholder is a contract violation even when a fake Blender is used.

Decision: the real-Blender acceptance check is mandatory for any visual-output claim; fake-Blender acceptance is orchestration evidence only.

Decision: the camera orbit radius must be at least 1.7 times the larger footprint dimension and its elevation at least 0.12 times that dimension (minimum 4 units) for a one-story house; it targets the house center and must never be inside geometry.

Decision: the rendered tour must visibly show the house and ground; a near-uniform or blank frame is a failure even if the MP4 is valid.

Decision: use Windows-aware path parsing so a quoted C:\Program Files\... Blender path works without 8.3 or forward-slash workarounds.


Decision: real-Blender smoke evidence is smoke_record.json in OUT with fields timestamp (UTC ISO-8601), blender_version, tour_mp4_sha256, and status (pass or skipped). T3 acceptance fails if the file is absent or status is not pass. T1 fake-Blender acceptance is orchestration evidence only and does not satisfy this record.

Decision: house.json types are: stories integer; footprint.shape/roof/carport/front/shed/screened_porch strings; footprint.width_units/depth_units numbers. screened_porch is the string ront_right, never a boolean.


Decision: T1 may assert the chosen implementation defaults frame_end=576 and BLENDER_EEVEE_NEXT/BLENDER_WORKBENCH, provided they remain within the 480-720 frame/20-30s contract and the engine is available in Blender 5.2.

Decision: report.md must contain the six exact headings already specified; additional orchestration notes are authorized but not a substitute for the headings.

Decision: `screened_porch` is descriptive only and does not change scene geometry beyond the front porch.

Decision: OUT_DIR is passed to Blender as an absolute resolved path.



Decision: gable ridge height is at most 0.15 x footprint width (and at least 0.08 x width); roof bounds must stay within footprint plus 10% overhang, with max z <= wall_top + 0.15 x width.

Decision: the camera must be aimed at the house center; a zero rotation or forward vector that does not point at the house center is invalid. Verify forward dot normalized(target-pos) > 0.99 before rendering.

Decision: the app writes scene_audit.json with object bounds, camera location/rotation/forward, target, and a boolean house_visible check.
