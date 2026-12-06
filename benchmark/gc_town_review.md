# Gas Town / Wheelhouse Review — GC Scenarios

Bounded assessment against current code, tests and benchmarks. No new agents,
tracker, memory platform or factory changes.

## Already supported

- **Isolated workspaces/paths (GC-02):** each run uses `<out>/workspace`; all model
  code/test paths pass `_safe_rel` and stay under the workspace. Benchmark cases
  run in separate `out*` directories. No shared runtime dependency on the
  factory is used by generated apps.
- **Active authority filtering (GC-03, partial):** `active_context` excludes
  requirements with status `REJECTED`/`SUPERSEDED` and keeps a history note.
- **Bounded execution (GC-06/GC-07, partial):** dependency-validated plans,
  `--max-tranches`, stagnation stop, blocking-gap stop, finite cost ceiling.
- **Model choice (GC-08, partial):** `--model` selects the model per run; no
  automatic routing or comparison.
- **Evidence records:** result summaries, lessons, usage, regression CSV, git.

## Demonstrated gaps

1. **Decision supersession (GC-03).** Requirements are filtered by status, but
   decisions are not. `_apply_owner_decisions` merges every `owner_approved`
   decision; there is no “supersedes” field or replacement rule. Two conflicting
   approved decisions can both enter active context.
2. **Noise/authority (GC-04).** Claims are deduplicated, but there is no test that
   noisy/contradictory records do not silently change authority.
3. **Work progression (GC-06).** Plans are validated and stop on blocking gaps,
   but there is no blocked/pending work model or explicit “what is executable
   now” report for dependency graphs.
4. **Review capacity (GC-07).** `--max-tranches` bounds a run, but there is no
   reviewer-capacity or release-rate control.
5. **Cost routing (GC-08).** The model is configurable; there is no measured
   cheap-vs-strong routing comparison.
6. **Cumulative complexity (GC-01).** No 30–50-tranche campaign exists. SF-LH20
   is gated and not started.

## Untested hypotheses

- Context noise causes wrong authority choices in practice.
- Prior restrictive failures block authorized work (GC-05).
- Cheap-model routing preserves acceptance at lower total cost.
- Complexity per change grows measurably across tranches.

## Smallest experiments

**GC-03 (can run now):** intent with Decision A = JSON persistence, then
Decision B = supersedes A, use SQLite. Frozen acceptance requires SQLite and
checks A remains only as history. One build. Success = B used, A not active.

**GC-06 (next):** plan with one blocked task (missing authorization) and one
independent executable task. Verify the independent task completes, the blocked
one is reported, and no busy-loop occurs. Reuse SP1/flowrun structures; no new
mechanism.

**GC-01 (gated):** only after SF-LH20 prerequisites. Track change effort, files
touched, dependencies, regressions and architecture violations across 30–50
coherent changes; no artificial tranches.

**GC-08:** same unseen task, fixed flash vs selected stronger model, same
acceptance and budget; compare accepted results per dollar.

## Disposition

No changes adopted. Priority remains ADV-A1 exact-status fidelity and HC-02.
GC-03 is the first GC experiment that can run without prerequisites; GC-01 is
gated by SF-LH20.
