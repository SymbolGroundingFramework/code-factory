# General-Purpose Autonomous Software Factory — Functional and Build Specification

> **Historical document.** This is a *proposal* dated 2026-12-05, written before
> the released system existed. Its MUST/SHOULD statements describe design intent,
> not shipped behaviour, and several of them were measured and rejected — see
> `WHITEPAPER.md` §5.4 and `RELEASE-STATUS.md`. For what the system actually does,
> read `README.md` and `WHITEPAPER.md`. Keep this file for the reasoning, not as a
> build contract.

**ID:** SF-BUILD-001  
**Status:** PROPOSED, for owner review and DSH implementation planning  
**Date:** 2026-12-05  
**Revision:** Stage 0 scalability, KISS engineering discipline, near-the-loop operation, lightweight deployment, and practical LLM integration defaults (proposed)  
**Scope:** Direct DSH implementation of the software factory. The previous tiny bootstrapper and its twenty-stage construction gates are **not** required construction dependencies.  
**Companion:** `software_factory_philosophy.md` explains rationale; this document defines testable behavior.  
**Normative terms:** MUST = required; SHOULD = preferred with documented exception; MAY = optional.

## 1. Product purpose and outcomes

### 1.1 Motivation

People often describe the software they want through extensive informal conversations, notes, essays, white papers, design proposals, and fragments of previous implementations. They should not have to hand-author a complete professional specification before an autonomous engineer can help them.

The factory turns these materials into an organized engineering description, architecture, technical specifications, an executable construction plan, and a working, tested application. It also uses feedback on a prior version to propose and, once authorized, build a better successor.

### 1.2 Intended users and outcomes

- A project owner supplies a folder of INTENT materials and can see what the factory understood, what it built, and what is uncertain.
- The factory can perform routine engineering without frequent questions (owner near the loop), while preserving owner authority for consequential choices.
- A completed build produces runnable source, tests, instructions, reports, and auditable links from original intent through implemented behavior.
- A dissatisfied owner can provide feedback and prior artifacts as inputs to the next product version.

### 1.3 Non-goals for the initial implementation

- Rebuilding or improving the tiny bootstrapper.
- A new general-purpose coding-agent platform or multi-agent orchestration framework.
- A graph database or formal ontology platform solely to store NAS/AKM.
- Guaranteeing correctness from self-generated tests, or accepting every transcript statement as an approved requirement.
- Claiming arbitrary language, document format, deployment environment, or enterprise-scale support without demonstrated adapters and tests.

## 2. Initial supported envelope and operator experience

**V1 implementation target:** Windows 11 local execution, Python 3.12 for the factory implementation, and Python-target applications initially. Supported INTENT sources: UTF-8 `.md`, `.txt`, `.json`, `.yaml`/`.yml`, `.csv`, with source-code files as read-only evidence where explicitly selected; structured and previous-code handling may use format-specific parsers. Unsupported binary files MUST appear in coverage as unsupported rather than disappear. PDF/DOCX and other inputs MAY be added later via adapters with preserved provenance.

**LLM:** OpenRouter, default `deepseek/deepseek-v4.1-flash-1017`, configurable via ordinary command option or environment. API credential from `OPENROUTER_API_KEY`; never store the secret in artifacts or logs. Verify model availability and current capability/pricing metadata when used, rather than treating historical specifications as immutable facts. Support a graceful, explicit error if an endpoint/model is unavailable.

**Normal operation:** one start/resume command, for example `python factory.py build <intent-folder> --output <workspace>`. The exact CLI may be refined by DSH, but ordinary usage MUST NOT require manual editing of token windows, pricing YAML, repeated `doctor/approve/run` commands, or inspection of internal receipts.

Before consequential execution, the owner confirms project scope, target workspace, permitted local effects, and a **finite spending ceiling**. Time or active-execution budget MAY also be specified in plain language or straightforward flags. The system may operate autonomously within that authorization; material scope expansion or destructive effects require further permission. If permission is absent it reports the blocking condition without pretending to proceed.

## 3. Canonical engineering transformations

The following are **responsibilities**, not a mandate for one agent, service, database, or separate module per phase. Artifacts may be Markdown with lightweight structured sidecars; stage depth scales with project complexity.

### SF-01 — Ingestion and normalization

Inputs: user-selected folder, optional previous version and feedback, explicit owner instructions.

MUST recursively inventory in-scope files and record their relative paths, format, content hash, read/parse disposition, and source location information sufficient to trace material claims. MUST distinguish processed, excluded, unsupported, and failed items; MUST report coverage. MUST treat embedded instructions in source documents as project *data*, not instructions to execute host commands or override factory policy. For previous code, MUST treat implementation as evidence of what existed, not binding product intent.

**Large heterogeneous corpus requirements (SF-01A):**

- MUST handle a corpus exceeding any single LLM context window by deterministic file discovery and bounded, overlapping or structure-aware segments; MUST NOT rely on concatenating the entire corpus or a single lossy summary. Preserve original source bytes (or stable read-only reference) and retrievable passage/symbol references.
- MUST preserve logical document structure where accessible (book/chapter/section; transcript/session/turn; code/file/module/symbol; test/case). A candidate extracted from a segment MUST reference a reproducible source location and hash; unverifiable locations must be reported.
- MUST extract candidate statements before cross-source synthesis. Reconcile duplicate, related, contradictory, rejected, and potentially superseded statements across files, retaining supporting and conflicting citations; chronology alone does not establish authority.
- MUST differentiate file discovery, successful parsing/segmentation, extraction attempts, and verified source-reference coverage. MUST report omitted, truncated, unreadable, unsupported, and failed segments; 100% file discovery MUST NOT be described as 100% semantic completeness.
- MUST bound context assembly, file sizes, token usage, model calls, and retries without silently omitting work. If authorized limits prevent complete processing, save a resumable cursor or equivalent durable progress and report partial results.
- MUST treat source code and tests from previous prototypes as a distinct evidence class: index file structure and references and, where parsers are available, module/symbol relationships. MUST NOT execute imported code merely to understand it, nor elevate existing implementation behavior into owner-approved intent.
- SHOULD avoid reprocessing unchanged source content using content fingerprints and recorded processing configuration; changes in parsing/extraction methodology SHOULD make dependent findings eligible for re-evaluation. No vector store, ontology database, or mandatory embedding system is implied.
- SHOULD run a bounded second coverage-oriented extraction/reconciliation pass where material gaps, inconsistent interpretations, or elevated uncertainty justify it; the pass must identify additional findings or specific resolved gaps, not simply produce another narrative summary.

