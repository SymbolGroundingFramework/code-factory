# Multimedia Knowledge Pack — What the Factory Can Use

Audit of `C:\multimedia` for the house-tour benchmark. This is a curated pack,
not a dump of the whole knowledge tree.

## Inventory

| Source | Size | Useful content | Gap |
|---|---|---|---|
| `blender_knowledge` | 10 files | Blender MCP install/protocol, chess/rigging topics, index | **House/scene modeling is placeholder**; no validated exterior/interior recipe |
| `comfy_workflows_documentation` | 2,538 files / 78.6 MB | Catalog, templates, blueprints, reference docs, control/depth examples | Mostly raw templates; many need model-specific validation; not all usable |
| `workflows` | 7 files | **Validated LTX 2.3 T2V/I2V API templates** with `$token` schema; Qwen image edit; conversion notes | No validated video-to-video or depth-control video template |
| `knowledge` | 19 files | ComfyUI REST/MCP tool guide, LTX details, Blender MCP, style/identity methods | Thin on Blender scene construction; no house workflow |

## Strong assets

### LTX 2.3 I2V/T2V
`workflows/video_ltx23_i2v.json` and `t2v.json`:

- 24/25 nodes, API format, live-run validated;
- tokens: `$prompt`, `$negative`, `$width`, `$height`, `$length`, `$seed`, `$prefix`, `$image`;
- fixed: 8-step distilled schedule, CFG 1.0, fps 24, model filenames;
- recommended 960×544, 121 frames (~5 s);
- warm-cache runtime ~2.5 min on this machine;
- requires `upload_image` before I2V.

### ComfyUI tool contract
`knowledge/comfyui/README.md` documents:

- REST `127.0.0.1:8188`, MCP `8766`;
- `comfy_status`, `comfy_models`, `list_workflows`, `run_workflow`, `get_job`, `fetch_output`, `upload_image`;
- token defaults and workflow conversion rules.

### Blender MCP
`knowledge/blender_mcp/` documents addon socket 9876, stdio transport, headless mode. Useful for interactive inspection, not batch rendering.

## Critical gap

**LTX I2V is image-to-video, not video-to-video.** It generates motion from a
still; it does not preserve a Blender camera path across a rendered clip.

Therefore:

- enhancing a Blender previz frame with LTX I2V will change camera motion;
- per-frame image editing causes flicker;
- preserving Blender motion requires a video-to-video/ControlNet-depth workflow,
  which is present only as unvalidated blueprints/archives.

`blender_knowledge` has no validated house-modeling recipe. The factory would have
to construct the house from primitives and general Blender API knowledge, then
prove it visually.

## Pack structure for the factory

```text
knowledge_pack/
  manifest.json              # source paths, hashes, versions, trust level
  capabilities/
    blender.json             # command, preconditions, outputs, limitations
    comfyui.json             # endpoint, health, upload/run/poll/fetch, limits
  workflows/
    video_ltx23_i2v.json     # copied template + token schema
    image_edit_qwen2511.json
  recipes/
    ltx_i2v.md               # exact call sequence, runtime, known risks
    blender_house.md         # primitives, camera, render, passes (to validate)
  references/
    ltx_workflow_details.md
    comfyui_tools.md
  index.json                 # keyword -> file, for deterministic retrieval
```

The factory gets the pack as **reference material and tool contracts**, not as
requirements. The owner spec remains authoritative.

## How it should affect construction

1. **Technical design** cites knowledge IDs and records chosen workflow.
2. **Plan** includes a tool-qualification tranche before scene work.
3. **Code** uses the exact workflow JSON and token names; no invented node names.
4. **Acceptance** checks tool status, upload, prompt submission, polling, output
   file, and provenance.
5. **Report** records workflow version/hash and whether motion was preserved.

## Recommended staged experiments

1. **Still enhancement** — Blender frame → Qwen image edit/RealVis. Validated
   image path; no motion claim.
2. **Single-shot I2V** — Blender keyframe → LTX I2V 121 frames. Accept generated
   motion; do not claim camera preservation.
3. **Depth-controlled video** — only after a video-to-video/ControlNet workflow
   is qualified. This is the real cinematic previz path.

Do not promise full video-to-video restyling from the current validated set.

## Knowledge quality rule

Each pack entry gets a trust level:

- `validated` — live run with output evidence;
- `documented` — source exists but not run here;
- `unvalidated` — blueprint/archive;
- `missing` — no usable source.

Only `validated` entries may support an acceptance claim.
