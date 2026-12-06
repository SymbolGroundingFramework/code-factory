# SF-50: Progressive Software Factory Capability Benchmark

Separate from the factory specification. This file defines **what is evaluated**;
the factory spec defines **how the factory works**.

## Purpose

Use progressively harder, independently evaluated application builds to improve
the factory itself. The unit of progress is a verified capability, not a completed
row in a table.

## Constraints

1. Freeze each case's functional specification and independent acceptance suite
   before the build. The factory never sees or edits them.
2. Keep acceptance outside `out/workspace`.
3. Distinguish an application repair from a reusable factory repair. A factory
   change must be tested against prior cases and at least one unseen case.
4. Preserve failed results. Never weaken acceptance or rewrite requirements to
   make a build pass.
5. Advance levels only on demonstrated pass rates, not calendar or case count.
6. Keep hidden variations for generalization checks; do not train on the exact
   acceptance fixtures.
7. Compare with a direct coding-agent baseline on selected cases where practical.

## Metrics per case

| Metric | Definition |
|---|---|
| Independent acceptance | passed / total |
| Contract fidelity | exact schemas, commands, required/optional semantics preserved |
| Build status | complete / failed / blocked |
| Repairs | repair cycles used |
| Stagnation | repair stopped for no new evidence |
| Cost | reported API spend |
| Time | wall-clock build time |
| Owner interventions | questions, approvals, manual edits |
| Regression | prior cases still pass after factory changes |
| Unseen-task result | fresh variation not used during the fix |

## Curriculum

### Level 1 — Fundamental construction

| # | Case | Primary challenge | Status |
|---|---|---|---|
| 1 | Hello World CLI | executable delivery | **PASS** (A1) |
| 2 | Unit conversion CLI | exact formulas, argument validation | **PASS** (C1) |
| 3 | Text statistics utility | deterministic text processing | **PASS** (C3, out2) |
| 4 | Markdown → HTML | escaping, formatting | **PASS** (A2) |
| 5 | CSV cleaner | exact schema, malformed data | **PASS** (A5) |
| 6 | JSON validator/formatter | contract fidelity | **PASS** (C2) |
| 7 | Folder inventory | filesystem traversal | **PASS** acceptance, build failed on test defects (B1) |
| 8 | Duplicate file finder | hashing, safe handling | **PASS** acceptance (C4); build failed on generated-test scope/path defects |
| 9 | Markdown → PDF | rendering, pagination | **PASS** (A3) |
| 10 | PDF → DOCX | extraction, fidelity | **PASS** (A4) |

Promotion target: 8/10 independently accepted, no more than one material
contract regression, before Level 2.

### Level 2 — Persistent applications and APIs

| # | Case | Primary challenge |
|---|---|---|
| 11 | SQLite expense tracker | transactions, CRUD, reports |
| 12 | Contact manager | search, updates, validation |
| 13 | Task manager CLI | state transitions, persistence |
| 14 | Bulk file renamer | preview, collisions, safe mutations |
| 15 | Log analyzer | streaming, large files |
| 16 | REST API | HTTP contracts, validation |
| 17 | File backup/restore | recovery, integrity |
| 18 | Document indexing/search | incremental updates |
| 19 | ETL pipeline | transformations, error handling |
| 20 | Scheduled job processor | retry, idempotency |

Current: B2 expense tracker **PASS** (JSON storage, not SQLite); B3 REST API
**PASS** (out3) after requiring self-terminating service workflows; D1 contact
manager **PASS** with SQLite CRUD, search and validation; D2 task manager
**PASS** (out8) after a structural fix: indented continuation lines are captured
and CLI commands carry binding stdout contracts through functional synthesis,
technical design and tests.

### Level 3 — Websites and desktop GUIs