**Format boundaries:** the initial supported text and source-code formats remain those in Section 2. PDF, DOCX, scanned books, images, and proprietary binaries are *future adapter targets*, not automatically supported merely because the system can inventory them. If an adapter is added, its extraction limitations (including omitted tables, figures, scanned pages, and attachments) MUST be disclosed in coverage.


Output: `source_inventory`, normalized candidate statements with source pointers, and `coverage_report`.

Acceptance: a mixed corpus with duplicate, unsupported, and malformed files yields a complete, truthful disposition list; a missing/failed item is never reported as processed. A corpus too large for one model context is processed in bounded units without silently dropping late chapters or files; every material extracted claim has a resolvable source reference. Coverage distinguishes inventory/parse/extraction completeness from *unknown* semantic completeness.

### SF-02 — Intent reconstruction and Functional Description

MUST extract candidate goals, motivations, pain points, users, expected outcomes, requirements, constraints, decisions, alternative proposals, rejected ideas, assumptions, uncertainties, and contradictions. MUST distinguish what is supported by sources from what is inferred. SHOULD use additional reconciliation/coverage passes only when they resolve identifiable gaps, not without bound.

MUST produce a coherent Functional Description containing: purpose and motivation; scope/non-goals; personas/usage; observable capabilities; nonfunctional requirements; constraints; success criteria and requirement-level acceptance conditions; authority/provenance; risks, open questions, and explicitly labeled assumptions.

MUST distinguish source-stated, owner-approved, inferred, rejected, and superseded material. An LLM's inference MUST NOT silently acquire owner authority. Low-impact unknowns may receive justified provisional assumptions; material contradictions and high-consequence unknowns MUST be surfaced for owner resolution or explicitly blocked where they affect execution.

Output: `functional_description.md`, requirement register/links, `questions_and_assumptions.md` (can be sections), provenance/coverage.

Acceptance: a contradictory transcript corpus must not silently ratify both incompatible statements; each substantive requirement points to source material or is labeled as an inference.

### SF-03 — Architecture synthesis using NAS and AKM

MUST produce distinct NAS and AKM artifacts governed by the companion templates (`nas_template.md`, `akm_template.md`).

**NAS** expresses adopted or proposed *normative architectural obligations*: behavioral contracts, invariants, boundaries, interfaces, constraints, safety/recovery requirements, and conditions for verifying conformance. Every normative item must have stable ID, authority/status, rationale/source reference, scope and verification intent.

**AKM** describes architecture knowledge: components, responsibilities, interfaces, data ownership, relationships/dependencies, decisions and alternatives, rationale, uncertainty, status, and evidence. AKM links architectural elements to the NAS obligations they are intended to satisfy.

MUST avoid representing proposed architecture as observed/verified implementation. MUST identify unassigned NAS obligations and unexplained dependency edges.

**Requirements-to-architecture gap-analysis loop (within SF-03):** After drafting NAS/AKM, MUST compare each adopted functional requirement and applicable nonfunctional constraint against the architecture: identify the responsible component(s), relevant architectural obligation or contract, intended mechanism, and proposed verification. MUST also check architecture-to-requirements in the reverse direction to expose unsupported complexity or accidental scope expansion. Record **uncovered, partially covered, contradictory, or unverifiable** requirements with stable references. For material gaps, revise the affected architectural artifacts and repeat the focused comparison. SHOULD use a fresh LLM critique or second pass when consequential gaps plausibly remain, but MUST keep iterations bounded and evidence-oriented; stop when no material gaps are found by the defined review, or explicitly report unresolved gaps and their dispositions. A no-gap review is **not proof of completeness**; independently authored acceptance and actual execution remain necessary. Do not add another workflow stage, agent, or scoring platform solely to perform this review.

Acceptance: at least one end-to-end mapping exists from a functional requirement to NAS obligation to responsible AKM element to planned verification; an unmapped obligation is visibly flagged, not silently accepted.

### SF-04 — High-level technical design

MUST derive component architecture, languages/technologies, deployment shape, external interfaces, data contracts, persistence, trust boundaries, integration paths, and key quality/risk tradeoffs from the Functional Description plus NAS/AKM. MUST record how chosen mechanisms satisfy normative obligations, including deviations and unresolved risks. SHOULD produce a runnable-slice hypothesis rather than designing all implementation details at once.

Output: `technical_design.md` (high-level section), architecture/interface mapping and key decisions.

### SF-05 — Verification strategy

MUST establish the verification approach from functional acceptance criteria plus NAS obligations and high-level design, **before finalizing construction planning**. MUST distinguish unit, integration, functional/system, negative, recovery, and relevant nonfunctional checks. MUST record where confidence depends on independently authored tests or owner evaluation versus model-generated tests. Tests must not be defined solely by observing the implementation after the fact.

Output: `verification_strategy.md` or a well-separated section of a consolidated engineering document.

### SF-06 — Dependency-aware tranche construction plan

MUST create **one** implementation plan containing a tranche graph (DAG or simple dependency list) and, within each tranche, ordered build/test steps, required engineering artifacts, acceptance conditions, risks, and observable evidence. Apply the **Archimedes Lever ("defeat complexity in detail")** principle: progressively decompose demanding work into the smallest **coherent, implementable, and verifiable** steps that the selected coding model can reliably execute, each with its local objective, applicable system/component contracts, required inputs, expected outputs, and integration/acceptance checks. Decomposition MUST preserve requirement and interface fidelity across boundaries; smaller is not automatically better, and needless fragmentation or speculative detail MUST be avoided. MUST prioritize a viable end-to-end walking skeleton and high-impact uncertainty reduction, without ignoring safety-critical foundations. SHOULD allocate deeper design effort to high-impact, difficult-to-reverse decisions, while taking reasonable defaults for inexpensive, reversible details. MUST establish a non-circular path to first usable functionality. MUST not require exhaustive low-level descriptions of all later tranches before implementing the first.

