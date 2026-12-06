# NAS - Normative Architecture Specification

Status: PROPOSED TEMPLATE
Template revision: 0.1
Purpose: Define the architectural and behavioral obligations that a proposed software system must satisfy.

## Authoring rules

1. The NAS is normative: distinguish MUST, SHOULD, and MAY. Use MUST only for binding obligations.
2. Every binding obligation has a stable identifier, source or authorization, scope, rationale, and verifiable acceptance condition.
3. Distinguish approved requirements from derived proposals. A proposed rule is not automatically authorized merely because an LLM wrote it.
4. Do not prescribe technologies or modules unless the underlying requirement justifies them. Prefer outcomes and constraints over arbitrary implementations.
5. Record contradictions or missing authority as OPEN; never silently resolve conflicting owner instructions.
6. Link obligations to AKM elements and verification evidence when those are available. Missing links remain visible.
7. Changes to binding owner requirements require owner authorization; technical design proposals may change within that authority.

## 1. Identification and scope

- Project: `<project-name>`
- NAS revision: `<revision>`
- State: `DRAFT | REVIEWED | APPROVED | SUPERSEDED`
- Source corpus manifest: `<path or digest>`
- Owner-authorized baseline: `<reference or PENDING>`
- Purpose and intended users: `<summary>`
- In scope: `<boundaries>`
- Out of scope: `<boundaries>`
- Assumptions: `<explicitly labeled>`

## 2. Normative vocabulary and priority

- MUST: mandatory, acceptance-relevant obligation.
- SHOULD: preferred default; deviations require recorded rationale.
- MAY: permitted option.
- Source authority precedence: `<owner-approved decisions > accepted functional requirements > accepted architecture decisions > unapproved candidates, adjusted by project policy>`
- Conflict escalation rule: `<who resolves incompatible obligations>`

## 3. Requirements-to-obligations map

| NAS ID | Normative obligation | Force | Origin requirement/source | Scope | Acceptance reference | State |
|---|---|---|---|---|---|---|
| NAS-001 | `<observable invariant or architectural boundary>` | MUST | `REQ-001 / SRC-...` | `<subsystem>` | `ACC-001` | PROPOSED |

For each major obligation, retain the fuller record:

### NAS-001 - `<short title>`
- Statement: `<precise, testable obligation>`
- Authority: `OWNER_APPROVED | DERIVED_PENDING_REVIEW | EXTERNAL_STANDARD`
- Source references: `<source IDs + precise locations>`
- Rationale: `<why necessary>`
- Applies to: `<components, operations, data, conditions>`
- Required behavior / invariant: `<measurable or falsifiable expectation>`
- Failure behavior: `<what must happen on violation or unavailable dependency>`
- Acceptance criteria: `<independent observable result, not just an implementation claim>`
- Verification approach: `TEST | INSPECTION | ANALYSIS | DEMONSTRATION | COMBINATION`
- Linked AKM elements: `<AKM IDs, or NOT_YET_MAPPED>`
- Verification evidence: `<test/evidence IDs, or NOT_YET_VERIFIED>`
- Exceptions / authorized deviations: `<none or approval reference>`
- State: `PROPOSED | APPROVED | DEPRECATED`

## 4. System-level constraints

### 4.1 Functional and behavioral obligations
- `<references to NAS-IDs>`

### 4.2 Data semantics, persistence, and integrity
- `<required ownership, consistency, versioning, provenance, retention>`

### 4.3 Security and trust boundaries
- `<identities, permissions, untrusted-input handling, secrets, isolation, dangerous effects>`

### 4.4 Reliability and recovery
- `<failure modes, restart/replay, idempotency, durability, partial-result semantics>`

### 4.5 Performance and operational limits
- `<capacity, latency, cost, time, context, observability, deployment constraints>`

### 4.6 Compatibility and integration
- `<platforms, interfaces, formats, external services, backward compatibility>`

## 5. Interface and cross-component contracts

| Contract ID | Producer | Consumer | Inputs/outputs | Invariants | Error behavior | NAS references |
|---|---|---|---|---|---|---|
| IFC-001 | `<component>` | `<component>` | `<contract>` | `<conditions>` | `<conditions>` | `NAS-001` |

## 6. Verification matrix

| NAS ID | Acceptance criterion | Planned verification | Evidence location | Result |
|---|---|---|---|---|
| NAS-001 | `ACC-001` | `<test/inspection>` | `NOT_YET_AVAILABLE` | NOT_RUN |

Tests must be capable of failing on an incorrect implementation; a test that merely checks a file exists cannot establish required behavior unless existence is the obligation.

## 7. Open issues and conflicts

| Issue ID | Competing sources or missing fact | Consequence | Proposed resolution | Authority needed | State |
|---|---|---|---|---|---|
| ISSUE-001 | `<source refs>` | `<impact>` | `<candidate>` | OWNER | OPEN |

## 8. Change control and impact

| Change ID | Proposed change | Why | Affected NAS IDs | Affected AKM IDs | Tests/evidence to revisit | Approval |
|---|---|---|---|---|---|---|
| CHG-001 | `<description>` | `<evidence>` | `<IDs>` | `<IDs>` | `<IDs>` | PENDING |

## 9. NAS readiness check

- [ ] All MUST obligations trace to an authorized source or are clearly pending approval.
- [ ] Conflicts, assumptions, and scope exclusions are visible.
- [ ] Every MUST has an observable acceptance condition or explicit verification gap.
- [ ] Cross-boundary invariants and failure behavior are considered.
- [ ] AKM links and verification coverage are reported, not invented.
- [ ] No inferred proposal has been silently promoted to a binding requirement.

## Example (illustrative only; not a factory-specific obligation)

**NAS-EX-001 - Input coverage reporting**
- Statement: The application MUST report every discovered eligible input file as processed, skipped with reason, or failed with reason.
- Authority: DERIVED_PENDING_REVIEW
- Source: REQ-EX-001
- Acceptance: A corpus with three files (one valid, one unsupported, one unreadable) yields three uniquely identified disposition records.
- Verification: Integration test with intentionally diverse input outcomes.
- AKM links: AKM-EX-INPUT, AKM-EX-REPORT.
