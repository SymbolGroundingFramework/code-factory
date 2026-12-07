# Diagnosis — out11 `IndexError`

## Traceback

```text
File ".../housetour/scene.py", line 223, in render_scene_source
  return _SCENE_TEMPLATE.format(frame_end=frame_end, used_photos=list(used_photos))
IndexError: Replacement index 0 out of range for positional args tuple
```

## Root cause

The generated source has:

```python
settings = type("ImageSettings", (), {})()
```

inside `_SCENE_TEMPLATE`. The `{}` is an unescaped format placeholder, so
`.format(...)` treats it as positional field 0. This is an ordinary generated
application defect, not a Blender defect.

## Why the factory did not repair it

The complete traceback did **not** reach bounded repair:

1. Generated tests failed on scene-structure assertions; they did not execute
   the failing CLI path.
2. The test output used for repair contained assertion failures, not the
   `IndexError`.
3. The contract check that would execute the CLI was tagged `T2`; T1 failed
   first, so the check never ran.

## Reusable defect

Application-runtime exceptions from contract probes are not guaranteed to reach
repair before unrelated test failures. The factory needs to:

- run the earliest executable contract probe before deciding test-only repair;
- include full stdout/stderr traceback in the repair diagnostic;
- prioritize a runtime exception over structural test assertions;
- classify `contract_repair_ineffective` when a repair attempt does not change
  the failing artifact.

## Current state after moving the contract to T1

out13 exercised the CLI path. The `IndexError` was gone, but the report still used
non-spec headings. The contract detected the exact missing strings; one bounded
repair did not fix them.

So:

- runtime routing improved by moving the contract earlier;
- repair effectiveness for exact content is still the blocker;
- no real Blender/ComfyUI execution was involved.
