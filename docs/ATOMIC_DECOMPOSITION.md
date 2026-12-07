# Atomic decomposition — schema, DOCX-to-RTF model, tranche plan, frozen protocol

Deliverables 1–4 and 6 of the review's assignment. No planner code; one execution
change is specified at the end. The semantic oracle needed for the protocol is
already qualified (`code_factory/semantic_oracle.py`; accepts the 15/15 artifact,
rejects the 13/15 one naming `cell right` and `Café 中文`).

## 0. Authoritative baseline correction (done before any experiment)

The DOCX-to-RTF requirements did **not** define a delimiter rule; an author
invented one that emits a space after `?` between adjacent non-ASCII characters,
which corrupts the text it is meant to preserve. Left uncorrected, any
construction strategy would be asked to implement a known error more faithfully.

`EXP-11/intent/intent.md` now states explicitly that a `\uN?` escape must not
introduce visible whitespace and that adjacent characters must decode adjacent.
The protected acceptance is unchanged — sha256 `4eda84d228befba1` recorded before
any build in this experiment — and no acceptance test was added, removed or
loosened. That keeps the requirement and the oracle consistent while preserving
the rule that a template change and an oracle change never share a trial.

## 1. Atomic engineering unit — schema

An atomic unit is the smallest independently **accountable** engineering
responsibility: it has a contract, dependencies, an owner and a way to be judged.

```json
{
  "id": "AU-05",
  "capability": "table serialization",
  "requirement_refs": ["REQ-0xx"],
  "responsibility": "serialize a table as RTF rows and cells",
  "inputs": ["parsed table: rows -> cells -> paragraphs"],
  "outputs": ["RTF fragment: \\trowd ... \\cellxN ... \\cell \\row"],
  "preconditions": ["table structure parsed", "cell text already escaped"],
  "postconditions": ["every cell's recovered text equals its source text",
                     "row and column order preserved"],
  "invariants": ["no literal non-ASCII byte in the output"],
  "effects": ["appends to the output buffer"],
  "dependencies": {"requires": ["AU-02"], "shared_mechanism": "escape_text"},
  "delegated": ["column width when the source omits it"],
  "verification": ["decode the produced RTF and compare cell text with the source"],
  "integration_boundary": "called by the document assembler, not by the parser"
}
```

Rules implied by the schema:

- `dependencies.shared_mechanism` is how divergence is prevented: AU-05 must call
  AU-02's escaper rather than re-deriving it.
- `verification` is behavioural, and it is allowed to differ in structure from the
  unit (a single decoded-table check can verify several units).
- `delegated` is where the implementer may choose freely, and nothing else is.

## 2. DOCX-to-RTF decomposition and dependencies

| Unit | Responsibility | Depends on |
|---|---|---|
| AU-01 | read supported DOCX structures (paragraphs, runs, tables, links, images) | — |
| AU-02 | escape text for RTF (control chars, `\\{}`, `\uN?`, no spurious spaces) | — |
| AU-03 | serialize paragraphs and document order | AU-02 |
| AU-04 | serialize run formatting (bold/italic/underline, heading sizes) | AU-02 |
| AU-05 | serialize tables (rows, cells, widths, cell text) | AU-02, AU-03 |
| AU-06 | serialize hyperlinks (display text + relationship target) | AU-02 |
| AU-07 | embed images (`\pict`, png/jpeg hex) | — |
| AU-08 | assemble the document (header, font/colour tables, body, footer) | AU-03…AU-07 |
| AU-09 | errors, exit codes, atomic output write | AU-08 |

Dependency graph: `AU-01 → AU-03 → AU-08 → AU-09`, with `AU-02` shared by
`AU-03/04/05/06`, and `AU-05 → AU-03` for cell paragraphs.

The critical relationship is **AU-02 as a shared mechanism**. In the recorded
13/15 artifact, escaping was emitted in one path and cell text took a different
path — exactly the divergence a shared mechanism prevents.

## 3. Candidate tranche plan

| Tranche | Type | Units | Milestone |
|---|---|---|---|
| T1 | foundation | AU-01, AU-02 + their contracts | — |
| T2 | capability | AU-03, AU-04, AU-08, AU-09 → paragraphs and formatting convert end to end | first usable conversion |
| T3 | capability | AU-05 | **MVP** (tables are in the published contract) |
| T4 | capability | AU-06, AU-07 | — |
| T5 | extension | delegated choices, hardening | — |

Foundations first is deliberate: AU-02 is the unit whose absence caused the
observed defects, and it is testable before any document is produced.

## 4. Frozen A/B/C protocol

Arms, same requirements baseline, same model, same environment, same protected
acceptance (hash above):

| Arm | What the builder receives |
|---|---|
| A | the approved specification only (current construction) |
| B | the specification **plus** the atomic contract table and dependency model, one pass |
| C | B, executed as the tranche plan above with cumulative preservation checks |

Measurements, reported per attempt: protected acceptance; which of the five
defects remain; semantic-oracle verdict; completion; model calls; cost; repairs;
regressions between tranches. Three builds per arm, medians and spread.

Predictions to falsify:

- **B > A** would show decomposition, not staging, is the lever.
- **C > B** would show staging adds value on top of decomposition.
- **A = B = C** would indicate the builder cannot implement the required
  algorithms at its capability level, and the next lever is a qualified
  implementation recipe (for example, a proven RTF escaping routine) rather than
  more structuring.

## 5. Minimum execution changes

1. **Arm B needs only inputs, no code**: place the atomic contract table at
   `intent/atomic_contracts.md`. The factory already treats intent files as
   authoritative and its scope checker already validates claims against them.
2. **Arm C needs one mechanism**: the ability to supply an explicit tranche plan.
   Minimal version: `--plan-file PATH` that `_load("plan")` uses when present,
   validated by the existing `_plan_valid`, with `depends_on` respected. Roughly
   30 lines; no planner.
3. **Reporting**: `semantic_oracle` already exists and is qualified; run it in all
   arms rather than adding a new reviewer.

## 6. What would make me stop

If B and C both fail to move docx2rtf, the conclusion written in advance is that
the class is limited by implementation capability, not by construction
organisation — and the next experiment is a *qualified recipe* (an authoritative
algorithm for the escaping mechanism, supplied as knowledge, not as a
requirement), which is a different intervention with a different measure.
