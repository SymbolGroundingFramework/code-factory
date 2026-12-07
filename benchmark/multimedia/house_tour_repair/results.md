# Narrow Roof Repair — Result

Brownfield increment seeded from `out42/workspace`.

## Build

```text
status: T1 failed
protected acceptance: not run
real render: reached; MP4 missing
```

## Scene audit after repair

```text
massing: [-15,-8] .. [15,8]      = 30 x 16
roof:    [-31.5,-16.8] .. [31.5,16.8] = 63 x 33.6
ridge:   7.0
camera:  [102, 0, 7.2], preserved
forward: [-0.998, 0, -0.056]
```

Roof is still **2.1×** the footprint, not 1.1×. The narrow repair did not obey
the geometry contract.

## What was preserved

- camera location/aim;
- CLI and render path;
- scene audit.

## What regressed/failed

- roof bounds remain wrong;
- no MP4;
- generated tests red.

## Finding

The factory can preserve unrelated behavior during a narrow repair, but it did
not correct the target geometry. The roof math appears to apply the 1.1 factor
to the half-width and then double it: `2 * (width/2 * 1.1) = 1.1 * width` should
be 33, but observed 63 = 2.1 * width. The implementation does not compute the
intended relationship reliably.

This is an application geometry/math defect, not a Blender API defect.
