# SF-HC24 — Coding Harness Capability Benchmark

Separate from the factory ZIP and from SF-50/SF-20H. Tests whether the factory
can construct the mechanisms a coding harness needs. Not a plan to turn the
factory into an AI OS.

## Reuse map (avoid duplicate builds)

- HC-07 persistent chat overlaps SF-20H H2/H3 but adds restart; build only the
  restart delta.
- HC-08 context assembler overlaps the factory's active context but is a new app.
- HC-10 test reporter overlaps SF-50 evidence but is a new app.
- HC-12 completion reporter overlaps factory summaries but is a new app.
- HC-13 retry overlaps D8 retry semantics; new service-failure focus.
- HC-15 restartable sequence overlaps planned SP4; reuse SP4 evidence.
- HC-16 symbol inventory overlaps Stage 0 code evidence; new app.
- HC-22 budget manager overlaps factory spend accounting; new app.
- HC-23 stagnation overlaps factory repair loop; new app.
- HC-24 resumable task overlaps SP4; reuse.
- SF-20H H9–H12 already cover book sequencing, planning, execution and
  recursive decomposition; no rebuild.

## Campaign A — Tool use and controlled effects

| ID | Application | Independent acceptance focus |
|---|---|---|
| HC-01 | Tool-call dispatcher | tool selection, arg types, unknown tool, tool errors, no extra calls |
| HC-02 | Tool-result reasoning assistant | preserve tool output, message roles, malformed tool result |
| HC-03 | Multi-tool task solver | dependency order, intermediate results, failure recovery |
| HC-04 | Workspace file editor | create/update only approved dir, traversal/absolute/symlink rejection |
| HC-05 | Candidate patch reviewer | no edit before approval, stale patch rejection, atomic apply |
| HC-06 | Bounded command executor | allowlist, timeout, exit/stdout/stderr, injection resistance, no sandbox claim |

## Campaign B — Context and verification

HC-07 persistent chat; HC-08 task-context assembler; HC-09 three-horizon
assistant; HC-10 test reporter; HC-11 coverage checker; HC-12 verified
completion reporter.

## Campaign C — Recovery and comprehension

HC-13 bounded retry client; HC-14 idempotent worker; HC-15 restartable sequence;
HC-16 Python symbol inventory; HC-17 impact analyzer; HC-18 spec-vs-code
analyzer.

## Campaign D — Code evolution and budgets

HC-19 patch generator; HC-20 regression-preserving refactorer; HC-21 feature
enhancement assistant; HC-22 budget manager; HC-23 stagnation-aware repair;
HC-24 resumable coding task.

## Rules

- Independent acceptance before build; mock LLM unless live connectivity is the
  subject; live checks bounded and reported separately.
- Execute generated code only with timeouts and workspace restrictions; no claim
  of OS sandboxing.
- Classify failures by layer; adopt only reusable factory fixes; preserve
  regressions.
- Record build result, acceptance, repairs, root cause, cost, interventions.
- No new benchmark platform; Markdown/CSV and existing git.

## Status

Campaign A: HC-01 tool dispatcher — **independent acceptance 3/3 PASS**; build
red on generated-test assumptions (`1++2` treated as invalid; import-scan test).
HC-02–HC-24 not started.
