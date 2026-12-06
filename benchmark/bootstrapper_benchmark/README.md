# Bootstrapper Benchmark — Execution Protocol

Frozen specification: `SPEC.md`. Frozen verifier: `acceptance/`.

## Status

Not run. Gated after SP5 and current SP2/SP3 priorities. Do not start a parallel
factory project.

## Procedure

1. Build with the factory and a fresh `out` directory; do not supply a plan.
2. Set `BOOTSTRAP_WORKSPACE` to the delivered workspace.
3. Run `acceptance/` with deterministic mock (default).
4. Optionally run one live test with `MINIBOOT_LIVE=1` and real
   `OPENROUTER_API_KEY`; report separately.
5. Record: acceptance passed/total, build status, repairs, calls, cost, owner
   interventions, and whether the spec/verifier stayed untouched.

## Budget

One mock build per attempt; at most one live build. Acceptance unchanged after
seeing output.

## Success

Working bootstrapper, 4/4 mock tests plus optional live pass, no manual Git/PR,
no spec edits.

## Failure

Accurate report of unmet requirements and blockers, not indefinite retries.
