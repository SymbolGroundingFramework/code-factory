# Benchmarks

Definitions and independent acceptance for the factory. Generated `out*/`
directories are intentionally excluded.

## Index

| File | Purpose |
|---|---|
| `sf50_benchmark.md` | Broad small/medium application curriculum |
| `sf20h_benchmark.md` | LLM-enabled and coding-harness applications |
| `sf_hc24_benchmark.md` | Coding-harness mechanisms (24 cases) |
| `sf_adv24_benchmark.md` | Exact contracts, architecture, recovery, brownfield |
| `sequence_planning_benchmark.md` | Branching DAG, revision, LLM flow, resume |
| `sf_lh20_benchmark.md` | Long-horizon backlog (gated) |
| `bootstrapper_benchmark/` | Frozen minimal LLM bootstrapper benchmark |
| `reverse_spec_experiment.md` | Gated reverse-spec reference experiment |
| `dark_factory_review.md` | Bounded lessons review |
| `gc_town_review.md` | Gas Town GC scenarios |
| `zazen_review.md` | ZazenCodes five-concern review |
| `maintainability_review.md` | MQ maintainability review |

## Case layout

```text
cases/<ID>/
  intent/       specification given to the factory
  acceptance/   independent tests, authored before the build
  out*/         generated outputs (not committed)
```

Run a case:

```cmd
py -3.12 -m code_factory build --intent benchmark\...\intent --out benchmark\...\out
```

Then run its acceptance with `PYTHONPATH` and `FACTORY_WORKSPACE` pointing at
`out\workspace` (see each case).

## Regression

```cmd
py -3.12 benchmark\regression.py
```

Writes `regression_results.csv`. Independent acceptance is the gate, not
generated test counts.
