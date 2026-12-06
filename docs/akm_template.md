# AKM - Architecture Knowledge Model

Status: PROPOSED TEMPLATE
Template revision: 0.1
Purpose: Represent architecture elements, relationships, decisions, alternatives, evidence, uncertainty, and change impact. AKM describes what is known or proposed; NAS governs what must hold.

## Authoring rules

1. AKM elements and relations use stable IDs, explicit types, and provenance.
2. Differentiate `PROPOSED`, `ACCEPTED`, `IMPLEMENTED`, `VERIFIED`, and `SUPERSEDED` states; those states are not interchangeable.
3. Do not confuse evidence from a source with an adopted architectural decision. Record who or what authorized decisions.
4. Model only relationships needed for construction, traceability, verification, or impact analysis. Avoid an elaborate ontology initially.
5. Every architecture choice identifies tradeoffs, assumptions, dependencies, and affected NAS obligations.
6. Never call an element verified solely because an LLM generated it or because its document exists.
7. Track gaps: unmapped NAS obligations, orphan components, unsupported dependency claims, and stale verification after changes.

## 1. Model identification

- Project: `<project-name>`
- AKM revision: `<revision>`
- State: `DRAFT | REVIEWED | ACCEPTED | SUPERSEDED`
- Paired NAS revision: `<revision>`
- Functional specification revision: `<revision>`
- Source corpus manifest: `<path or digest>`
- Architecture summary: `<short description>`
- Model granularity: `<system / component / module / function as needed>`

## 2. Minimal element types

| Type | Meaning | Essential fields |
|---|---|---|
| SYSTEM | Delivered system and its external context | ID, role, boundary, state |
| COMPONENT | Responsibility-bearing subsystem | ID, responsibility, interfaces, state |
| INTERFACE | Boundary/contract between components or external parties | ID, endpoints, semantics, NAS links |
| DATA | Significant information object or persistent store | ID, meaning, owner, lifecycle |
| DECISION | Accepted or proposed architectural choice | ID, options, rationale, authority, state |
| ASSUMPTION | Unverified design premise | ID, source, risk, validation path |
| RISK | Failure/uncertainty with material impact | ID, impact, likelihood/uncertainty, mitigation |
| VERIFICATION | Test, analysis, or demonstration evidence | ID, target, artifact, result, provenance |

Add other types only when a concrete modeling need appears.

## 3. Architecture element records

### AKM-001 - `<component / interface / datum / decision>`
- Type: `COMPONENT`
- Name: `<short name>`
- Responsibility: `<one clear responsibility>`
- Boundaries and ownership: `<what it controls and what it does not>`
- Inputs / outputs: `<contracts or IDs>`
- Dependencies: `<element IDs>`
- Supports NAS obligations: `<NAS IDs>`
- Source and rationale: `<source IDs and decision references>`
- Assumptions and risks: `<IDs or none>`
- Proposed implementation location: `<module/file if known, or TBD>`
- Status: `PROPOSED | ACCEPTED | IMPLEMENTED | VERIFIED | SUPERSEDED`
- Evidence references: `<tests, code references, review records, or none>`

## 4. Relationship records

Use explicit triples or rows; relationship direction matters.

| Relation ID | From | Predicate | To | Meaning / evidence | State |
|---|---|---|---|---|---|
| REL-001 | AKM-001 | DEPENDS_ON | AKM-002 | `<why / source>` | PROPOSED |
| REL-002 | AKM-001 | SATISFIES | NAS-001 | `<basis; not a verification claim>` | PROPOSED |

Suggested bounded predicates: `CONTAINS`, `DEPENDS_ON`, `PROVIDES`, `CONSUMES`, `OWNS`, `CONSTRAINED_BY`, `SATISFIES`, `IMPLEMENTS`, `VERIFIED_BY`, `SUPERSEDES`.

Rules: `SATISFIES` is a design assertion, not proof; `VERIFIED_BY` must reference real executed evidence; `SUPERSEDES` requires explicit decision authority.

## 5. Architecture decisions and alternatives

### DEC-001 - `<decision title>`
- Decision status: `PROPOSED | ACCEPTED | REJECTED | SUPERSEDED`
- Context / problem: `<description>`
- Alternatives evaluated: `<at least meaningful alternatives, or explain absence>`
- Selected option: `<option or UNDECIDED>`
- Rationale and tradeoffs: `<benefits, costs, limitations>`
- Constraints / NAS obligations: `<NAS IDs>`
- Affected AKM elements: `<IDs>`
- Evidence and source: `<source refs, prototype/test results where available>`
- Authority: `<decision-maker or PENDING>`
- Revisit trigger: `<conditions that invalidate the rationale>`

## 6. System topology and interfaces

- Context diagram or textual boundary map: `<path / content>`
- Component topology: `<path / content>`
- Trust boundaries: `<elements and crossing points>`
- Main data flows: `<from/to, data semantics, failure behavior>`
- External dependencies: `<services/libraries/platforms and their assumptions>`
- Critical cross-component scenarios: `<IDs and descriptions>`

## 7. Requirements and implementation mapping

| NAS ID | AKM elements responsible | Planned code locations | Verification evidence | Coverage status |
|---|---|---|---|---|
| NAS-001 | AKM-001 | TBD | NONE | DESIGN_MAPPED_NOT_VERIFIED |

Report NAS obligations with no responsible element and implemented components with no explained purpose.

## 8. Uncertainty and risk register

| Risk/assumption ID | Claim | Source / confidence basis | Consequence if false | Early experiment | Owner |
|---|---|---|---|---|---|
| RISK-001 | `<claim>` | `<provenance>` | `<impact>` | `<test/prototype>` | `<role>` |

Prefer early tranches that disprove high-impact architectural assumptions before expensive dependent implementation.

## 9. Change and impact record

| Change ID | Trigger | Changed element/relationship | NAS obligations affected | Dependent components/tranches | Evidence now stale | Action |
|---|---|---|---|---|---|---|
| CHG-001 | `<test result or requirement change>` | `<AKM ID>` | `<NAS IDs>` | `<IDs>` | `<test IDs>` | REVALIDATE |

A change may require no action, local retest, broader regression, or upstream approval. Do not mark all evidence stale indiscriminately.

## 10. AKM readiness check

- [ ] Each significant component has a clear responsibility and boundary.
- [ ] Interfaces and important dependencies are represented.
- [ ] Major design choices state rationale, authority, alternatives, and revisit conditions.
- [ ] Mapping to NAS exposes gaps and has no fabricated evidence.
- [ ] Proposed architecture is distinguished from implemented and verified reality.
- [ ] Risks and uncertain assumptions have a plausible resolution path.
- [ ] Impact analysis can identify dependent components and tests at useful granularity.

## Example (illustrative only)

**AKM-EX-INPUT - Corpus scanner**
- Type: COMPONENT
- Responsibility: Discover eligible files and record per-file processing disposition.
- Interfaces: filesystem input; file-disposition output.
- Supports NAS obligations: NAS-EX-001.
- Status: PROPOSED.

**AKM-EX-REPORT - Coverage reporter**
- Type: COMPONENT
- Responsibility: Produce a coverage report from disposition records.
- Dependencies: AKM-EX-INPUT.
- Supports NAS obligations: NAS-EX-001.
- Status: PROPOSED.