| # | Case | Primary challenge |
|---|---|---|
| 21 | Responsive personal website | HTML/CSS layout |
| 22 | Browser task manager | frontend/backend integration |
| 23 | Desktop notes GUI | native controls, persistence |
| 24 | Photo organizer GUI | filesystem, previews |
| 25 | Budget dashboard | charts, calculations |
| 26 | Kanban web app | multi-view state |
| 27 | Searchable document website | search UX, backend |
| 28 | Desktop CSV editor | editable tables, validation |
| 29 | Appointment booking | scheduling, conflicts |
| 30 | Document converter GUI | UI, progress, errors |

Blocker: no browser automation or GUI harness in this environment. These cases
are not attempted until a real harness exists; a structural HTML check is not a
substitute for rendered interaction.

### Level 4 — Multi-component engineering

| # | Case | Primary challenge |
|---|---|---|
| 31 | API + two interchangeable frontends | presentation-independent architecture |
| 32 | Multiuser booking | PostgreSQL, concurrency |
| 33 | Background file processing | durable jobs |
| 34 | Role-based web app | authentication, authorization |
| 35 | Inventory management | transactions, integrity |
| 36 | Analytics ETL + dashboard | multi-component correctness |
| 37 | Event-driven workflow | state machines, recovery |
| 38 | Local document search + optional LLM | retrieval, grounding |
| 39 | Plugin data processor | extensible contracts, isolation |
| 40 | Multi-component restart recovery | end-to-end durability |

### Level 5 — Complex engineering and long-horizon maintenance

| # | Case | Primary challenge |
|---|---|---|
| 41 | Debug unfamiliar existing app | root-cause investigation |
| 42 | Refactor legacy app | preserve behavior |
| 43 | Add major features to existing codebase | architectural continuity |
| 44 | Recover incomplete project | reconstruct intent, reuse code |
| 45 | Build from contradictory documents | requirements authority |
| 46 | Strict cross-component invariants | NAS/AKM conformance |
| 47 | Durable workflow engine | event records, retries, crash recovery |
| 48 | Authorization-controlled task system | permissions, verifiable effects |
| 49 | V1 → V2 multi-component app | regression preservation |
| 50 | Miniature modular engineering system | long-horizon integration |

Levels 4–5 are not credible until Level 2 is stable and a brownfield snapshot
exists.

## Execution protocol per case

1. Write the functional spec and independent acceptance before any build.
2. Freeze the current factory baseline hash.
3. Build with the factory; do not inspect acceptance during the build.
4. Run acceptance. Record pass/fail, repairs, stagnation, cost, time.
5. On failure, classify the layer: intent, contract, NAS/AKM, technical design,
   plan, tests, code, orchestration, model capability.
6. Fix the application only for that case. Fix the factory only when the cause is
   reusable; rerun prior cases plus one unseen variation.
7. Adopt a factory change only if net conformance improves without regression;
   otherwise keep it as an isolated experiment.
8. Advance level only when the promotion target is met.

## Current position

- Level 1: 8 clean builds with independent acceptance (1, 2, 3, 4, 5, 6, 9, 10);
  cases 7 and 8 pass independent acceptance but fail their own generated tests.
  That is **10/10 independently accepted** on the authored Level 1 set.
- Level 2: **10/10 passes** on independent acceptance (11 expense tracker, 12
  contact manager, 13 task manager, 14 bulk renamer, 15 log analyzer, 16 REST
  API, 17 backup/restore, 18 document index/search, 19 ETL pipeline, 20 job
  processor). D8 passed after owner decisions resolved per-invocation counts and
  the add/run database boundary.
- Level 3: 3 passes — F1 responsive website, F2 browser task board, F3 browser
  notes with add/search/delete driven through Playwright clicks and typing.
  F3 passes independent acceptance but its build fails on a declared workflow
  exit 2. Desktop GUI interaction is still untested.
- Level 4/5: not started.

Levels 1 and 2 are complete on independent acceptance (10/10 each). The current
regression suite is 24/24, including an unseen unit-conversion variant (E1),
rendered website (F1), browser task board (F2) and interactive notes (F3).
D3 and F3 remain clean-build workflow/test defects.

Next: desktop GUI interaction with Tk, or a larger multi-view browser app.
A windowed harness is required before any GUI claim.
