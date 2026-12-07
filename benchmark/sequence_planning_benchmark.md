# Sequence-Planning Benchmark Track

Extends SF-20H after H7–H12. H9–H12 already cover book sequencing, planning,
linear execution and recursive decomposition, so they are reused, not repeated.

New cases:

| Case | Capability |
|---|---|
| SP1 | Branching DAG execution with intermediate-result propagation |
| SP2 | Multi-step LLM workflow with bounded revision |
| SP3 | Failure-driven plan revision from test evidence |
| SP4 | Restart/resume with durable execution state |
| SP5 | Multi-tranche integration with regression preservation |

Rules: deterministic mock LLMs for behavior, independent acceptance executes
real artifacts, no general workflow engine, no weakened tests.

Status:
- SP1 branching DAG — **independent acceptance 2/2 PASS**; branching,
  intermediate results, relative paths, cycle/unknown-placeholder rejection.
- SP4 restart/resume — **PASS**, clean build, 2/2 acceptance; pause/resume,
  durable completed IDs, no duplicate append effects, corrupt state rejected.
- SP3 failure-driven revision — **PASS**, clean 2-tranche build, 2/2 acceptance;
  failed task replaced once, earlier effects preserved, dependents not run early,
  no-matching revision rejected.
- SP2 bounded multi-step LLM — **independent acceptance 3/3 PASS**; sequential
  calls, prior-result carryover, one 5xx retry, permanent 4xx fails, no partial
  output. Build red on internal retry-spy tests (test-layer).
- SP5 multi-tranche integration — **PASS**, clean build, 3/3 acceptance after
  correcting an invalid duplicate-path fixture and adding the deterministic
  `contract_checks.json` failure-output probe. The app emits the exact failure
  JSON, preserves earlier tranches, and stops later work.
- SP5b integration core — **PASS**, clean build, 1/1 acceptance; valid tranches
  apply in order, accumulated suite stays green, a failing tranche stops later
  work, earlier files are preserved. Exact failure JSON is out of scope here.
