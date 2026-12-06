# Software Factory — direct-build proposal

This package contains two companion documents and three supporting methodology references.

1. `software_factory_philosophy.md`: why the factory exists; intent reconstruction, NAS/AKM, tranche delivery, product evolution.
2. `software_factory_build_spec.md`: proposed functional requirements and DSH direct-build assignment.
3. `nas_template.md`: existing proposed NAS template, retained as a candidate, not ratified.
4. `akm_template.md`: existing proposed AKM template, retained as a candidate, not ratified.
5. `nas_akm_integration_guide.md`: existing proposed integration contract, retained as a candidate.

The package deliberately excludes the legacy bootstrapper construction plan, bootstrapper specification, and orchestration gates. Old factory standards may be mined for useful substantive requirements but are not automatically binding here.

**Status:** Proposed, requires owner review/adoption. No executable software has been built by generating this package.

## Stage 0: large-corpus clarification

The build specification now explicitly requires bounded processing of large mixed INTENT corpora, passage/symbol provenance, cross-document reconciliation, partial-coverage reporting, and safe handling of earlier code. The initial text/source-code format support remains limited; PDF/DOCX and scans require separately tested adapters. No new bootstrapper or infrastructure platform is required. This is a proposed specification revision, not evidence that the running factory implements it.

## KISS practical-engineering update

The specification and philosophy now explicitly require risk-proportionate planning, real execution demonstrations, established code-quality tools, concise evidence-backed tranche lessons, and outcome-based progress. These are additions to existing construction and verification steps, **not** new phases, agents, custom scoring engines, or infrastructure. NAS and AKM templates are unchanged.

## Near-the-loop / specialization KISS update

The build specification adds SF-X08: routine autonomous engineering within one owner-authorized scope; concise evidence-backed progress at meaningful milestones; and project-appropriate implementation/test tools. The philosophy essay explains the same principles. This does **not** add a new workflow phase, subagent team, self-modifying factory, tool-summary service, dashboard, or additional owner approval ceremony. NAS/AKM templates and integration guide are unchanged.

## Historical-context and delivery-pacing clarification (KISS)

The build specification adds SF-X09 and SF-X10. Preserve old transcripts and generated notes as evidence without treating superseded ideas as active instructions; consolidate working context rather than accumulating endless reflections. Deliver coherent, evaluable increments instead of maximizing feature throughput. Added focused negative cases. No new stages, agent roles, databases, approval gates, or tooling are required; NAS/AKM templates remain unchanged.

## Conditional presentation architecture and UX clarification (KISS)

The build specification adds SF-X11 and SF-X12. A target application may require a presentation-independent engine with interchangeable web/desktop/CLI clients; this is assessed from its requirements rather than imposed universally. GUI work should follow user workflows and use proportionate prototypes and real UI testing when useful. No additional factory stages, specialist agents, UI frameworks, or mandatory separate processes have been added. NAS/AKM templates and the integration guide are unchanged.

## Modular, failure-aware engineering clarification (KISS)

The build specification adds SF-X13: prefer cohesive modules and explicit boundaries without mandatory microservices or arbitrary file-size rules; make side-effecting operations retry-safe where warranted; and test meaningful edge/failure cases, not only the happy path. The philosophy essay adds a matching short rationale. Existing NAS/AKM templates already permit expressing reliability, contracts and module relationships; no new stages, agents, or architecture-scoring tools were introduced.

## Lightweight dependencies and storage defaults (KISS)

The build specification adds SF-X14: prefer mature, freely usable, low-maintenance technologies; do not impose a database when files suffice; consider SQLite first for embedded/local or modest workloads, and PostgreSQL where server-side concurrency or operations warrant it. The factory must evaluate real workload and explicit project constraints rather than enforce simplistic database rules. This is a preference within existing technical design, not a new phase, architecture, or required vendor. The philosophy essay includes the corresponding rationale; NAS/AKM templates are unchanged.

## Minimal deployment footprint (KISS)

The build specification adds SF-X15: default to direct, low-operations execution and avoid Docker, Kubernetes, and other heavyweight deployment machinery unless the target application actually benefits from or requires them. Include a simple no-container acceptance case and a justified-exception case. This is a defeasible architecture preference, **not** a ban on containers; no new phase, tool, framework, or NAS/AKM template was added.

## Maintenance rule for this package

When subsequent discussion establishes a substantive, actionable change to the factory's intended behavior, update the **same canonical package** and its affected documents, preserving existing IDs and minimizing changes. Keep speculative ideas as candidates rather than silently turning them into requirements. Do not issue a revision for mere wording preferences or repeat existing requirements.

## LLM provider and response-convention defaults (KISS)

Added SF-X16 and SF-X17 to the build specification. The factory prefers OpenRouter.ai, environment-based `OPENROUTER_API_KEY`, configurable low-cost capable models (initial default `deepseek/deepseek-v4.1-flash-1017`), and a finite authorized spending limit without silent high-cost fallback. For free-text LLM outputs, `<answer>...</answer>` contains the deliverable and optional `<comments>...</comments>` contains asides; native JSON/tool-call protocols remain unwrapped. Added practical negative cases and a short philosophy clarification. NAS and AKM templates and integration guide are unchanged. No new agents, stages, or provider frameworks were introduced.

## Selective LLM reasoning patterns (KISS)

