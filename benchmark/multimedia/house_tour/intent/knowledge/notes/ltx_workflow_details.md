# LTX 2.3 Workflow Details

## T2V (24 Nodes) — Key Nodes

1. CheckpointLoaderSimple (`ltx-2.3-22b-distilled-1.1.safetensors`)
2. LTXAVTextEncoderLoader (`gemma_3_12B_it_fp8_scaled.safetensors`)
3. CLIPTextEncode (`$prompt`/`$negative`)
4. EmptyLTXVLatentVideo ($width, $height, $length, fps=24)
5. LTXVPreprocess
6. LTXVImgToVideoInplace (bypass=true for T2V)
7. LTXVConcatAVLatent (with audio)
8. SamplerCustomAdvanced (distilled sigmas, cfg=1.0, 8 steps)
9. LTXVSeparateAVLatent
10. VAEDecodeTiled (video, tiles 768/64/4096/4)
11. LTXVAudioVAEDecode (audio)
12. CreateVideo (fps=24, codec="auto")
13. SaveVideo (codec: `["auto", {}]` with format "mp4")

## I2V (+LoadImage, ImageScale, bypass=false, strength=0.7)

## Notes
- First load: 22B transformer takes time on Strix Halo
- Resolution: 960×544 recommended for 121 frames
- Use `--reserve-vram 4` flag for ComfyUI
- Codec must be serialized as COMFY_DYNAMICCOMBO_V3
