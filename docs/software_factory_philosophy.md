# From Intent to Working Software
## A philosophy of knowledge-driven, iterative autonomous software engineering

**Status:** Proposed methodology essay, 2026-12-05. Not an implementation claim or governing specification.

## The problem we are trying to solve

Software projects rarely begin with a polished specification. They begin as conversations: a user describing a frustration, an engineer proposing an approach, an essay articulating a vision, a prototype revealing a flaw, or a transcript containing several mutually incompatible ideas. The knowledge needed to build a system exists, but it is scattered across documents of unequal authority and quality.

An autonomous software factory should bridge the distance between that imperfect human material and a usable application. Its job is not merely to produce code from a prompt. It must reconstruct intent, make engineering decisions, implement a design, verify behavior, and help the owner learn what should be built next.

This is a general-purpose methodology. It must not assume that every project is an AI operating system, a web application, or even a Python program. The product's domain and constraints come from its inputs. The initial implementation of the *factory* may support a deliberately limited target envelope, but it must describe that limitation accurately.

The goal is an operational system: one that can take an unfamiliar, imperfect set of materials and deliver functioning software with evidence of what it does and does not satisfy.

## 1. Motivation is an engineering input

A functional specification should begin with *why*: the pain to be relieved, the people served, the intended use, desired outcomes, constraints, and reasons existing approaches disappoint. These are not inspirational prefaces. They supply context for interpreting ambiguous requirements and assessing design tradeoffs.

A requirement such as “generate an architectural document” can be met superficially by emitting a plausible file. But if the motivation is to reduce architectural drift, the useful outcome is a mechanism connecting obligations, design decisions, implementation, and tests. A system that produces the document but never uses it has satisfied the words while missing the purpose.

Motivation must not silently override an explicit, approved requirement. It informs judgment; it does not replace authority.

## 2. Raw project knowledge is evidence, not automatic instruction

Brainstorming transcripts, white papers, books, prior code, and test logs are raw material. They contain facts, intentions, hypotheses, proposals, counterexamples, jokes, abandoned plans, and sometimes outdated decisions. Their contents are not equally authoritative.

The first engineering responsibility is therefore **intent reconstruction**. The factory inventories what it received, identifies what it could and could not read, extracts candidate claims and requirements with provenance, and reconciles apparent duplicates and contradictions. It distinguishes accepted decisions from alternatives, assumptions, and rejected ideas. It does not promote every sentence in a transcript into a binding requirement.

When the source material is inconclusive, the factory should make and label low-impact assumptions, conduct inexpensive experiments where possible, and request owner decisions only when ambiguity threatens material scope, safety, cost, or architectural correctness. It should not interrogate the owner about hundreds of minor details.

The resulting **Functional Description** (or Functional Specification) describes motivation, intended users, desired outcomes, capabilities, nonfunctional requirements, boundaries, acceptance criteria, provenance, assumptions, and unresolved questions. It is the bridge between informal exploration and engineering authority.

### Working with very large, heterogeneous corpora

Hundreds of files or a book-length manuscript cannot be understood reliably by pasting everything into one model request. The factory first creates a complete inventory, then reads sources in structure-aware, bounded units and extracts *atomic, cited evidence*. It preserves the primary source and locations so future reconciliation can return to the original passage instead of trusting an earlier summary. A book chapter, a transcript turn, and a function in an earlier codebase are different evidence shapes; they need appropriate segmentation and authority treatment.

Reconciliation operates across the corpus, not only within each document: a later discussion may reject a proposal in an earlier chapter, while code may prove only that a prior attempt implemented it. Neither file order nor authorial tone alone confers binding authority. Extraction coverage and unprocessed portions must be visible. A second, bounded pass may search specifically for missed high-impact material. This is evidence-preserving synthesis, not the claim that a language model can guarantee perfect recall.

The first working implementation can support plain text, Markdown, structured text, and selected code files. Support for PDF/DOCX books and complex binary or scanned assets should be added through tested adapters, not promised without evidence.


## 3. Architecture is a set of accountable decisions

The Functional Description feeds architecture synthesis. We propose two complementary representations:

