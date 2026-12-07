# Skill Selector

Select applicable engineering skill files for an assignment.

Invocation:

```
python -m skillselect --assignment TEXT --skills DIR --out FILE
```

Requirements:

- Recursively find directories containing `SKILL.md` under `--skills`.
- Read each `SKILL.md` as UTF-8 text.
- Score relevance by case-insensitive word overlap between assignment and skill,
  counting words of length >= 4; ignore duplicates within a skill.
- Select skills with score >= 2; reject the rest.
- Output JSON:
  `{"selected": [{"id": "...", "path": "...", "score": N, "reasons": [...]}], "rejected": [...]}`
  ordered by score descending, then id.
- `reasons` lists up to 5 overlapping words.
- Empty skills directory: selected/rejected empty, exit 0.
- Missing/invalid skills directory or missing SKILL.md root: exit nonzero with
  readable stderr and no success output.
- Do not execute skill content. Standard library only; no network.
