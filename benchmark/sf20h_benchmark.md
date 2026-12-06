# SF-20H — Progressive Coding Harness Construction Benchmark

Separate from the factory specification and from SF-50. Evaluates whether the
factory can construct increasingly sophisticated LLM-enabled engineering apps.

## Defaults

- Python, text/CLI interface.
- OpenRouter; default model `deepseek/deepseek-v4.1-flash-1017`.
- Credential from `OPENROUTER_API_KEY`; never printed or persisted.
- Base URL override `OPENROUTER_BASE_URL` for deterministic local mocks.
- SQLite where persistence is warranted; no Docker/Kubernetes.
- Isolated workspace per case (for example `C:\temp\sf20h_workspace\<case>`).
- Independent functional spec and acceptance authored before the build.
- Mock LLM for behavioral tests; bounded live call only when explicitly enabled.
- Generated code execution is treated as unsafe; timeouts and workspace confinement.

## Curriculum

### Level 1 — Fundamental LLM interaction
1. Single-turn LLM CLI
2. Interactive chat loop
3. Context-aware chat
4. Context-window manager

### Level 2 — File awareness and artifacts
5. Ask questions about a file
6. Multi-file code explainer
7. LLM document writer
8. Structured JSON output generator

### Level 3 — Sequencing and decomposition
9. Book outline and chapter writer
10. Multi-step task planner
11. Plan executor
12. Recursive task decomposer

### Level 4 — Coding, execution, repair
13. Python code generator
14. Code runner and test reporter
15. Failure-driven code repair
16. Code refactoring assistant

### Level 5 — Long-horizon engineering
17. Persistent multi-step work session
18. Three-horizon engineering assistant
19. Specification-to-tranche planner
20. Miniature terminal coding harness

Each case is independently constructed except #20, which integrates the
capabilities. Later brownfield variants are separate.

## Status

- H1 single-turn CLI: **PASS**, clean build, 2/2 independent acceptance.
- H2 interactive chat loop: **PASS**, clean build, 2/2 independent acceptance.
- H3 context-aware chat: **PASS**, clean build, 3/3 independent acceptance.
- H4 context-window manager: **PASS**, clean build, 2/2 independent acceptance;
  budget, system-first, newest-user-last, complete-turn trimming.
- Level 1 complete: 4/4 clean builds and 4/4 independent acceptance.
- H5 file Q&A: **PASS**, clean build, 2/2 acceptance; file text included once,
  missing file and missing key fail before network.
- H6 multi-file explainer: **PASS**, clean build, 2/2 acceptance; every file
  included once in argument order with path headers, missing file fails before
  request.
- H7 document writer: **PASS**, clean build, 3/3 acceptance; `<answer>` extraction,
  comments discarded, malformed tag fails without file.
- H8 structured JSON generator: **PASS**, clean build, 2/2 acceptance; bare and
  fenced JSON, exact schema/type/range validation, no partial writes.
- H9 book outline/chapter writer: **PASS**, clean build, 2/2 acceptance; four
  ordered LLM calls, correct chapter assembly.
- H10 task planner: **PASS**, clean build, 2/2 acceptance; dependency validation,
  cycle and unknown-dependency rejection.
- H11 plan executor: **PASS**, clean build, 2/2 acceptance; topological order,
  artifacts, cycle/escape rejection.
- H12 recursive decomposer: **independent acceptance 2/2 PASS**; recursive tree,
  leaf count, depth overflow rejection. Build red on 18 generated-test
  assumptions (test-layer defect).
- H13–H20: not started.

Milestone: H7–H12 all pass independently authored acceptance. H12’s application
behavior is correct; its generated tests are not trustworthy.
