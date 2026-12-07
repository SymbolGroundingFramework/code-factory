# MQ-04 — Test Sensitivity Results

Known-defective baselines were run against their frozen protected acceptance.

| Baseline | Known defect | Result |
|---|---|---|
| ADV-A1 out5 | `POST /orders` returns 200 instead of required 201 | **FAIL detected**: 1 failed, 1 passed |
| SP5 out5 | regression path omits required failure JSON | **FAIL detected**: 1 failed, 2 passed |
| SP4 out3 | none (correct baseline) | 2/2 pass |

## Conclusion

For these two defects, the protected suites detect the defect against the live
baseline, not only after repair. This is real sensitivity evidence for those
contracts.

Not established:

- sensitivity for every benchmark suite;
- mutation coverage for requirements not represented by a failing test;
- third-party review. These suites are self-authored by DSH, not independently
  audited.
