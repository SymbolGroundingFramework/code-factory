# SF-20 Benchmark

Twenty progressively harder application builds used to measure the factory.

- Baseline: `frozen_baseline.json`
- Cases: `cases/<id>/intent` (given to the factory) and `cases/<id>/acceptance` (independent).
- Factory output: `cases/<id>/out`
- Results: `results.csv`, `results.md`

Rules:

1. Acceptance tests are authored before the build and are never given to the factory.
2. The factory only sees `intent/`.
3. Acceptance runs against `out/workspace` through the public CLI.
4. Failures are preserved; tests are not weakened.
5. One run per case for this campaign; reliability repeats are future work.

Run a case:

```text
py -3.12 -m code_factory build --intent cases/<id>/intent --out cases/<id>/out --max-repairs 2 --max-cost-usd 5
```

Then, from `cases/<id>/out`:

```text
set FACTORY_WORKSPACE=<abs>\workspace
set PYTHONPATH=<abs>\workspace
py -3.12 -m pytest -q ..\acceptance
```

Campaign A: A1 Hello CLI, A2 Markdown→HTML, A3 Markdown→PDF, A4 PDF→DOCX, A5 CSV cleaning.
