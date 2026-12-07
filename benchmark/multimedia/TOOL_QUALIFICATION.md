# Multimedia Tool Qualification

Status of external tools for the house-tour benchmark. This is environment and
capability evidence, not application acceptance.

## Status

| Capability | Evidence | Status |
|---|---|---|
| Blender 5.2 executable | `blender.exe --version`; headless 320×240 PNG render | **qualified** |
| Blender headless scene script | Only generated app scripts; none executed successfully end-to-end | **unqualified** |
| Blender MCP addon / socket 9876 | Not connected or tested | **unqualified** |
| Blender MCP daemon 8764 | Not started/tested | **unqualified** |
| ComfyUI REST 8188 | Connection refused when checked | **not running** |
| ComfyUI MCP 8766 | Not started/tested | **unqualified** |
| ComfyUI LTX 2.3 workflow | Historically live-validated per local notes; not run in this session | **documented, not revalidated** |
| ffmpeg CLI | Not on PATH; Blender FFmpeg output unverified | **unqualified** |
| Real photo ingestion | 34 files inventoried; no real render | **unqualified** |
| House modeling recipe | No validated bpy house/camera recipe in knowledge pack | **missing** |
| Video-to-video / depth-controlled restyle | Only unvalidated blueprints | **missing** |

## What the current house-tour failure is

The factory's T1/T2 failures are generated-application failures:

- test collection defects;
- runtime `IndexError` in generated report/format code;
- fake-Blender argv/exit mismatch;
- report headings not matching the spec.

They are **not** evidence that Blender or ComfyUI failed. Real Blender was never
invoked by the app, and ComfyUI was never called.

## Minimal qualification sequence

1. Blender headless: create cube, camera, light; render one PNG. **Done.**
2. Blender scene script: execute a generated minimal scene with a real `.blend`
   and one frame.
3. ComfyUI REST: start server; query `/system_stats`; upload one image; run one
   short workflow; fetch output.
4. ComfyUI LTX: one 121-frame 960×544 clip; verify MP4 and duration.
5. Blender MCP: connect to 9876 and execute a trivial scene query.
6. ffmpeg/Blender video: encode or verify one MP4.

Run Blender and ComfyUI sequentially; never bulk-render and run inference at the
same time.

## Factory capability gap

The factory has:

- a knowledge input channel;
- a per-tranche command verification method;
- CLI/HTTP/file contract probes;
- bounded repair.

It does **not** have:

- a declared capability contract with health checks;
- a tool-qualification tranche that runs before construction;
- selection/retrieval of the relevant knowledge for a tool;
- recording of which knowledge sources were used and validated.

The next general mechanism is a capability record:

```json
{
  "capability": "blender.headless_render",
  "provider": "Blender 5.2",
  "preconditions": ["executable exists"],
  "probe": ["blender", "-b", "--python", "probe.py"],
  "outputs": ["probe.png"],
  "limitations": ["no GPU bulk render with ComfyUI"]
}
```

The factory must qualify the probe before claiming the capability.