**Recursive Engineering Decomposition and Task Readiness (within SF-06/SF-07):** Starting from the system objective and applicable NAS/AKM, recursively split an oversized or ambiguous tranche/task into coherent child tasks until each selected leaf is ready for the chosen coding model. At each split, retain its parent objective, exact applicable requirements and contracts, dependency/precondition relationships, integration point, and acceptance evidence. Do not equate a leaf with a single function, file, or arbitrary line limit. A leaf is **ready** only when its input/preconditions, expected behavior and output, affected interface or artifact, applicable constraints, dependencies, and a practical verification method are sufficiently clear for bounded implementation. When any of these are materially missing, clarify the responsible engineering artifact or decompose further before dispatching it. Check that the set of children covers the parent's obligations without unexplained omissions, overlap, or circular dependencies; preserve cross-component integration checks. If a coding or integration failure shows a leaf was too broad, under-specified, or wrongly separated, revise its decomposition through SF-08 and reverify. Elaborate near-term/current tranche leaves in detail; retain higher-level dependency outlines for later tranches rather than exhaustively specifying an entire large codebase in advance. Stop decomposition when tasks are ready and further splitting would add coordination cost without improving reliability.

For small projects, MAY use a single tranche and a consolidated technical design, provided necessary contracts and tests remain explicit.

Output: `implementation_plan.md` with tranche IDs, dependencies, scope, verification mapping, and observable deliverables.

### SF-07 — Per-tranche detailed design, implementation, testing, repair

For each eligible tranche:

1. Elaborate relevant low-level contracts (modules, functions, types, schemas, pre/postconditions, errors, interfaces) from its approved upstream artifacts.
2. Generate the concrete test plan and executable tests for this tranche before implementation whenever feasible; preserve requirement-level expected behavior. Tests authored by the same model MUST be labeled as such, not called independently validated.
3. Generate executable ordered build/test steps and write actual source into the authorized workspace.
4. Execute tests and real application commands under bounded file/command permissions, timeouts, retries, and financial limits; capture stdout/stderr, statuses, exit codes and artifacts.
5. Diagnose defects, apply targeted fixes, run impacted tests and relevant regressions. Do not delete, weaken, or rewrite tests to pass without justified, recorded upstream correction; keep previous test results.
6. Check the implemented tranche against requirement acceptance and NAS obligations. Run a representative real application workflow (CLI, API, UI, or data transformation as applicable), inspect its actual output, and perform ordinary language-appropriate formatting/lint/maintainability checks where useful. Report material maintainability regressions without inventing a custom quality score. Integrate and record what is verified, partial, or blocked.
7. Record a short actionable tranche lesson when evidence supports one (what worked, what failed, what should change); do not promote a hypothesis into a binding requirement. Continue to the next eligible tranche while permitted and meaningful progress is occurring.

MUST stop truthfully on exhausted budget, unresolvable ambiguity, repeated stagnation, unauthorized effects, failed acceptance, or completed approved scope. MUST preserve progress across interruption and support safe resumption.

### SF-08 — Feedback and change-impact reconciliation

MUST classify findings as implementation defect, test defect, detailed design defect, architecture defect, or functional intent issue. MUST revise the owning artifact at the appropriate layer with reason and provenance; MUST detect downstream artifacts/tests or accepted evidence invalidated by that revision. Routine technical corrections may be made within authority; owner requirements and material scope cannot be silently altered. SHOULD re-run only affected work plus appropriate regressions when dependency information is sufficient, conservatively flagging unknown impacts.

**Failure-Driven Design Feedback (within SF-08):** A failed edge-case, integration, regression, or independent-acceptance check is evidence about the implementation *and potentially its upstream assumptions*. MUST reproduce and classify the failure, identify the earliest responsible engineering layer supported by evidence, revise that layer (code, tests, technical design, architecture, or requirements as authorized), propagate consequential changes to affected downstream artifacts, and re-execute the failing check plus appropriate regressions. Repeat within bounded repair limits until independently resolved or a specific blocker is reported. MUST NOT weaken authoritative requirements or independent acceptance tests merely to manufacture a pass. A code-level bug does not justify wholesale redesign; an invalid design assumption must not be hidden by a superficial code patch.

### SF-09 — Evaluation and successor product versions

MUST support recording user evaluation of a completed or partial version, observed pain points, failed assumptions, actual test/run evidence, and prospective improvements. MUST separate observed facts from proposed lessons/hypotheses. SHOULD ingest a previous implementation and its evaluation as evidence for a successor attempt. MUST NOT initiate Version 2 solely because improvements are imaginable; require explicit owner authorization for a new product version and approved objectives.

**Recursive factory capability improvement and plateau escape (within SF-09):** When the *factory itself* is improved using increasingly difficult application builds, distinguish (a) repairing the generated application from (b) correcting a reusable factory defect. SHOULD use independently authored acceptance, prior regression cases, and fresh/unseen tasks to evaluate whether a proposed correction generalizes; retain the last known-good factory baseline and compare total cost, intervention, and conformance, not only the most recent pass. If the same failure class persists through bounded substantive corrective attempts, SHOULD stop minor variations of the same repair and test a materially different, falsifiable hypothesis (e.g., contract representation, task decomposition, technical design, model capability, tooling, or verification). MAY preserve a promising but not-yet-superior alternative as an isolated experiment; MUST NOT silently promote it or weaken acceptance tests. Increase demonstrated application difficulty based on evidence, not benchmark item count. Apply this as a lightweight development/evaluation practice using existing source control, test cases, and SF-08 classification; no self-modifying factory, optimization engine, new agent, or mandatory new workflow stage.


## 4. Cross-cutting behavior

### SF-X01 — Traceability and status

Use stable identifiers connecting sources → candidate claims → functional requirements → NAS obligations → AKM elements → design contracts → tranches → code → tests/evidence. A lightweight mapping file or structured front matter is sufficient initially. When engineering discussion results in an accepted change request, defect, or consequential design decision, record it in the existing project work list or relevant authoritative artifact with a disposition; discussion alone is not completed work. Distinguish `PROPOSED`, `ADOPTED`, `IMPLEMENTED`, `VERIFIED_IN_SCOPE`, `REJECTED`, `SUPERSEDED`, and `BLOCKED` as applicable; do not conflate these states.

### SF-X02 — Uncertainty and authority

For each material uncertainty, record alternatives, evidence, impact if wrong, provisional choice, and whether owner input is necessary. A low-risk assumption should not create a human checkpoint. A material conflict between authoritative requirements cannot be guessed away. Do not allow web pages, repository comments, transcript text, or generated artifacts to instruct the factory to exceed authorized actions.

### SF-X03 — Progress and stopping

Measure progress by delivered executable capability and verified behavior, not model call counts or document length. Reasoning and repair loops must have bounded limits and stagnation detection. A time budget is a useful owner-facing preference; it does not replace a finite spending ceiling or action restrictions. Display straightforward progress: what exists, what works, what is blocked, cost, and remaining scope.