- **NAS — Normative Architecture Specification:** what the system and its constituent parts *must* satisfy: constraints, invariants, behavioral and interface obligations, trust boundaries, recovery rules, and verifiable conformance conditions. Only adopted obligations are binding.
- **AKM — Architecture Knowledge Model:** what is known, proposed, and observed about the architecture: components, responsibilities, interfaces, dependencies, decisions, alternatives, rationales, risks, and links to evidence.

NAS is predominantly normative; AKM is predominantly explanatory and relational. They are not duplicate prose reports. An obligation in NAS should map to elements of AKM responsible for satisfying it, and to evidence capable of demonstrating whether it has been implemented.

The factory must be able to say: “This is required,” “these components are intended to satisfy it,” “this code implements those components,” and “these tests and observations support this particular claim.” Missing links and uncertain claims must remain visible.

Neither NAS nor AKM is an immutable oracle. New evidence can invalidate a proposed design. But revising architecture is not the same as silently changing the owner's requirements. A design correction can be routine; a material change of intended behavior requires authority.

## 4. Refine at two altitudes

The factory first creates a whole-system architecture and high-level technical design: principal components, technology choices, interfaces, data ownership, deployment expectations, quality attributes, and risky assumptions. It also establishes a verification strategy tied to functional and architectural acceptance conditions.

Only then should it construct the **tranche plan**: one dependency-aware implementation plan whose earliest increments demonstrate useful behavior and expose high-impact technical uncertainty. A “foundation” is not necessarily a pile of infrastructure. Frequently, the best foundation is a *walking skeleton*: the smallest end-to-end path that proves the chosen architecture can carry a real request from input to useful output.

Detailed function-by-function design should be elaborated **just in time for the current tranche**, not exhaustively for the entire application before the first code is written. Early implementation will teach us things that make premature low-level detail wasteful or incorrect.

For each tranche, the factory defines low-level contracts, relevant executable tests, ordered implementation steps, code changes, and observable acceptance evidence. Then it builds, tests, diagnoses, repairs, integrates, and verifies the tranche before proceeding.

## 5. Verification begins with intent, not with code

A test that merely confirms what the generated code happens to do is weaker than one anchored in a requirement. Acceptance expectations belong alongside functional requirements. The higher-level verification strategy is established before detailed construction planning. Concrete tests for a tranche are prepared before its implementation whenever practical, kept distinct from the coding model's incentives, and revised only for justified, recorded reasons.

Verification has three layers:

1. **Structural:** artifacts and references are well formed and traceable.
2. **Semantic:** requirements and architectural claims are internally coherent and faithful to approved intent.
3. **Empirical:** executed software demonstrates observable behavior.

Passing generated tests is evidence, not proof of total correctness. Independent challenge cases, negative tests, real sample inputs, and owner evaluation matter. A system must not declare completion because an LLM says “done” or because its own easiest tests pass.

## 6. Feedback flows backward as well as forward

This is not a seven-document waterfall. Execution will uncover mistaken assumptions, missing contracts, bad architectural choices, and occasionally wrong tests. The factory must attribute the defect to the appropriate level.

Before implementation planning, the factory should deliberately challenge the architecture against its adopted functional requirements: which requirements lack an owner, a mechanism, a contract, or an intended verification? Correct the gaps and repeat a bounded, focused review until no material gaps are identified, retaining any unresolved issues explicitly. Review in the opposite direction too: architecture elements that have no requirement or sound technical justification may be unnecessary complexity. This is a useful iterative LLM design pattern, not proof of completeness and not a new process stage. Real acceptance evidence remains decisive.

An implementation bug prompts local repair. A broken interface assumption may require a low-level design change. A fundamental architectural conflict may require NAS/AKM reconsideration and an impact check on already accepted work. A contradiction in owner intent requires escalation rather than fabricated reconciliation.

Every consequential upstream change should identify which downstream artifacts, code, or prior test evidence may now be stale. Rebuild only what is affected when feasible; don't restart the entire project for a small correction or pretend nothing changed.

## 7. Tranches and versions are different loops

A **tranche** is an increment within the development of a particular version. It expands a coherent application while preserving its goals and governing requirements.

