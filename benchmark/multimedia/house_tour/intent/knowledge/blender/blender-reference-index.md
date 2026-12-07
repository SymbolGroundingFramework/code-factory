# Blender 5.2 Reference Index

Source: **installed Blender 5.2.0 LTS introspection**, not the website.

Why: `https://docs.blender.org/manual/en/5.2/` and `/api/5.2/` returned HTTP 403
from this environment. The installed executable is the authoritative version for
this machine.

## Files

- `blender-5.2-api.json` — operator property names, camera properties, render
  properties for the installed build.

## Key facts verified by introspection

- `bpy.ops.mesh.primitive_cone_add` properties include `radius1`, `radius2`,
  `depth`, `vertices`; there is no `radius`.
- `bpy.ops.render.render` supports `animation` and `write_still`.
- `bpy.ops.wm.save_as_mainfile` takes `filepath`.
- Camera properties are on `bpy.types.Camera.bl_rna`, not class attributes.
- Render properties are on `bpy.types.RenderSettings.bl_rna`.

## Retrieval guidance

For a gray/blank frame, retrieve camera, clipping, render, and object-bounds
sections — not sculpting/UI chapters.

For a Python API error, check the operator's actual property list in the JSON
before rewriting the call.

## Official docs

If the owner downloads the 5.2 manual/API offline archive, add it under
`knowledge/blender-docs/` with a version and date. Do not paste the full manual
into prompts; index it and retrieve task-relevant sections.

## Limits

- Introspection gives signatures, not composition/aesthetic guidance.
- It does not replace a qualified scene-construction recipe.
- It does not prove a rendered image is meaningful.