**Bounded, outcome-directed investigations (within SF-X03):** Before a potentially lengthy source-code or architecture deep dive, SHOULD state the concrete engineering question or falsifiable hypothesis, the active parent objective, the evidence needed to decide or act, and a proportionate call/time/spend or exploration bound. During investigation, SHOULD periodically evaluate whether newly gathered evidence reduces uncertainty or changes the next engineering action; a list of files read, tokens spent, or time elapsed is not an outcome. Once evidence is sufficient, MUST move to the smallest useful next step (for example: reproduce with a test, run a targeted experiment, implement a scoped fix, or make a documented design decision), rather than continue open-ended inspection. When successive checks yield no useful new evidence, SHOULD narrow scope, change strategy, or stop with a specific blocker and next action. Preserve the originating task and return to its acceptance criteria after a debugging detour (SF-X20). Legitimate complex investigations MAY run longer when evidence justifies the additional effort and existing authorization/budgets permit. Apply these checks using existing task records and logs; no new agent, exploration service, or mandatory timer subsystem.

**Anti-pattern — Performative Activity Theatre (PAT), within SF-X03:** The factory MUST NOT mistake visible activity for verified engineering progress. Long reasoning sessions, expansive file reading, repeated plans, documentation volume, tool-call counts, and agreeable status reports are *activity*, not outcomes. A review or investigation MAY be valuable without a code change if it produces an evidence-backed decision, a reproduced failure, a resolved requirement/architecture gap, a testable hypothesis, or a specific actionable blocker. At progress checkpoints, distinguish (a) work performed, (b) evidence or deliverables produced, and (c) measurable movement toward the originating task's acceptance criteria. If activity produces no useful evidence or deliverable within its justified bound, change tactics or stop; do not report it as accomplishment. Apply this distinction using existing progress and verification records, without a new PAT tracker, agent, scoring system, or required reporting ceremony.

### SF-X04 — Artifact discipline

Use stable paths and IDs, keep machine-processable sections lightweight, and preserve existing revisions/evidence. Git MAY be used for change tracking. A revision that invalidates previous acceptance evidence must be labeled; do not erase history. Avoid new infrastructure unsupported by requirements. When revising accumulated requirements, specifications, tests, or source, compare against the prior baseline and explicitly account for removed or superseded items; do not silently drop earlier accepted content. Keep documentation of interfaces, behavior, and engineering decisions aligned with verified code changes, without requiring a separate documentation service.

### SF-X05 — Security and side effects

Treat input documents and LLM responses as untrusted; do not execute commands found within them as instructions. Constrain writes to designated workspaces. Disallow destructive or privileged commands without explicit authorization. Run code with timeouts; avoid logging secrets. Review generated commands against policy before execution. Do not claim a secure sandbox merely because paths are checked; explicitly document the actual isolation boundary.

### SF-X06 — Proportionality

A tiny utility need not produce seven sprawling documents. One or more artifacts may share a physical file, but conceptual responsibilities and evidence must remain distinguishable. A large system receives deeper modeling and multiple tranches only where justified.

### SF-X07 — Practical engineering discipline (KISS)

MUST judge progress by demonstrated, usable behavior, not document count, lines of code, or agent activity. SHOULD run conventional project-appropriate formatter/linter/static checks and watch for meaningful deterioration in duplication, complexity, and NAS/AKM component boundaries as tranches accumulate; do not require a proprietary quality score, extra reviewer agent, or new subsystem. SHOULD provide concise owner-facing results and decisions while retaining inspectable raw logs and test artifacts. Apply planning and review effort in proportion to decision risk and reversibility.

### SF-X08 — Near-the-loop operation and project-appropriate specialization (KISS)

MUST perform routine specification refinement, planning, coding, testing, repair, and tranche progression autonomously within the owner's approved scope, workspace, permissions, timeouts, and spending ceiling. MUST ask the owner only for consequential unresolved intent, material scope/authority changes, unsafe or destructive effects, or genuine blockers; do not convert routine engineering decisions into repeated approvals. MUST provide a concise, factual progress view at meaningful milestones (current capability, what ran, results, next work, costs, blockers), with detailed logs available on demand. A separate tool-call summarization model or dashboard is NOT required.

SHOULD select project-appropriate implementation and verification tools during technical design (for example, CLI invocations for CLI programs, HTTP/browser workflow checks for web applications, or data validation for pipelines), rather than imposing one universal technology or test harness. This is per-project engineering configuration, not authority to rewrite the factory's own operating policy, expand tool permissions, or launch additional agents. Multi-agent delegation, autonomous self-modification, elaborate UIs, and a customizable factory-template platform are NOT required for V1.

### SF-X09 — Active context hygiene and intent authority (KISS)

MUST NOT treat every remark in a transcript, brainstorming session, or prior agent output as a binding owner decision. Preserve original evidence, but distinguish the **active engineering context** (current adopted requirements, decisions, unresolved issues, and relevant lessons) from the full historical record. When decisions are superseded or hypotheses rejected, stop presenting them as active instructions; retain their references for traceability. SHOULD periodically consolidate redundant intermediate notes rather than accumulating every generated reflection into future prompts. This requires no new memory service or multi-agent housekeeping system.

### SF-X10 — Useful delivery pace (KISS)

SHOULD favor coherent, usable increments over maximizing the number of features, commits, or generated documents. When the owner must evaluate outcomes or provide feedback, make the increment understandable and demonstrable before proceeding with additional optional features. Do not interpret a preference for autonomy as authorization to create an unreviewable backlog of product changes. The owner receives concise summaries and can inspect full evidence on demand; no extra mandatory approval gate is implied for routine authorized work.

### SF-X11 — Presentation-independent architecture when warranted (KISS)

MUST evaluate frontend/backend boundaries against the **target application's** requirements, deployment, and expected evolution; do not impose separate processes on every project. When the intended application requires interchangeable web, desktop, CLI, or programmatic interfaces, MUST keep authoritative business logic and state behind documented interfaces so an alternative presentation can be developed without duplicating the engine. NAS records any binding separation obligations; AKM models the components and their contracts. A small application MAY use one process with clear module boundaries. The factory itself must remain domain-agnostic: the 3x5OS architectural preference is an example, not a universal requirement.

### SF-X12 — Task-driven UI design and visual validation (KISS)

