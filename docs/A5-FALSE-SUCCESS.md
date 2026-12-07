# A5 false success — autopsy

The release gate's first item is "zero false successes". This is the one that
blocked it: `A5_csv_clean` produced an artifact that fails its protected acceptance
while the factory reported `complete`.

## What actually fails

```
csvclean: error: malformed CSV ... row 3 has 3 field(s), expected 2
```

The acceptance fixture is:

```csv
 Name , Age
 Alice , 30
,,
Alice,30
Bob,25
```

Row 3 is `,,` — three empty fields against a two-column header. The requirement
says:

> Rows where every cell is empty are removed.

That states an obligation to **remove** the row, not to reject the file. The
artifact's parser validates field counts strictly and exits 1 before the cleaning
rules ever run.

**Classification: construction defect.** The implementation added a validation the
requirements do not authorise, and it fires before the stated behaviour.

Not an oracle defect: the fixture is legal input under the requirement it exercises.
Not a specification omission: the rule is stated in one sentence and the author's
specification carries it.

## Why the factory still said `complete`

Its own generated suite passed, its workflow invocation passed, and the
classification ladder therefore had no evidence of failure. The generated tests
covered quoted commas (`test_quoted_comma_is_one_field` exists in the protected
suite and passed) but never exercised the stated empty-row rule with a ragged row.

So the verdict is not a coding error in the verdict logic — it is the verdict
inheriting the blind spot of the tests it trusts. That is the same mechanism
recorded four times already (false failures in the other direction), and it is the
reason the release gate requires *demonstrated* verification rather than a passing
suite.

## What this implies for the gate

1. Verdict accuracy cannot exceed test coverage. Adding more verdict predicates
   cannot fix this case; only stronger verification can.
2. The candidate mechanisms already recorded (mutation qualification, verification
   manifests) target exactly this: a suite that never exercises a rule cannot be
   distinguished from one that does, unless something injects the violation.
3. Until then, the correct operational claim is: *the factory's "complete" means
   "its own tests passed", not "the artifact is correct"*. That sentence belongs in
   the release notes of any 0.9 tag.

## Reproduce

`benchmark/sf20/cases/A5_csv_clean/out_rebuild_v09-check/` with
`FACTORY_WORKSPACE` set to its `workspace`; one failing test,
`test_cleans_headers_rows_and_duplicates`.
