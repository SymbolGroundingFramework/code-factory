# SF-20 Campaign A Results

Baseline frozen before testing: `frozen_baseline.json`.
Factory defects found during Campaign A were fixed; affected builds were rerun
under `baseline_after_campaign_a_fixes.json` (plus inline-schema extraction).
Acceptance suites were authored before builds and kept outside `out/workspace`.

## Final results

| Case | Build | Independent acceptance | Conformance | Repairs | Calls | Cost USD |
|---|---|---|---|---|---|---|
| A1 Hello CLI | complete | 3/3 PASS | 100% | 3 | 12 | 0.015710 |
| A2 Markdown→HTML | complete | 3/3 PASS | 100% | 0 | 15 | 0.023771 |
| A3 Markdown→PDF | complete (out3) | 2/2 PASS | 100% | 0 | 13 | 0.013660 |
| A4 PDF→DOCX | complete (out2) | 2/2 PASS | 100% | 1 | 14 | 0.026407 |
| A5 CSV cleaning | complete (out3) | 3/3 PASS | 100% | 0 | 12 | 0.016285 |

Final-round spend: **$0.096**.
**5 of 5 applications pass independent acceptance; 5 of 5 builds complete cleanly.**

## Defects fixed during the campaign

1. Fixture extension allowlist rejected valid `.pdf` workflow data.
2. Aborted runs lost model spend; usage is now written per call.
3. Generated test syntax was not validated; invalid tests are now rejected by AST parse.
4. Failure classification did not distinguish test defects from code defects.
5. Tests used naive structured-format substring counts and subset JSON checks.
6. Inline backtick JSON schemas were not extracted from intent, allowing the
   A5 summary schema to drift from `rows_in/rows_out/removed`.

## A5 result

After inline-schema extraction, A5 built in three tranches with zero repairs and
passed all three independent acceptance tests. Actual output:

```text
{"rows_in": 5, "rows_out": 2, "removed": 3}
```

## Evidence

- Initial: `cases/A1_hello/out`, `A2_md_html/out`, `A3_md_pdf/out`,
  `A4_pdf_docx/out`, `A5_csv_clean/out`
- Final: `A3_md_pdf/out3`, `A4_pdf_docx/out2`, `A5_csv_clean/out3`
- Independent suites under each `acceptance/`
- `frozen_baseline.json`, `baseline_after_campaign_a_fixes.json`
- `results.csv`

## Campaign B (in progress)

| Case | Build | Independent acceptance | Conformance | Calls | Cost USD |
|---|---|---|---|---|---|
| B1 Folder inventory | failed (own test defects) | 2/2 PASS | 100% | 9 | 0.010539 |
| B2 Expense tracker | complete (out2) | 2/2 PASS | 100% | 14 | 0.018944 |
| B3 Task REST API | complete (out3) | 2/2 PASS | 100% | 17 | 0.029590 |

Campaign B spend so far: **$0.0398**.

- **B1:** independent acceptance passes; factory tests expected 10 bytes instead of 15 and asserted a path order. Test defects, not implementation.
- **B2:** clean 4-tranche build after rejecting generated tests that imported conftest as a module.
- **B3:** initial workflow launched a blocking server on forbidden port 8765, so T2 CRUD never ran. After requiring self-terminating service workflows, out3 completed 3 tranches and passed 2/2 independent acceptance.
- **B4/B5:** not attempted. A responsive website and desktop GUI require a browser/GUI harness that does not exist in this environment. This is a material blocker, not a pass.

## A5 contract fidelity

Closed for the demonstrated case: inline backtick JSON schema extraction preserves exact keys; A5 now passes 3/3 independent acceptance.
