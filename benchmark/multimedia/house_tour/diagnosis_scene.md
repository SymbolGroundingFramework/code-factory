# Scene Diagnosis — One-Frame Milestone

## Evidence from the generated `.blend`

Objects (out39, representative):

```text
Plane       bounds [-100,-100,0] .. [100,100,0]
Massing     bounds [-15,-8,0.75] .. [15,8,2.25]
GableRoof   bounds [-63.6,-63.6,3.0] .. [63.6,63.6,4.5]   <-- oversized
Carport     bounds [36,-4.8,0.45] .. [48,4.8,1.35]
FrontPorch  bounds [-7.5,-20.8,0.075] .. [7.5,-17.6,0.225]
Shed        bounds [-46.5,20,0.375] .. [-37.5,24.8,1.125]
```

Camera:

```text
location [-102, 0, 21]
rotation [1.3678, 0, -1.5708]
lens 50
clip 0.1..1000
```

Render:

```text
engine BLENDER_WORKBENCH
640x360, 24 fps, frame 1..576
```

## Findings

1. The original “gable roof” was a cone with bounds ±63.6 × ±63.6, far
   larger than the 30×16 massing. It filled the frame.
2. Replacing it with a gable prism fixed the cone shape but the camera still saw
   mostly roof/blank surface.
3. Lowering camera elevation from 0.35× to 0.12× made the image worse: a uniform
   gray frame.
4. First and middle frames are byte-identical in out39/out41, so camera motion is
   not being expressed in the render.
5. No `tour.mp4` is produced by out39/out40/out41; the app exits before encoding.

## One-frame output

`C:\temp\blender_one_frame.png` (from out39 `.blend`) is 640×360, ~182 KB,
but visually near-uniform gray. SHA-256 matches the acceptance sample.

## Conclusion

The failure is now **scene composition and camera animation**, not file paths,
PNG emission, or Blender image output. The app can emit frames; it cannot yet
compose a recognizable house view or encode video.

The next change must address:

- roof/geometry scale relative to the massing;
- camera location/target relative to actual object bounds;
- camera keyframes actually changing between rendered frames;
- MP4 encoding.

No further blind rebuild until these are specified as measurable scene checks.

## out42 correction

The lower camera and gable rule produced a visible house mass/roof:

- frame 1: 252 colors, luminance stddev 28.8;
- frame 1 and frame 300 differ;
- scene_audit.json exists;
- massing 30x16; roof 63x33.6 (still ~2x overhang);
- MP4 still missing;
- report headings still fail;
- generated tests red.

This is the first visually non-blank, moving house frame. It is not yet a correct architectural model: the roof overhang violates the footprint contract and walls are mostly hidden.

