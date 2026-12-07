# Skill Selector — Generated-Test Failure Classification

Protected acceptance: **2/2 PASS**. Build remains red; not release-ready.

## 1. `test_score_skill_is_case_insensitive`

```text
assert score == 4  -> got 3
```

The test's own `_words()` helper excludes tokens shorter than 4 characters, so
`cli` cannot count. The spec also says words of length >= 4. Expected score is 3.

**Classification: test defect.** Generated test contradicts its own helper/spec.

## 2. `test_cli_reasons_are_overlapping_words`

```text
assert entry["score"] == 4 -> got 3
```

Same root cause: `cli` is length 3 and must not count.

**Classification: test defect**, duplicate of the scoring error.

## 3. `test_discover_skills_ignores_non_skill_md_files`

```text
assert found[0]["text"] == "real skill"
got "lowercase not matched"
```

The spec says a skill directory contains `SKILL.md` (exact name). The app treats
`skill.md` case-insensitively and selects the lowercase file.

**Classification: implementation/spec drift, minor.** Fix by exact-case
`SKILL.md` matching or by an owner decision making case-insensitivity explicit.

## Factory disposition

- No reusable factory defect is proven by failures 1 and 2; they are generated
  test errors already covered by test-generation quality.
- Failure 3 is an application-level contract drift.
- Protected acceptance remains authoritative.

## Adversarial applicability gaps

Not yet covered by acceptance:

- keyword-stuffed irrelevant skills;
- relevant skills using alternative terminology;
- missing prerequisites;
- version-incompatible skills;
- domain descriptions with no executable procedure.

Current selector scores vocabulary overlap only. It does **not** establish
executable applicability. Do not integrate it into the factory as an authority
until those cases are added and tested.
