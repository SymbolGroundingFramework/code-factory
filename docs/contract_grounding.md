# Contract grounding

How the factory keeps exact identifiers from being lost between intent and code,
and what it still cannot do.

## The defect this fixes

Synthesis stages summarise. Summarising is what a language model does when asked
for a "technical specification" from a pile of claims, and it silently drops the
parts that carry no meaning in prose but carry all the meaning in code:

- module and package names
- CLI subcommand names
- flag names
- output filenames
- stable error codes that tests assert on

Observed on a real assignment (a CLI that renders shots and assembles a film):
the technical spec stated that `validate`, `plan`, `check` and `assemble` were
**"OPEN — not present in the supplied claims"**, although all four were written
explicitly in the intent and appeared 6–7 times each in the active context. The
code generator then invented a single `run` command that also assembled, while
the test generator wrote tests expecting `run` not to assemble. Code and tests
disagreed, the repair loop re-rolled the code twice, and the tranche failed.
A second build failed the same way.

Root cause: the technical stage received only summarised claims, never the exact
identifiers. The specification was therefore *correct about what it was given*
and wrong about the source.

## The mechanism

Three parts, all generic:

1. **Extraction** — `contract_literals(intent_dir)` walks prose intent
   (`.md`/`.txt` only; JSON there is configuration, not requirements), skips
   `knowledge/` and `skills/`, and collects:
   - backticked tokens (`shot.json`), and identifier-shaped words inside
     backticked commands (`py -3.12 -m house_movie validate` → `house_movie`)
   - flags (`--allow-gaps`)
   - filenames (`gates.json`)
   - stable codes (`INTERIOR_CONTIGUOUS`)

2. **Grounding** — the technical stage receives that list appended to its active
   context with an explicit instruction: *these ARE present; do not mark them
   OPEN, unstated or unspecified*. This prevents the false-absence conclusion at
   source instead of repairing it afterwards.

3. **Bounded repair** — after generation, any literal missing from the spec
   triggers exactly one repair call naming the missing identifiers. It cannot
   add requirements the intent did not contain; it can only re-instate names the
   spec was already obliged to carry.

## Verification

- `test_contract_literals_collects_exact_identifiers`
- `test_contract_literals_ignores_knowledge_and_skills`
- `test_missing_literals_is_case_sensitive_and_order_stable`

Measured effect: a spec that omitted 14 identifiers was repaired to contain all
of them; a later run, with grounding active, produced a spec naming `validate`
8×, `assemble` 8×, `plan` 2×, `check` 2× with no "not present" claims at all.

## Companion hardening (same failure family)

Models also wrap file bodies in markdown fences, and were sometimes emitting
files with syntax errors that were written to disk and only surfaced at pytest:

- `_strip_code_fence()` removes a surrounding fence before validation, and the
  stripped content is what gets written.
- Both `_code_valid` and `_tests_valid` now `ast.parse` every `.py` file and
  report the **path and line**, so a retry prompt is actionable instead of
  saying "invalid syntax".

## What this does not fix

Grounding guarantees the spec *mentions* the identifiers. It does not guarantee
the code and the tests agree about their *semantics*. When they disagree, the
repair loop still has no way to prefer one reading — it simply re-generates.
Detecting "generated tests and generated code contradict each other on a
command's behaviour" is the next mechanism this work points at.