A **product version** is an opportunity to reconsider whether those goals and requirements were right in the first place.

Version 1 may meet its acceptance criteria and still disappoint its users. Perhaps the workflow is awkward. Perhaps the design is too expensive, its outputs unhelpful, or the owner discovers a need that was not captured in the original conversations. The factory must preserve actual observations, owner feedback, experiments, and lessons learned. These are inputs to a proposed Version 2—not automatic authorization to rewrite Version 1.

Prior source code is also relevant evidence: it shows an implementation that existed, not necessarily an endorsed specification to reproduce. A previous prototype can be studied, reused selectively, replaced, or rejected based on evidence.

This is the larger product-evolution loop:

**Intent → Functional Description → NAS/AKM → Technical Design → Tranches → Executable Product → Evaluation → Lessons → Revised Intent → Next Version.**

The next version is a deliberate new attempt, not an endless repair cycle disguised as progress. The owner decides when a version is acceptable to evaluate and when a successor effort is justified.

## 8. Autonomy means making bounded decisions

A factory that asks permission at every step is not very autonomous; one that changes requirements or executes dangerous commands without permission is not trustworthy. Good autonomy operates between those extremes.

Routine technical choices, safe assumptions, test generation, implementation, and bounded repairs should proceed within explicit scope, workspace, time, and spending limits. High-impact ambiguity, destructive operations, conflicting binding requirements, and scope changes require authorization. The factory should show the owner concise decisions, not internal administrative machinery.

Reasoning itself must be bounded. A second extraction pass or architectural critique is justified when it discovers specific omissions or inconsistencies. Endless “reflection” without measurable improvement is not engineering progress.

## 9. Observable progress is the controlling measure

Specifications, NAS/AKM artifacts, plans, and tests are valuable intermediate outputs. They are not substitutes for delivered software.

Every meaningful tranche should produce an observable improvement; every completed version should be runnable and evaluable. The factory must distinguish: planned, implemented, tested, verified in a stated scope, and accepted by the owner. It should report partial progress honestly when blocked.

This principle guards against a familiar failure mode in autonomous development: weeks of increasingly elaborate governance and documents, with no application a human can actually use. Sophisticated documentation should earn its place by helping the system build and verify better software.

**Anti-pattern: Performative Activity Theatre (PAT).** Generating an impressive trail of analysis, file inspections, plans, and reassuring updates can create the *appearance* of engineering progress without changing what is known or delivered. The remedy is not to ban investigation or demand code changes for every task. It is to distinguish effort from outcomes: demonstrable functionality, reproducible evidence, an evidence-backed engineering decision, or an actionable blocker tied to the original objective. At a checkpoint, if the factory can describe only what it did—not what it established or advanced—it should change strategy or stop within its authorized limits. This is a name for the existing SF-X03 discipline, not a new management process.

**Investigation must earn its continuation.** A deep dive into unfamiliar source or architecture begins with a specific question, an observable decision or test it is meant to enable, and a proportionate effort bound. At lightweight checkpoints, ask what new evidence changes the next action. Reading more files is not inherently progress. When the answer is sufficiently supported, shift to a reproducing test, targeted experiment, code change, or engineering decision. If inspection stops yielding useful evidence, narrow the search or record a concrete blocker. Preserve the originating development task throughout; do not confuse temporary debugging archaeology with the goal. Complex investigations may run longer when evidence warrants it and budgets permit. No new agent or investigation platform is necessary.

## Practical engineering discipline: keep it simple

A software factory must avoid replacing human development with an automated bureaucracy. Plan proportionately: a difficult-to-reverse interface or schema deserves more scrutiny than a reversible detail. Deliver each tranche through actual execution and inspection of representative behavior, not just a narrative of success or a green unit-test count. Use established formatters, linters, and simple maintainability checks to prevent code quality from quietly deteriorating across tranches; do not create a new scoring platform. Capture concise, evidence-backed lessons for future tranches and product versions. The measure of progress is working capability and reduced uncertainty, not the volume of artifacts produced.

## Operating philosophy: keep the owner near the loop

