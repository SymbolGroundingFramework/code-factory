# Capability Contract Template

A capability is an operation the system can actually perform under stated
conditions. A tool existing, or documentation existing, is not a qualified
capability.

## Contract

```json
{
  "id": "blender.headless_render",
  "capability": "Render a Blender scene to an image or video",
  "provider": "Blender 5.2 executable",
  "version": "5.2.0 LTS",
  "preconditions": [
    "blender executable present",
    "scene script is valid bpy",
    "output directory writable"
  ],
  "inputs": ["scene.py", "frame range", "resolution"],
  "outputs": ["rendered frame(s)", "blend file", "logs"],
  "effects": ["writes files", "consumes CPU/GPU time"],
  "probe": {
    "command": ["blender", "-b", "--python", "probe.py"],
    "expected_exit": 0,
    "expected_artifacts": ["probe.png"]
  },
  "verification": "artifact exists, nonempty, decodable, expected dimensions",
  "limitations": ["no bulk render concurrent with ComfyUI inference"],
  "status": "unknown",
  "qualified_at": null,
  "environment": null,
  "source_refs": []
}
```

## Status

- `unknown` — not exercised here.
- `qualified` — probe passed in this environment; record date, version, command,
  artifact hash.
- `failed` — probe failed; record error class and evidence.
- `stale` — version, driver, model, or environment changed; requalify.
- `unavailable` — prerequisite missing; block dependent work.

## Rules

1. Documentation is candidate knowledge, not qualification.
2. A probe must execute the real tool and inspect a real artifact.
3. Historical success elsewhere does not qualify the current machine.
4. Version and environment are part of the capability record.
5. Failure classes: missing prerequisite, wrong API, incompatible version,
   resource limit, invalid workflow, application defect, inadequate verification.
6. Record limitations, not only success.
7. Requalify after material environment changes.
8. A qualified capability may be reused only within its recorded limits.
9. Transfer test: repeat discovery/qualification on an unrelated tool before
   claiming the acquisition process is general.
10. Do not add domain-specific branches to the factory core; tool detail belongs
    in adapters, knowledge, and application code.

## Example: ComfyUI workflow

```json
{
  "id": "comfyui.run_workflow",
  "provider": "ComfyUI REST 8188",
  "preconditions": ["server responds to /system_stats", "models present"],
  "probe": ["POST /prompt", "poll /history/{id}", "GET /view"],
  "verification": "output file exists and decodes",
  "limitations": ["121 frames at 960x544 is the validated LTX unit"]
}
```

## Evidence

Store command, exit, stdout/stderr, artifact hashes, tool version, OS/driver,
date, and knowledge source hashes. Reuse the factory evidence record; do not
create a parallel registry.