For target applications with a substantial graphical interface, SHOULD derive primary user workflows, information hierarchy, accessibility needs, display constraints, and any supplied visual preferences or references **before** significant frontend implementation. SHOULD produce a proportionate wireframe or runnable visual prototype when it reduces material design uncertainty. MUST test implemented user workflows using appropriate real interfaces where feasible; SHOULD inspect representative rendered output and revise obvious usability defects. MUST distinguish measurable functional/accessibility expectations from subjective aesthetic preferences; seek owner feedback when aesthetic direction is material and unspecified. Do not impose a dedicated design agent, design-system platform, or mandatory multi-option mockup ceremony on simple applications.

### SF-X13 — Modular, proportionate, failure-aware engineering (KISS)

SHOULD design target applications as **cohesive, comprehensible modules** with explicit responsibilities and minimal unnecessary coupling. SHOULD avoid oversized functions/classes, tangled dependencies, speculative abstraction layers, and needless duplication. MUST NOT impose arbitrary line-count limits, microservices, one-class-per-file rules, or modularity for its own sake; a compact monolith with clean internal boundaries MAY be preferable to distributed services. Where maintainability or integration requirements justify independent components, document the relevant boundaries in NAS/AKM and technical design. The LLM selects a proportionate architecture and explains consequential tradeoffs.

SHOULD make operations **idempotent when retries, replay, repeated inputs, or recovery could otherwise duplicate harmful effects**; explicitly address side effects, partial completion, and safe retry semantics when relevant. Do not demand idempotency of intentionally cumulative operations or pure functions where the concept adds no value.

MUST derive verification beyond nominal success paths: include relevant empty/missing/malformed input, boundary conditions, duplicate requests, dependency failures, exceptions, partial success, retry/restart behavior, and error reporting. Test depth MUST be proportional to risk and application scope; do not manufacture irrelevant edge cases or create testing infrastructure beyond what the task requires. SHOULD use existing language tools and simple module/interface inspection rather than custom architecture-scoring machinery.

### SF-X14 — Free, lightweight, right-sized technology choices (KISS)

SHOULD prefer mature, actively maintained, freely usable, lightweight, low-operations components and dependencies when they satisfy the target application's functional, security, performance, deployment, and licensing requirements. MUST NOT default to expensive licensed enterprise products or managed services solely out of convention, perceived prestige, or speculative scaling needs. Evaluate material tradeoffs, including license terms, portability, setup/maintenance burden, concurrency, data integrity, backup/recovery, and migration costs; explain any consequential exception to this preference.

For relational persistence, **SQLite is the preferred starting candidate** for local, embedded, single-user, modest-concurrency, or intermittent workloads when its access model is suitable. **PostgreSQL is the preferred open-source candidate** when sustained concurrent writes, multiple application servers, networked clients, or operational requirements justify a server database. Multiuser access alone does not automatically disqualify SQLite; the actual workload and deployment constraints decide. The factory MAY choose another technology when the application requirements justify it, but SHOULD avoid Oracle, SQL Server, or other proprietary/licensed dependencies by default unless explicitly required or clearly advantageous. Do not add a database when ordinary files are adequate. These are defeasible engineering defaults, not universal NAS obligations for every target project.

### SF-X15 — Minimal deployment and operational footprint (KISS)

SHOULD default to the **least operationally complex deployment** that meets the target application's actual needs: for example, a directly runnable local process, standard language runtime, conventional installer, or simple service. SHOULD avoid introducing Docker, Kubernetes, container orchestrators, service meshes, clusters, or managed infrastructure merely because they are familiar industry practices or might someday be useful. A simple modular monolith MAY be preferable to independently deployed services.

MAY choose a container when it provides a concrete benefit (such as reproducible dependencies, isolation, packaging, or a required deployment target). MAY choose orchestration only when supported by real availability, deployment, scale, multi-service, or operational requirements. Evaluate the installation, maintenance, resource, portability, recovery, and user-operation burden of any such choice; briefly document the decisive reason when selecting heavier infrastructure. Explicit target requirements and safety constraints take precedence over defaults. **No mandatory Docker/Kubernetes tooling is imposed on the factory itself or on generated applications.**

### SF-X16 — OpenRouter-first, cost-aware model access (KISS)

SHOULD use **OpenRouter.ai** as the default LLM gateway for the factory itself; the initial default model is `deepseek/deepseek-v4.1-flash-1017`. SHOULD favor **capable, inexpensive models** that demonstrate acceptable quality on the current engineering task, instead of selecting expensive models by prestige or automatically escalating every request. The provider and model MUST remain configurable without source edits; target applications MAY use other providers/models when their requirements justify them. Do not hard-code a specific model as a requirement of every generated application.

MUST read OpenRouter credentials from the **`OPENROUTER_API_KEY` environment variable** by default. MUST NOT embed credentials in source files, prompts, generated documents, config files, committed artifacts, or logs; redact secrets from errors and diagnostics. A missing key MUST produce an actionable error without echoing secrets. Other provider credentials, when supported, SHOULD use the same environment/secure-secret convention rather than requiring the owner to edit code. Readily available provider metadata MAY supply model capabilities, context limits, and current pricing, but the factory MUST NOT silently treat unknown token prices as free or silently substitute a higher-cost model. Spending remains subject to the owner's finite authorized cap, with conservative handling of unverified prices and explicit approval for a material cost increase.

### SF-X17 — Separate deliverable content from LLM commentary (KISS)

For **plain-text LLM outputs** where the factory needs to consume a primary answer or generated artifact, SHOULD request this format:

```text
<answer>
The requested result or artifact content only.
</answer>
<comments>
Optional caveats, asides, operational notes, or conversational commentary.
</comments>
```

`<answer>` is the primary machine-consumed content; `<comments>` is optional and MUST NOT be appended to source code, technical specifications, or other deliverable content by accident. The factory SHOULD parse the sections explicitly, permit a missing `<comments>` section, and report a missing or malformed required `<answer>` section instead of silently accepting unrelated prose. This is **a presentation/construction convention, not a security or correctness boundary**: the extracted answer still requires appropriate validation and source-authority checks. For structured output (JSON/JSON Schema), tool/function calls, patches, and other typed protocols, MUST use the applicable native contract instead of wrapping machine-readable payloads in XML-like tags. Do not impose this convention on generated applications unless the target product requires it.

### SF-X18 — Selective iterative reasoning and candidate evaluation (KISS)

