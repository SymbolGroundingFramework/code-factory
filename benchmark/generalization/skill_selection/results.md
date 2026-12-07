# Skill Selector — Result

Factory-built upstream app.

## Acceptance

```text
build: failed T1 (3 generated tests red)
independent acceptance: 2/2 PASS
12 calls, $0.0230
```

Passes:

- relevant skill selected over irrelevant ones;
- output schema and reasons;
- empty directory succeeds with empty lists;
- missing directory fails with no output.

Generated tests fail on their own assumptions (case-insensitive count, reasons
ordering, non-SKILL.md discovery). That is a test-layer defect, not an acceptance
failure.

## Real run

```cmd
py -3.12 -m skillselect --assignment "blender house tour camera render" \
  --skills C:\temp\factory_knowledge\skills --out selection.json
```

Result:

- `blender-scene-construction` score 4: blender, camera, house, render;
- `comfyui-workflow-execution` score 2: blender, camera;
- no rejections.

Correct candidates, but scoring is naive word overlap. It cannot judge semantic
applicability, version compatibility, or skill quality.

## Application score

**good** — accepted, useful, clean behavior; generated tests red.

## Factory score

**partial** — app built and accepted; no new factory defect exposed beyond known
generated-test unreliability.

## Limits

- word-overlap threshold, not semantic ranking;
- no prerequisite/version checking;
- no execution;
- no qualification promotion.