The owner should be able to supply an INTENT folder, authorize the workspace and resource boundaries once, and let the factory perform routine engineering without repeated prompting. The factory reports what it *actually* built and ran, in concise milestone summaries backed by inspectable evidence. It interrupts for consequential choices, genuine ambiguities or blockers, not for every tool call. A second LLM dedicated to narrating tool use, a dashboard, or a multi-agent team is not a prerequisite.

The factory adapts its engineering tools and test methods to the application being built, but this does not mean that it rewrites its own safety policies or grants itself new permissions. Flexibility belongs in **project design and verification**; authority remains bounded. This is the useful portion of the “liquid software” and “human near the loop” ideas, applied without adopting a new infrastructure platform.

## Context hygiene and human-scale delivery

A repository of past discussions, agent notes, and rejected ideas is valuable evidence, but it should not become an ever-growing instruction prompt. The factory must distinguish **historical record** from **current engineering authority**. A superseded proposal remains available for provenance, while the active working context contains only the adopted requirements, relevant decisions, important uncertainties, and lessons that bear on the current task. This is disciplined consolidation, not deletion of history or an invitation to build a new memory platform.

Autonomous throughput is not inherently product value. Generating features faster than the owner can use or evaluate them can make the product worse. Deliver coherent, demonstrable tranches and short, truthful summaries. Seek owner input at genuine product evaluation boundaries without requiring approval for every routine action. Both principles help prevent an automated factory from drowning its own project in accumulated text and unexamined output.

## Presentation boundaries and visual design follow the product

A complex application may benefit from a presentation-independent functional engine, exposing stable contracts to web, desktop, CLI, or agent clients. This is an **architectural decision to justify**, not a universal mandate to create multiple apps or processes. The target project's functional requirements lead; NAS records applicable boundaries and AKM explains the participating components. The factory should not hardcode a particular application's architecture into every future product.

For visual products, layout should follow users' tasks, information priorities, and accessibility needs before aesthetic polish. Where useful, create a lightweight wireframe or UI prototype and inspect the actual rendered result while exercising real workflows. Style references and owner feedback can guide subjective visual choices. Do not generate a heavyweight design system just to satisfy a process step.

## Engineering defaults: modularity without ceremony

Prefer small, cohesive components that are easy to understand, test, and replace. Avoid sprawling god modules and tightly coupled layers, but do not equate modularity with many files, services, or abstractions. A well-structured single-process application is often simpler and better than a distributed one. Let the application's purpose, expected evolution, and integration needs determine the appropriate boundaries; NAS and AKM express consequential obligations and relationships.

Make effects safely retryable when retries and recovery are expected: idempotent operations, explicit partial-failure behavior, or a well-defined alternative when cumulative effects are intentional. Test not only success cases but also realistic malformed, missing, boundary, duplicate, and failure scenarios. Apply this discipline proportionately; simplicity means **neither overengineering nor ignoring predictable failure modes**.

## Right-sized technology choices and operating cost

Favor mature, free, lightweight tools that satisfy real requirements, rather than choosing heavyweight or licensed enterprise products by default. For storage, consider plain files when sufficient, SQLite for suitable embedded/local or modest-concurrency workloads, and PostgreSQL when genuine server-side concurrency or deployment needs warrant it. Multiuser does not automatically imply PostgreSQL; nor is SQLite universally adequate. The factory should consider actual workload, backup/recovery, license terms, operational burden, and the cost of later migration. These are informed preferences, not an excuse to override a target application's explicit constraints. Avoid speculative infrastructure and explain important departures from the default.

The same restraint applies to deployment. A directly runnable program or simple service is often sufficient; Docker and Kubernetes are **options**, not defaults. Containers may be justified by reproducibility or isolation, and orchestration by genuine multi-service or availability needs. The factory should choose them only when their benefits outweigh their setup, resource, maintenance, and operator burden. Do not make a simple local tool require cluster operations.

## Selective LLM design patterns: improve where it matters