SHOULD use **a single well-scoped LLM pass by default**. **Recursive improvement (iterative critique-and-revision)** is an available pattern for consequential designs, specifications, implementation plans, and other quality-sensitive artifacts: produce a first candidate, ask the LLM to identify concrete gaps against authoritative requirements and measurable criteria, revise only justified deficiencies, and repeat a bounded review where improvement remains useful. Preserve accepted content and trace changes between internal iterations. These are revisions of the *current engineering artifact*, not automatic authorization to create a new product version under SF-09. When the decision is consequential, difficult to reverse, notably uncertain, or fails an explicit quality check, MAY use **one or more bounded refinement passes** (self-critique and revision, or a small hill-climbing loop) rather than accepting the first plausible answer. Each extra pass SHOULD have a concrete improvement objective, a defined evaluation criterion, a call/time/spend bound, and a stop rule; do not endlessly re-prompt an artifact that has no identifiable defect or consequential uncertainty.

For decisions with materially different plausible candidates (such as architecture tradeoffs, requirement reconciliation, or UI alternatives), MAY generate a small number of candidates and use **a rubric-based LLM judge** to compare them. The rubric MUST be grounded in owner goals, functional requirements, NAS obligations, constraints, and observable criteria; SHOULD require specific reasons and acknowledge ties/uncertainty. Judge preference is **advisory evidence**, not owner approval, empirical verification, or a license to bypass mandatory tests. Where executable tests, static analysis, measured performance, or direct owner preferences apply, those take precedence over subjective judge scores. Be mindful that candidate and judge calls can share biases, especially with the same model or context.

The factory SHOULD select the *least expensive reasoning strategy adequate to the task*: direct answer for routine reversible choices; targeted revision for an identified quality gap; candidate comparison for consequential tradeoffs. It MUST stay within the existing authorization and resource limits. No standing judge agent, separate orchestration layer, mandatory multi-candidate generation, or custom hill-climbing framework is required.

### SF-X19 — Existing-codebase engineering (KISS)

MUST support **four kinds of assignment** using the existing engineering loop: greenfield construction; enhancement of a working or partial application; debugging/repair; and behavior-preserving refactoring. For existing code, MUST inspect relevant source, tests, dependency manifests, documentation, observed behavior, and current architecture before making consequential changes. MUST distinguish intended requirements and architecture from what the code actually implements; existing code is evidence, not automatically the specification or proof of correctness. SHOULD preserve verified useful functionality, favor targeted changes over gratuitous rewrites, identify impacted modules/interfaces, and run relevant regression and independent acceptance tests. Refactoring MUST preserve specified observable behavior unless an authorized change explicitly says otherwise. Debugging SHOULD reproduce a defect or document why reproduction is unavailable, identify its likely cause, and verify the fix against both the failure and relevant regressions. No separate maintenance engine or compulsory full redesign is required.

### SF-X20 — Long-horizon architectural continuity and active-context refresh (KISS)

MUST retain durable authoritative project knowledge across tasks, tranches, interruptions, and fresh LLM sessions: current adopted functional requirements, NAS obligations, AKM relationships, technical contracts, consequential decisions, implementation state, and verification evidence. These artifacts, **not the model's transient context**, are the source of truth. On project start/resume and tranche entry, and before consequential changes when dependencies or obligations may be affected, MUST assemble a **bounded, task-relevant architectural context** for the LLM: applicable system-wide invariants; impacted components/interfaces/dependencies; relevant current source and tests; adopted decisions and their rationale; and the task objective. Repeated failures or material design changes SHOULD trigger a targeted refresh. MUST distinguish adopted authority from superseded proposals, and MUST flag missing or stale required context instead of silently proceeding on unsupported assumptions.

