# Minimal Blender House — Result

## Build

```text
factory build: T1 failed
generated tests: red
real Blender: not reached successfully
```

## Real failure

```text
AttributeError: module 'housepng.render' has no attribute 'RenderError'
```

The generated app references an exception class it never defines. This is a
basic generated-code self-consistency defect, not a Blender API problem.

## Acceptance

```text
real PNG/geometry acceptance: FAIL (app exits before PNG)
```

No `house.png` or `scene_audit.json` was produced.

## Factory finding

The factory generated an app with an undefined symbol and did not repair it
within two attempts. Generated tests were red. This is the same class of
reliability problem seen earlier, now on a much smaller application.

## Next

Do not add Blender features. The minimal baseline requires:

1. generated-code symbol consistency (no undefined names);
2. valid test tranche;
3. then one PNG and geometry audit.

## out2 retry

- self-consistency gate active; 51 generated tests pass;
- workflow exit 3;
- real acceptance timed out at 180 s;
- no PNG produced.
- This is an app runtime/hang defect; the gate did not reproduce RenderError.