One model response is often sufficient for a simple, reversible engineering choice. For consequential or uncertain work, a targeted second pass can expose missing assumptions and improve the result; a small hill-climbing loop or comparison of alternatives can sometimes be worthwhile. A rubric-based LLM judge may help articulate tradeoffs, but judges can be biased and cannot substitute for executable evidence or the owner's requirements. Apply these techniques **selectively**, with a concrete goal and bounded cost, time, and attempts. The purpose is better engineering decisions, not maximum deliberation or another agent architecture.

## Plateau escape for factory improvement (not a new factory subsystem)

A software factory can improve on progressively harder application builds, but repeated local adjustments may plateau or overfit familiar benchmarks. Distinguish fixing one generated application from improving a reusable construction method. Preserve the best verified factory baseline, compare candidate changes using independent acceptance, old regression cases, and fresh applications, and assess cost and owner intervention alongside correctness. When the same defect persists despite bounded, substantive repairs, test a materially different hypothesis (requirements/contract fidelity, decomposition, architecture, model, tools, or verification) rather than cycling through more of the same. Exploration is provisional until evidence justifies adoption; a worse-performing experimental branch must not silently replace the working baseline. Apply this using the existing engineering and evaluation process, without introducing self-modification machinery or a new optimization service.

## Archimedes Lever and recursive improvement: two complementary engineering methods

**Archimedes Lever ("defeat complexity in detail")** is the principle of breaking a large software problem into small, coherent, explicitly specified engineering steps that a bounded coding model can complete and verify reliably. Each step retains enough **system, component, and task** context to preserve interfaces, invariants, and integration. The aim is *manageable units of correctness*, not the smallest possible files, endless decomposition, or the false assumption that passing local tests guarantees a working whole.

**Recursive improvement** is a separate method for important engineering artifacts: draft a version, critique it against actual requirements and known risks, repair specific gaps, and recheck. Repeat when the next pass has a justified prospect of improvement; stop when there are no identified material gaps, progress stalls, or the authorized budget is reached. An LLM reporting "no gaps" does not prove completeness. Keep internal revisions to a design or plan distinct from a new, owner-authorized **product version**. Use these patterns selectively: they should increase independent acceptance and reduce rework rather than become Performative Activity Theatre.

**Recursive engineering decomposition** turns the Archimedes Lever into a task-readiness rule: split an engineering assignment only while its contracts, dependencies, inputs/outputs, or acceptance checks remain too large or ambiguous for reliable bounded implementation. Reconcile child tasks to their parent obligations and stop when further splitting would create more integration burden than value. Specify current-tranche leaves in detail; defer speculative leaf-level planning of later tranches. Failed implementations can feed back into decomposition, not only code repair.


## Existing-codebase engineering and long-horizon architectural continuity

A useful factory must work on software that already exists. Greenfield construction, feature enhancement, debugging, and behavior-preserving refactoring share the same intent-to-verification method, but begin with different evidence. For an existing codebase, inspect source, dependencies, tests, documentation, and observed behavior; distinguish actual behavior from intended requirements; reproduce defects where possible; and preserve verified behavior through focused changes and regression checks. A rewrite is an option to justify, not the default response to imperfect code.

Long development campaigns also require **architectural reorientation**. Functional requirements, NAS, AKM, consequential decisions, source code, and verification evidence remain durable in the project. At project resume and tranche boundaries, and when changes or failures warrant it, assemble the applicable architecture, cross-cutting invariants, dependencies, current code, and tests into a bounded working context for the LLM. This working context should simultaneously preserve **three nested horizons**: the **system** (product purpose and global obligations), the **component** (subsystem boundaries, interfaces and dependencies), and the **task** (immediate code, defect and tests). Keep the larger horizons concise while giving the active task more detail; local optimization must not quietly defeat component contracts or system-level invariants. Refresh the relevant horizons as work moves between tasks or subsystems. This is not an instruction to repeatedly reread the full corpus or to add an external memory system. At meaningful integration points, examine whether the implementation still honors the governing architecture; if not, fix the code or seek an authorized specification change. A current-looking specification alone is not evidence that the code complies.

## Reusable gap-analysis across engineering handoffs

