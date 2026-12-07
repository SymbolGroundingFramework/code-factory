# NOTES — LTX 2.3 template conversion (UI → API $token format)

Date: 2026-08-25 · Author: ox-alpha (delegated session)
Deliverables: `workflows\video_ltx23_t2v.json` (24 nodes), `workflows\video_ltx23_i2v.json` (25 nodes)

## Sources

- T2V: `comfy_workflows_documentation\knowledge_base\workflows\templates\video_ltx2_3_t2v.json`
  (mirror at `C:\AI_Movies\comfy_workflows\data\raw\templates\` verified byte-identical by SHA256)
- I2V: same locations, `video_ltx2_3_i2v.json` (mirrors identical too)
- Both sources are UI format v0.4 whose entire logic lives in ONE subgraph
  (`definitions.subgraphs[0]`; pseudo-nodes `-10`/`-20` are subgraph IO). Conversion =
  flatten subgraph → flat `{id: {class_type, inputs}}` API graph, then simplify.
- Target convention per `workflows\txt2img_example.json`. Token substitution semantics
  read from `mcp\comfy_server.py::_substitute`: unknown tokens raise; `$seed`
  auto-randomizes; server defaults exist only for negative/width/height/steps/cfg.

## Tokens exposed

| Template | Tokens |
|---|---|
| t2v | `$prompt`, `$negative`, `$width`, `$height`, `$length` (frame count), `$seed`, `$prefix` |
| i2v | same + `$image` (LoadImage filename — use mcp upload_image first) |

Deliberately NOT tokenized:
- **No `$steps`** — the official graph has no steps widget; step count is encoded in a
  ManualSigmas schedule string ("1.0, 0.99375, …, 0.0" = 8 steps, the distilled-model
  schedule). Editing sigma count = editing steps.
- **No `$cfg`** — CFGGuider.cfg is hardwired to **1.0**. This is mandatory for the
  distilled checkpoint (distilled models burn at cfg>1); exposing it would let the MCP
  server's generic default cfg=7.0 silently wreck runs. Edit node "19" to change.
- **fps hardwired 24** (three places: LTXVConditioning.frame_rate, LTXVEmptyLatentAudio.frame_rate,
  CreateVideo.fps) instead of a `$fps` token so callers can't partially miss one of the
  three sites. Official source used 25.
- Model filenames are literal (exact machine files below).

## Loader adaptation (official file → this machine)

| Official widget | Ours | Note |
|---|---|---|
| CheckpointLoaderSimple `ltx-2.3-22b-dev-fp8.safetensors` | `ltx-2.3-22b-distilled-1.1.safetensors` | File lives in `C:\AI\models\diffusion\`, but ComfyUI exposes it in the CHECKPOINTS combo (confirmed via /object_info), so CheckpointLoaderSimple is kept exactly like the official graph. Header scan of the safetensors confirms it's an all-in-one bundle: `model.diffusion_model`, video `vae.*`, `audio_vae.*`, `vocoder.*`, `text_embedding_projection.*` |
| LoraLoaderModelOnly distill LoRA `ltx_2.3_22b_distilled_1.1_lora_dynamic_fro09_avg_rank_111_bf16.safetensors` @0.5 | `ltx-2.3-22b-distilled-lora-384-1.1.safetensors` @0.5 | Closest available (only LTX LoRA on disk). Base+LoRA pairing differs from official dev+dynamic-distill combo — see risks |
| LTXAVTextEncoderLoader `gemma_3_12B_it_fp4_mixed.safetensors` + ckpt for projection | text_encoder=`gemma_3_12B_it_fp8_scaled.safetensors`, ckpt_name=`ltx-2.3-22b-distilled-1.1.safetensors` (projection extracted from ckpt; header shows `text_embedding_projection.video/audio_aggregate_embed` present), device=default | The standalone `ltx-2.3_text_projection_bf16.safetensors` in text_encoders is NOT needed by this node version |
| VAE from checkpoint output | dedicated VAELoader `LTX23_video_vae_bf16.safetensors` | Explicit bf16 VAE from our inventory; equivalent to official's checkpoint-VAE reroute |
| LTXVAudioVAELoader kept as-is | `ckpt_name=ltx-2.3-22b-distilled-1.1.safetensors` (audio VAE extracted from checkpoint, official wiring) | Alternative validated-but-unused: plain VAELoader with `LTX23_audio_vae_bf16.safetensors` |

## Dropped branches (with reasons)

1. **Second-stage refine pass** (latent upsample ×2 → re-condition → second SamplerCustomAdvanced):
   RandomNoise#2, KSamplerSelect#2, ManualSigmas#2 ("0.85, 0.725, 0.4219, 0.0"), CFGGuider#2,
   LTXVCropGuides, LTXVLatentUpsampler, LatentUpscaleModelLoader, LTXVImgToVideoInplace#2,
   extra LTXVConcatAVLatent/LTXVSeparateAVLatent. Reason: single-pass requirement. The
   spatial upscaler file EXISTS on disk, so this branch can be re-added later for a
   hi-res two-pass variant. Because it is dropped, EmptyLTXVLatentVideo now samples at
   FULL target resolution directly (official sampled at width/2×height/2 then upscaled).
2. **Prompt-enhance branch**: TextGenerateLTX2Prompt, ComfySwitchNode, PreviewAny,
   LoraLoader(gemma enhancer). Reason: needs `gemma-3-12b-it-abliterated_lora_rank64_bf16.safetensors`
   which is NOT on disk (verified against loras combo), and it is a UX convenience, not
   required for generation. `$prompt` goes straight into CLIPTextEncode.
3. **ResizeImageMaskNode + ResizeImagesByLongerEdge**: ResizeImageMaskNode uses
   COMFY_DYNAMICCOMBO_V3 / COMFY_MATCHTYPE_V3 inputs whose API serialization is not
   reliably documented — replaced rather than shipped broken.
   - t2v: image path reduced to EmptyImage($width,$height,black) → LTXVPreprocess →
     LTXVImgToVideoInplace(bypass=true). The image is inert in t2v mode (official ran it
     with "Switch to Text to Video?" = true) but the conditioning slot must stay fed;
     keeping it preserves official wiring minus the resizers.
   - i2v: LoadImage($image) → ImageScale(lanczos, $width×$height, crop=center) →
     LTXVPreprocess → LTXVImgToVideoInplace(bypass=false, strength 0.7).
4. **Frontend-only nodes** (cannot exist in API graphs): MarkdownNote, PrimitiveInt×5,
   PrimitiveBoolean×2, PrimitiveStringMultiline, Reroute, ComfyMathExpression×4.
   Their math was folded into literals: length=$length (=duration*fps+1 pattern, 121),
   frame_rate=24 everywhere, seed=$seed.

## Kept intact from official (ground-truth wiring)

Joint audio-video generation: EmptyLTXVLatentVideo → LTXVImgToVideoInplace →
LTXVConcatAVLatent( + LTXVEmptyLatentAudio ) → SamplerCustomAdvanced(distilled sigmas,
CFGGuider cfg 1, euler, RandomNoise) → LTXVSeparateAVLatent → VAEDecodeTiled(video,
tiles 768/64/4096/4) + LTXVAudioVAEDecode(audio) → CreateVideo(fps 24) → SaveVideo.

## Validation performed

- Every class_type GET-checked against live `/object_info` (all 200).
- Every input slot name checked against object_info required+optional schemas.
- Every link reference checked: target node exists, output index in range.
- All required inputs covered; PowerShell `ConvertFrom-Json` parse OK; top-level keys are
  bare numeric node ids only (no _meta/api wrapper).
- **2026-09-16: LIVE-RUN VALIDATED.** Two runs: (1) failed ONLY at SaveVideo
  (DynamicCombo codec shape) after full 43GB load + gemma encode + 22B sampling
  + AV decode (~7.5 min); (2) after the `"codec": "auto"` fix, SUCCESS in
  ~2.5 min warm-cache → `output\ltx23\glean_proof_00001_.mp4` (960×544,
  h264+aac, 5.04s, 121 frames). Aesthetic did NOT hold the style lock (RGB
  primaries instead of orange/white/gray; zero legible on-screen text; ghost
  duplication) — see LESSONS 2026-09-16: reserve LTX for non-locked b-roll.

## Open risks

1. **SaveVideo.codec serialization — RESOLVED 2026-09-16 (first live run).**
   The `"codec": ["auto", {}]` DynamicCombo shape passed /prompt validation but
   failed at EXECUTION: `SaveVideo.execute() missing 1 required positional
   argument: 'codec'` (node 24). Fix shipped in both templates: plain
   `"codec": "auto"`. Everything before node 24 (43GB load, gemma encode,
   22B sampling, AV decode) completed in ~7.5 min on the iGPU.
2. **Distilled base + distilled-lora-384 pairing — RESOLVED 2026-09-16: the LoRA was the poison.**
   First successful render (strength 0.5): user verdict "very highly distorted" video,
   "obnoxious" audio — ghost-duplicated wheels, RGB primaries, no text. LoRA-off run
   (`strength_model: 0.0`, `video_ltx23_t2v_nolora.json`): SAME prompt produced a clean,
   palette-locked clip (orange/white on pure black) with LEGIBLE on-screen text (GLEAN).
   Root cause: audio+video latents are CONCATENATED and sampled jointly — the bad LoRA
   pairing corrupted both domains at once. Both canonical templates now pin strength 0.0.
   The LoRA stays banned until separately re-validated. Audio: USER-CONFIRMED FIXED
   ("AUDIO perfect. video perfect!") — joint-latent theory validated; no video-only
   variant needed. Full KB: `video_knowledge\INDEX.md`.
3. **i2v aspect ratio**: ImageScale stretches non-matching-AR inputs to $width×$height.
   Supply images already close to 16:9 (~960×544) or accept distortion. (Official used a
   center-fit resize node we dropped for serialization-safety reasons.)
4. **First live run cost**: 22B transformer, 960×544×121, 8 steps, Strix Halo iGPU —
   expect a long first run (model load + ROCm compile). Keep --reserve-vram 4 launch
   flag; GPU-lock rule applies (no concurrent Blender renders).