Added SF-X18: default to one adequately scoped model pass; use bounded self-revision or hill climbing only for meaningful quality gaps or consequential uncertainty; use small, rubric-based candidate/judge comparisons when useful. Require tests and governing requirements to outrank subjective judge opinion. Added focused positive and negative acceptance cases. No permanent judge agent, mandatory multiple calls, new framework, or extra architecture stage. NAS/AKM templates remain unchanged.

## Existing-codebase and architectural-context continuity (KISS)

Added SF-X19 and SF-X20. The factory explicitly supports greenfield builds, new features on existing code, debugging/repair, and behavior-preserving refactoring using the **existing** engineering loop. It must preserve verified useful behavior and run relevant regressions. For long campaigns, adopted requirements, NAS/AKM, decisions, source, and evidence remain durable; a bounded, applicable subset is reloaded into active LLM context at resumption and tranche/task boundaries, with targeted reorientation after consequential changes or failures. Integration checks compare *actual code* with architectural obligations and route drift through SF-08. No additional stage, agent, memory system, or full-document prompt dump is required. Existing NAS/AKM templates and integration guide are unchanged.

## Three nested engineering horizons (SF-X20 clarification)

Within the existing SF-X20 context refresh, keep system purpose/invariants, current component contracts/dependencies, and immediate task code/tests present **together**, with proportionate detail. A focused local fix must not forget the enclosing subsystem or system-wide architecture. No additional stage, agent, data store or new requirement ID; one focused negative acceptance case was added.

Engineering continuity clarification: during software development, accepted changes/defects receive a disposition in existing work records; revisions account for omissions; detours return to their parent coding task; and documentation stays aligned with verified code. These are code-factory practices, not general AIOS capabilities.

## Requirements-to-architecture gap-analysis clarification (KISS)

SF-03 now explicitly calls for a bounded iterative check of adopted functional requirements against NAS/AKM: find missing/partial/contradictory coverage, revise targeted architecture decisions, and repeat until the review identifies no material gaps or records unresolved issues. Check the reverse direction for needless architecture. This is not an assertion of perfect completeness or a replacement for independent acceptance. No additional stage, agent, or framework.

## Reusable gap analysis across engineering handoffs (KISS)

SF-X21 generalizes the targeted SF-03 requirements-to-architecture review: compare governing obligations with the downstream design, tests, or code; find omissions, contradictions, unverified assumptions or scope creep; revise the responsible artifact; and recheck within a bounded budget. Use this proportionately at consequential handoffs and revisions, without requiring new agents, stages, or ceremonial reviews. An LLM review finding no gaps is not independent proof of conformance.

## Optional reusable skill files (KISS)

Added SF-X22: the factory may discover and apply a few relevant, owner-reviewed `SKILL.md`-format engineering playbooks using progressive disclosure. Applicable skills can help with gap analysis, debugging, refactoring, and format-specific work, but are optional and subordinate to owner requirements, NAS/AKM, security boundaries, and independent tests. No skill registry, marketplace, skill-generation agent, or new phase is required.

## Outcome-directed investigations (SF-X03 clarification)

**Anti-pattern: Performative Activity Theatre (PAT).** Long analysis, repeated planning, file-reading, and confident status narratives do not themselves establish progress. Check actual outputs and evidence against the active engineering objective; redirect or stop activity that yields no useful result. This is a concise label within existing SF-X03, not another agent, tracker, or phase.

Long source-code and architecture investigations must serve a specific engineering question and retain a bounded evidence-oriented path back to an executable test, implementation, decision, or concrete blocker. Recheck whether additional exploration is changing the next action; file-reading time is not progress. Legitimate difficult investigations may continue when evidence and authorized budgets support them. This tightens SF-X03 and existing task continuity; no new agent, infrastructure, requirement ID, or workflow stage is introduced.

## Archimedes Lever and recursive improvement (clarification, no new stage)

SF-06/SF-07 now also define **recursive engineering decomposition and task readiness**: split oversized tasks until selected leaves have clear contracts, dependencies, inputs/outputs, and verification; reconcile children with parent requirements and avoid excessive premature detail. SF-06 now names **Archimedes Lever (defeat complexity in detail)**: decompose difficult software into coherent, precisely specified, verifiable steps while preserving system/component contracts and integration. SF-X18 now explicitly names **recursive improvement** for consequential designs and plans: draft, identify concrete gaps, revise, and recheck with bounded iterations, without confusing artifact revisions with owner-authorized product versions (SF-09). Two focused acceptance scenarios were added. Existing NAS/AKM templates and integration guide remain unchanged; no new requirement ID, agent, subsystem, or mandatory multi-pass process.

## Plateau escape and recursive factory capability improvement (SF-09 clarification)

When progressively harder benchmark applications reveal recurring defects, distinguish a one-app repair from a reusable factory improvement. Preserve the last verified factory baseline; compare candidates on independent acceptance, old regressions, and fresh applications. If bounded local fixes stagnate, test a meaningfully different failure hypothesis rather than repeatedly polishing the same approach. Avoid benchmark overfitting, weaken no acceptance tests, and do not treat unverified exploration as adopted improvement. This clarifies SF-09/SF-08/SF-X03 within the existing workflow; no new stage, agent, framework, or auto-self-modifying mechanism.

**Failure-Driven Design Feedback:** SF-08 explicitly closes the test → reproduce/classify → revise responsible layer → propagate impact → retest loop, including edge cases and independent acceptance.