An effective design practice is to compare a proposed artifact with the obligations it is supposed to satisfy, identify omissions or contradictions, make focused corrections, and review again. This is useful beyond functional requirements versus architecture: architecture versus technical design, requirements versus verification strategy, and established behavior versus a revised implementation all benefit from it. Review **in both directions** when useful: look for missing coverage and unnecessary additions. Make each review specific and bounded, preserve the authority of prior requirements, and use executable tests or observable results when possible. A final LLM pass finding no further gaps is a stopping condition for that review, **not proof that the software is correct**. Small changes need not trigger lengthy formal reanalysis.

## Optional, portable engineering skills without another framework

A small number of `SKILL.md`-style files can preserve repeatable engineering know-how: how to conduct a requirements-to-architecture gap review, diagnose a regression, refactor without changing behavior, or generate a particular document format. These are **task-specific playbooks**, not replacements for NAS/AKM, the factory's governing workflow, or independent acceptance. Prefer the open Agent Skills convention where useful: discover short descriptions, load an applicable skill on demand, and read supporting references or execute reviewed scripts only when required. An ordinary task should work without a skill. A skill is not proof of correctness, and externally obtained instructions/scripts receive normal trust, cost, and execution controls. Start with a few demonstrated helpful examples rather than building a registry, marketplace, or skill-synthesis subsystem.

## 10. Build the factory directly and keep its first implementation modest

The coding harness already available to the developer can construct the factory directly. A second bootstrapper is not a necessary dependency. DSH should treat this methodology as the product objective, use existing development capabilities, and deliver incremental factory software.

The factory's initial implementation can be a command-line tool using ordinary files, Git where useful, a configurable OpenRouter model, bounded filesystem and command execution, and straightforward execution records. It does not need a graph database, ontology platform, agent society, or custom workflow language to prove its first value. NAS and AKM are semantic methods, not demands for exotic infrastructure.

A compelling first demonstration is to feed an unfamiliar folder of inconsistent INTENT materials into the factory and obtain a provenance-backed Functional Description, preliminary NAS and AKM, and a thin executable downstream capability. A later, more demanding demonstration must show the factory constructing and testing an unfamiliar application end-to-end.

## Conclusion

The proposed software factory is not primarily a code generator. It is an **intent-to-product engineering system with two learning timescales**: the short loop of tranche implementation and repair, and the long loop of product evaluation and successor versions.

Its defining promise is to preserve the reasons behind a project while progressively converting uncertain human knowledge into architectural obligations, technical mechanisms, executable behavior, and honest evidence. It should think before coding, but its thinking must serve tangible delivery. Its success will be measured not by the length of its specifications, but by whether people can give it imperfect ideas and receive useful, working software that improves with experience.

## Lightweight model access and clean LLM responses

The factory should prefer an inexpensive, capable model over an unnecessarily costly one, with OpenRouter as its initial gateway and the chosen model configurable as providers evolve. Put API keys in environment variables rather than project files; do not confuse a cheap model with a model proven adequate for every engineering task. Changes in model choice and uncertain pricing must remain inside the owner-approved spending boundary. These are defaults for the **factory**, not compulsory technology choices for every application the factory builds.

For free-text LLM results, ask the model to put the deliverable in `<answer>...</answer>` and optional asides in `<comments>...</comments>`. Separate them before saving code or specifications so conversational filler does not contaminate deliverables. Use JSON, validated tool calls, and other native structured interfaces when their contracts are stronger or more appropriate. Response tags organize content; they do not validate its truth.

## Engineering continuity without AIOS machinery

For this software factory, the relevant lessons from persistent-context failures are narrow and practical: log accepted engineering work in the existing project work list, reconcile edits against previous requirements and verified behavior, preserve the parent task during a debugging detour, and update affected technical documentation when code changes. Do not generalize these into autonomous conversational memory, broad goal management, or a separate AI operating system.

## Failure-Driven Design Feedback

Edge-case, integration, and independent-acceptance failures are engineering feedback, not merely failing scores. Reproduce and classify the defect, correct the earliest responsible layer supported by evidence, propagate affected design/code/test changes, and independently retest. Keep local code repairs local; revisit architecture when a failed assumption demands it. Never weaken authoritative acceptance to create an artificial pass. This is the existing SF-08 feedback loop, not a new stage.