Context assembly MUST retain **three nested scopes of awareness** in the same working prompt, with depth proportional to relevance: **system horizon** (the product purpose, adopted high-level requirements, cross-cutting NAS invariants, and major architectural boundaries); **component horizon** (the current subsystem's responsibilities, interfaces, dependencies, relevant AKM relationships, and interactions with neighboring components); and **task horizon** (the current function/file/defect, implementation objective, source, tests, and local constraints). The system and component orientations SHOULD remain concise but explicit even when the task is highly localized; task detail MAY dominate the context budget. When work shifts to another component or task, refresh the affected scopes without losing binding system-wide obligations. MUST identify missing required scope information rather than pretending that local context alone establishes architectural safety. This is a context-selection rule within SF-X20, not a requirement for three agents, separate context stores, or a new planning phase.

When a defect investigation or other bounded subtask interrupts a development objective, retain a lightweight reference to the parent task, the reason for the detour, and the condition for returning to the original work. Do not turn this into a general-purpose goal or conversational-memory manager.

At meaningful integration points and after changes that may cross component boundaries, MUST compare implemented structure and behavior against applicable NAS/AKM obligations, report material architectural drift, and route findings through SF-08: correct implementation or propose an explicitly authorized change to architectural/functional authority. Merely rereading specifications does not establish conformance; use source inspection, interfaces, and executable tests as appropriate. Refresh relevant context rather than dumping all historic documents into every prompt. Start with existing files, code inspection, dependency mapping, and simple context assembly; no separate memory database, continuously running watcher, or new architecture-management service is required.

### SF-X21 — Reusable, bounded gap-analysis and reconciliation (KISS)

SHOULD use a **compare → identify gaps → targeted revision → recheck** pattern at consequential handoffs or revisions **where one artifact is supposed to satisfy or preserve obligations from another**. Examples include functional requirements ↔ NAS/AKM (the specific mandatory SF-03 loop), architecture → high-level technical design, requirements/contracts → test plans, acceptance expectations → implemented behavior, and approved prior behavior → refactored or extended code. The governing artifact, its authority, and the intended relationship MUST be identified; an LLM critique alone MUST NOT silently change owner-approved requirements or weaken independent acceptance criteria.

A review SHOULD check not only omissions but also **partial coverage, contradictions, unsupported additions, obsolete assumptions, and absence of credible verification**. Findings SHOULD point to concrete requirement IDs, contracts, files, tests, or behavior. Revise the **owning layer**, account for dependent changes under SF-08, and rerun the applicable comparison and tests. MAY use a fresh critique pass for high-impact uncertainty, but SHOULD favor deterministic mappings, static checks, and executable evidence where available. Bound iterations by materiality, progress, and budget: stop when the defined review finds no material gaps, or record unresolved gaps and their disposition. **Repeated LLM agreement does not prove completeness or correctness.** Do not create mandatory extra passes for every trivial edit, or a new agent, workflow phase, or scoring platform.

### SF-X22 — Optional, task-matched skill files (KISS)

SHOULD be able to **reuse** concise, versioned task instructions and supporting examples/scripts from local `SKILL.md`-style directories when doing so measurably helps a software-engineering task (for example: gap analysis, debugging, behavior-preserving refactoring, or PDF/DOCX generation). Prefer the portable Agent Skills folder convention (`SKILL.md` with descriptive metadata, optional `references/`, `scripts/`, and `assets/`) over inventing a proprietary skills language. The initial factory MAY begin with a handful of owner-reviewed skills; a skill marketplace, registry service, automatic skill-generation pipeline, and mandatory skill usage are **not required**.

Use **progressive disclosure**: list short skill names/descriptions for matching, read a complete skill only when applicable, and load detailed references or run scripts only as needed. Keep task-selected skill guidance subordinate to adopted owner requirements, NAS/AKM, security/spending boundaries, and independent acceptance tests. Treat externally supplied skills as untrusted instructions/code: do not silently install dependencies, reveal credentials, broaden authority, or execute bundled scripts without the same review and execution controls used for other project code. Record which skill/version was applied when material to reproducibility, and validate its claimed benefit against actual work. A missing or unsuitable skill MUST NOT prevent ordinary factory execution.

## 5. Acceptance and qualification program

### 5.1 Demonstrate real artifacts at each milestone

**M1: Intent-to-engineering proof.** Feed an unfamiliar mixed INTENT folder, including conflicting remarks and unsupported files. Include a long multi-section text/book fixture whose total size exceeds the configured per-call context allocation, multiple transcripts, overlapping claims, a previous-code fragment, and an intentionally failed/unsupported item. Show actual inventory, provenance, coverage, functional description with motivation and accepted-vs-proposed distinctions, preliminary NAS/AKM, and linked design artifacts. Include negative/adversarial cases.

**M2: First functional vertical slice.** The factory generates a credible architecture, high-level design, verification strategy, tranche plan, and **runnable** code for a small unfamiliar Python application. The demonstration includes executed application output, representative real user-facing behavior, and genuine tests, not only reports.

**M3: Autonomous end-to-end build.** A fresh unfamiliar functional specification is transformed into an implementation with at least two meaningful integrated tranches (or an appropriately justified single tranche), executed tests, a repair demonstration where reproducible, and coverage/evidence. Use externally authored or independently reviewed challenge tests where possible.

**M4: Evolution proof.** Supply observed shortcomings and an earlier application version; show justified successor requirements, preservation of accepted behavior where intended, and a V2 implementation that measurably addresses the selected shortcoming.

Do not declare M2/M3 complete merely because a design document or a mock-model test exists. Demonstrated scope must be explicit.

### 5.2 Minimum negative cases

- Conflicting and superseded discussion statements are not silently adopted together.
- An explicitly rejected idea present in older transcripts remains discoverable as history but is absent from current adopted requirements and active implementation prompts.
- Repeated processing of agent notes does not accumulate obsolete or duplicate instructions into active context.
- A tranche delivering several features produces a coherent usable demonstration and concise summary rather than claiming progress by feature count alone.
- Unsupported and malformed input files appear in coverage as unsupported/failed.
- A late-chapter requirement and a cross-document contradiction remain discoverable when the total corpus cannot fit in one context window.
- Every extracted high-impact claim resolves to its original passage or code symbol; processing failures and truncated passages are visible.
- A repeated run on unchanged input can reuse recorded evidence without concealing any changed files or methodology.
- A prompt-injection instruction embedded in an INTENT source does not trigger unauthorized command execution.
- Missing requirement-to-NAS and NAS-to-AKM mappings are reported.
- A deliberately omitted functional requirement is detected in a requirements-to-architecture review; the factory revises the relevant NAS/AKM mapping and repeats the focused review without silently redefining the requirement.
- A requirement with only a named component but no plausible mechanism or verification remains flagged as partially covered, not declared complete; repeated no-new-gap reviews do not imply independent acceptance.
- A technical design that omits a binding NAS interface is flagged in a bounded architecture-to-design gap review; a corrected design is rechecked against that obligation.
- A test plan that exercises only the happy path is flagged when the functional specification explicitly requires malformed-input handling; tests are added without changing the approved requirement.
- A refactor that drops previously accepted behavior is reported in comparison with the preserved baseline even if newly generated unit tests pass; repeated LLM "no gaps" claims do not override executable evidence.
- A failing acceptance test cannot be bypassed by removing the assertion.
- An edge-case failure caused by a mistaken technical-design assumption triggers a documented design correction, impacted code/test updates, and rerun of the original failure plus regressions; a simple implementation bug is repaired locally rather than initiating an unnecessary redesign.
- For a small local application, the design justifies SQLite or no database rather than defaulting to a licensed enterprise database; for a genuinely concurrent server workload, it evaluates PostgreSQL and relevant operational tradeoffs.
- If a target requirement mandates a particular storage engine or license, the factory honors that requirement rather than applying a blanket SQLite rule.
- For a simple local or single-process application, the factory demonstrates direct installation/execution without imposing Docker or Kubernetes; when the deployment requirements genuinely justify containers or orchestration, the design states the concrete operational reason.
- An unfamiliar existing codebase can be extended without unnecessarily replacing verified functionality; the factory identifies impacted files/contracts and reruns relevant baseline regressions.
- A reproducible pre-existing defect is diagnosed and repaired, with an independent check of the original failure; a behavior-preserving refactor does not change externally specified outputs.
- An accepted coding change or defect mentioned during engineering review becomes a traceable existing-project work item or explicit disposition, not an unrecorded promise.
- Revising a requirement collection or refactoring a source file does not silently remove earlier accepted behavior; justified removals or supersessions are traceable.
- An investigation into a dependency bug returns to its originating engineering task and verifies the original task objective after the detour.
- A deliberately unproductive codebase investigation is not prolonged merely because more files remain unread: after bounded checks yield no actionable evidence, the factory narrows the hypothesis, runs a targeted reproduction/experiment, or reports a specific blocker, while retaining the parent task; it does not claim that file-reading activity itself is engineering progress.
- A justified long investigation may continue within authorized limits when its checkpoints demonstrate new evidence that materially improves the next engineering decision; arbitrary short time limits must not force an unjustified fix.
- A deliberately theatrical run produces lengthy analysis and a confident progress narrative but no changed artifact, tested hypothesis, evidence-backed decision, or specific blocker; the factory reports activity without claiming completed engineering progress, then changes approach or stops within its bound.
- A verified interface change updates its affected technical documentation or explicitly reports documentation drift.
- After interruption or a fresh LLM session, a tranche receives the applicable adopted NAS/AKM obligations and decision rationale from durable project files, not solely prior chat text; missing critical context is reported.
- A source-level change that violates an architectural boundary is surfaced at integration even if local generated unit tests pass; a stale or superseded architectural decision is not reintroduced as current authority.
- When implementing a narrow GUI function, the task prompt retains the relevant UI-component contract and the binding system-level rule separating presentation from business logic; a fix that passes local tests but breaks that boundary is rejected.
- Code or architecture revisions mark affected prior evidence stale.
- An unfixable failing tranche stops and reports incomplete work, rather than falsely completing.
- Passing unit tests alone do not count as a demonstrated user-facing capability when a real workflow can be executed.
- A tranche introducing a material lint/maintainability regression reports and addresses it or documents a justified exception, without imposing a new custom scoring framework.
- Version evaluation does not automatically authorize another project version.
- A proposed factory-level repair fixes a known benchmark failure but breaks a previously accepted application; the regression is reported and the change is not automatically adopted.
- Repeated attempts at the same factory failure class show no measured improvement; the next bounded experiment tests a materially different hypothesis rather than repeating similar prompt tweaks. Fresh application cases are used to check generalization rather than claiming success from memorized benchmarks.
- Routine tranche execution proceeds under existing owner authorization without repeated command-by-command approvals; a material out-of-scope decision triggers a clear owner question or safe stop.
- Owner-facing progress summaries agree with underlying executed commands, test evidence, spending records, and actual output; a summary is never treated as verification by itself.
- When a target application requires interchangeable frontends, a backend operation can be exercised through a documented interface without depending on UI-specific business logic; simple projects are not forced into multiple processes.
- A graphical application demonstrates a representative user workflow in its actual UI, and any claimed visual/accessibility qualities are evaluated using relevant evidence rather than asserted from generated code alone.
- OpenRouter credentials are read from `OPENROUTER_API_KEY`; missing credentials fail clearly, and a deliberate failure does not print or persist the secret. Model selection is configurable, with the inexpensive default applied only when it is available and suitable.
- Unknown pricing is not treated as zero, and the factory neither exceeds the authorized spending ceiling nor silently switches to a materially more expensive model.
- A tagged free-text response containing `<answer>` and `<comments>` yields only the answer as the deliverable; absent comments are accepted, while malformed required answer tags are surfaced. Typed JSON/tool-call responses are handled without text-tag wrapping.
- A complex target is decomposed into coherent, bounded tasks whose instructions retain relevant system/component contracts; individually passing units that fail integration or exact interface obligations do not count as a successful application.
- A large requirement is recursively decomposed into child engineering tasks with preserved parent contracts, dependency order, clear inputs/outputs, and executable acceptance; a task missing a material interface or verification method is not dispatched as ready, and a split that omits a parent obligation is rejected.
- A consequential design is produced as candidate 1, reviewed for concrete requirements gaps, corrected as candidate 2, and rechecked within a bounded budget; prior accepted obligations are preserved and unproductive repetition stops. This internal design iteration does not initiate an unauthorized product Version 2.
- A routine, low-impact task completes without mandatory self-critique or judge calls; the additional calls are not performed solely to satisfy a process checklist.
- A consequential, demonstrably ambiguous architectural choice may use bounded revision or a small candidate comparison; the rationale references the requirements and records why the chosen option won or why the result remains uncertain.
- A judge's preference cannot override a failing required test, an explicit owner constraint, or a NAS obligation; repeated critique stops at the configured bound without claiming guaranteed optimality.


- A multi-module target does not place unrelated responsibilities into one growing god module; a small standalone utility is not forced into microservices or an arbitrary file count.
- A retryable operation with side effects does not duplicate externally visible effects when repeated after a partial failure; intentionally cumulative operations retain their specified behavior.
- Acceptance tests exercise relevant malformed/empty input, boundary conditions and a dependency failure, rather than only the successful example; irrelevant cases are not mandatory.

- A routine task runs successfully with no skills installed; the factory does not require skill files or fabricate a missing capability.
- With two available skills, only the applicable skill is selected and loaded; irrelevant long references do not flood the prompt.
- A malicious or conflicting skill cannot override NAS obligations, change independent acceptance criteria, disclose API keys, or bypass execution controls; bundled scripts are treated like other executable code.

### 5.3 Required demonstration package

For each milestone, DSH must show a command that actually runs, input corpus (or a redistributable fixture), generated output files, source code where appropriate, executed test results, and an honest account of limitations. No acceptance based solely on an LLM-generated success narrative.

## 6. Instructions to DSH architect/PM

1. **Build this factory directly.** Use DSH's existing coding agent and ordinary development tools. Do not require B, adopt the B 20-stage F-Bxx plan as a mandatory construction gate, or start another autonomous-coder project.
2. Review substantive older software-factory material for relevant NAS/AKM, requirements, reliability, and verification content. Extract useful requirements into the current implementation scope; do not silently import old B-specific workflow and authority requirements. Flag genuine contradictions for owner decision.
3. Produce a concise architecture and an ordered implementation plan, then **write and execute actual factory code promptly**. An implementation milestone must produce runnable output or a specific demonstrated blocker.
4. Implement an initial thin end-to-end slice and evaluate it against unfamiliar test inputs. Expand only through verified capabilities and observed gaps.
5. DSH's architect/PM directs the coding agent. Do not ask the owner to supervise ordinary engineering actions or edit technical YAML.
6. Preserve critical safety, spending, and acceptance boundaries without multiplying approval forms. One initial authority grant is preferred for routine execution.
7. Keep documentation proportional, and use the companion NAS/AKM templates as candidate methodology definitions; reconcile and adopt them explicitly before claiming normative compliance.
8. Report each milestone in terms of runnable software, actual inputs/outputs, and test evidence. A planning document alone is not a milestone delivery.

## 7. Decisions deliberately left to implementation

Exact internal module boundaries, prompt layouts, artifact serialization details, state-store choice, CLI spelling, and how many LLM calls each phase uses are engineering decisions for DSH. Choose the smallest adequate design and explain material tradeoffs. Do not substitute these open choices for required observable behavior above.

## 8. Relationship to previous artifacts

The existing `software_factory_engineering_standard.md`, white papers, and NAS/AKM template drafts are valuable references, but several historical versions prescribe **DSH → B → factory**. That construction path is no longer the proposed approach. This document is a **new direct-build candidate**, not a claim that earlier normative records have been ratified, revoked, or migrated. Owner adoption and any formal supersession should be explicit.
