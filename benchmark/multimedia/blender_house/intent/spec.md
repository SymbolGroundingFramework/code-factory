# Minimal Blender House PNG

Build a tiny Blender component that renders one recognizable house image.

Invocation:

```
python -m housepng --house house.json --out DIR [--blender CMD]
```

`house.json`: `{"width": 30, "depth": 16, "wall_height": 3}`.

Requirements:

- Create a rectangular massing at x/y origin with the given width/depth and wall
  height.
- Create a gable roof with width `width * 1.1`, depth `depth * 1.1`, centered on
  the massing, ridge top at `wall_height + 4`.
- Camera must be outside all geometry, looking at the massing center
  `(width/2, depth/2, wall_height/2)`.
- Render one 640x360 PNG to `out/house.png`.
- Write `out/scene_audit.json` with object bounds, camera location, camera
  forward vector, target, and `house_visible`.
- Print `{"status":"ok","image":"..."}` and exit 0.
- Missing invalid house file, Blender failure, or missing PNG: nonzero with
  readable stderr.
- No MP4, animation, interiors, ComfyUI, or network. Standard library only.
