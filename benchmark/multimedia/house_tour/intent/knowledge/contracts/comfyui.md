# ComfyUI Knowledge Base — Complete Reference

> This knowledge base is automatically indexed in `registry/knowledge_registry.json`
> and discovered via the enhanced registry system.

## Overview

ComfyUI is the AI image/video generation engine driving the virtual film studio.
We run it locally on our machine (Strix Halo iGPU / ROCm) with our custom
MCP server at `mcp/comfy_server.py`.

## Architecture

### Our Setup
- **ComfyUI engine**: `C:\AI\engines\comfyui\`
- **REST API**: `http://127.0.0.1:8188`
- **MCP server**: `http://127.0.0.1:8766/mcp` (`mcp/comfy_server.py`)
- **Workflows directory**: `C:\multimedia\workflows\`
- **Output directory**: `C:\AI\engines\comfyui\output\`
- **Input directory**: `C:\AI\engines\comfyui\input\`

### Available Workflow Templates
| Template | Type | Nodes | Tokens |
|---|---|---|---|
| `txt2img_example` | Text-to-Image | 6 | prompt, negative, width, height, steps, cfg, seed |
| `video_ltx23_t2v` | Text-to-Video (LTX 2.3) | 24 | prompt, negative, width, height, length, seed, prefix |
| `video_ltx23_i2v` | Image-to-Video (LTX 2.3) | 25 | prompt, negative, width, height, length, seed, prefix, image |
| `image_edit_qwen2511` | Image Editing (Qwen) | — | prompt, image |

### Token System
Workflow templates use `$token` substitution:
- `$prompt` — generation prompt
- `$negative` — negative prompt (default: "blurry, low quality, watermark")
- `$width` / `$height` — output dimensions (default: 512×512)
- `$steps` — sampling steps (default: 20)
- `$cfg` — CFG scale (default: 7.0)
- `$seed` — random seed (auto-generated if omitted)
- `$image` — input image filename (for img2img/i2v, must be uploaded first)
- `$prefix` — output filename prefix
- `$length` — frame count (for video)
- `$ckpt` — model filename (first checkpoint if omitted)

## MCP Server Tools

### comfy_status()
Check ComfyUI health: device info, VRAM, queue depths.
Useful: Call this first when any comfy tool fails unexpectedly.

### comfy_models()
List installed checkpoint files. Use the returned filenames as `ckpt` param.

### comfy_free_memory()
Force-unload all cached models. Use between heavy jobs when a previous job left memory pinned.

### list_workflows()
List available workflow templates and their required parameters.
**Required**: Call before `run_workflow` with a new template.

### run_workflow(name, params)
Submit a workflow template. Returns `{prompt_id}` for polling.

### get_job(prompt_id)
Poll a submitted job. Returns `{status, outputs}`.
Status: `success`, `error`, or `unknown_or_pending`.

### fetch_output(prompt_id)
Download all output images into `projects/<prompt_id>/`. Returns saved file paths.

### upload_image(path)
Upload a local image into ComfyUI's input store for img2img/ControlNet workflows.

## Best Practices

### Workflow Conversion (UI → API)
1. Export from ComfyUI web UI (Dev mode → "Export (API)")
2. Remove `_meta`, `api` wrapper — keep only numeric node IDs as top-level keys
3. Flatten subgraphs from `definitions.subgraphs[0]`
4. Remove frontend-only nodes (MarkdownNote, Primitive Reroute, etc.)
5. Replace literal values with `$token` strings
6. Save to `workflows/<name>.json`

### Token Design Rules
- Document every token in the workflow's notes
- `$seed` auto-randomizes — don't require it
- Don't expose step count via `$steps` for distilled models (schedule is encoded in sigma string)
- Don't expose `$cfg` for distilled models (must stay at 1.0)
- For multi-site values (e.g. fps), hardwire them rather than expose one token per site

### Memory Management
- Strix Halo iGPU has limited VRAM — call `comfy_free_memory()` between heavy jobs
- Models auto-unload after 1 hour of idle time (configurable via `COMFY_IDLE_UNLOAD_SECS`)
- ROCm HIP allocator can fail (~20MiB alloc with 107GB free) during SDXL load — relaunch ComfyUI if this recurs

### Error Handling
- Validation errors are surfaced verbatim in `run_workflow` response
- In-session MCP calls may say "Session not found" after daemon restart — use direct REST API `:8188` meanwhile
- Console logging: `start_comfyui_bg.bat` tees to `logs/comfyui_console.log`

## LTX 2.3 Video Model Details

### Distilled Checkpoint
- **Model**: `ltx-2.3-22b-distilled-1.1.safetensors`
- **Type**: All-in-one (diffusion + video VAE + audio VAE + vocoder + text projection)
- **Steps**: 8-step distilled schedule (ManualSigmas: "1.0, 0.99375, ..., 0.0")
- **CFG**: Hardwired to 1.0 (distilled models burn at cfg > 1)
- **FPS**: 24 (three sites: conditioning, latent, video)
- **Resolution**: Up to 960×544 recommended for Strix Halo

### Known Quirks
- **SaveVideo.codec serialization**: codec is a COMFY_DYNAMICCOMBO_V3 input. Ship as `["auto", {}]` with `"format": "mp4"`.
- **i2v aspect ratio**: ImageScale stretches non-matching inputs. Provide images close to 16:9.
- **Long first run**: 22B transformer on Strix Halo iGPU = model load + ROCm compile. Expect long initial generation.

## Workflow Templates Reference

### txt2img_example.json (6 nodes)
```
CheckpointLoaderSimple → CLIPTextEncode → KSampler → VAEDecode → SaveImage
```

### video_ltx23_t2v.json (24 nodes)
```
CheckpointLoaderSimple → LTXAVTextEncoderLoader → CLIPTextEncode → EmptyLTXVLatentVideo
→ LTXVImgToVideoInplace(bypass) → LTXVConcatAVLatent → SamplerCustomAdvanced
→ LTXVSeparateAVLatent → VAEDecodeTiled + LTXVAudioVAEDecode → CreateVideo → SaveVideo
```

### video_ltx23_i2v.json (25 nodes)
Same as t2v + LoadImage → ImageScale → LTXVPreprocess (LTXVImgToVideoInplace active)
