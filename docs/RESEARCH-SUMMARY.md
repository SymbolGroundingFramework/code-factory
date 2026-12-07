# Research summary — the specification template this factory was built around

The factory exists to test and exploit one hypothesis. This page states it, the
evidence for it, and what would falsify it, so the claim can be checked rather than
believed.

## The hypothesis

> A common technical-specification **question set**, populated independently for
> unrelated applications, repeatedly supports correct, functionally equivalent
> implementations by independent builders.

The template (T1) is 26 questions about observable surface, data grammars, failure
behaviour, state, control flow, environment and acceptance. It is a question set,
not a document format: authors answer it in their own structure.

## Method

For each application class:

1. write informal requirements;
2. have independent authors populate T1;
3. build from each specification in a clean workspace, with no reference source, by
   two independent builders (a one-call builder and this factory);
4. judge with a protected acceptance suite written **before** the specifications and
   never shown to a builder;
5. classify every failure — specification omission, requirement omission,
   construction failure, oracle defect or builder limitation;
6. add a question only when a failure is a specification omission.

A class counts as **converged** when it passes on the first build with independent
authors and both builders, and no template question was added.

## Converged classes

| Class | Acceptance tests | One-call builder | This factory |
|---|---|---|---|
| duplicate-file finder | 7 | 9/9 builds perfect | 3/3 perfect |
| colour-space converter | 19 | 19/19 on three authors | 19/19 on three authors |
| semantic-version resolver | 34 | 33, **34**, 33 | **34/34, 34/34** |

Three unrelated classes, three independently authored specifications each, first
build, template unchanged. On the third, the factory matched or beat the one-call
builder.

## What the questions are worth

Removing one information category from the requirements and re-authoring, judged by
the unchanged acceptance (colour-space converter, 19 tests):

| Category removed | Score | Cost |
|---|---|---|
| command surface | 4/19 | **−15** |
| exit-code table | 7–9/19 | −10 … −12 |
| output data shape | 13/19 | −6 |
| numeric precision rule | 17/19 | −2 |

The questions that pin *how the program is invoked and how it fails* carry an order
of magnitude more weight than the one that pins *how numbers print*.

## Proposed additions that failed measurement

| Candidate | Result |
|---|---|
| "state each feature's exact emitted literal" | medians 13 vs 12 — worse |
| "state the arithmetic, not the operation's name" | 16/16/19 vs 19/19/19 — worse |
| atomic engineering contracts as intent text | 13, 15, 15 vs 0, 12, 14 — worse |
| feature-coverage gate | identical distributions over 3+3 builds |
| prose obligation reviewer | 5–12% false positives, missed a known defect |
| executable obligation probes | 0 detection on a known-defective artifact |
| round-trip test instruction | never implemented by the generator |

The pattern is consistent: adding structure or verification instructions to an
adequate specification does not improve outcomes, and sometimes harms them.

## What did improve outcomes

- **Correcting a wrong normative rule** in the requirements (an escape delimiter
  that corrupted adjacent non-ASCII text) produced a previously failing class's
  first perfect builds.
- **Rejecting unimplemented stubs** at the code gate.
- **Verdict corrections**: separated outcomes, honest `unverified` statuses, test
  regeneration before code repair, one retry of rejected code generation.

## Where the factory still fails

Construction reliability and reporting, not specification. A benchmark class
(Word→RTF) remains unresolved: builders drop a table-cell delimiter although every
specification states the rule. The factory's own "complete" means its tests passed,
not that the software is correct — the only trustworthy judge is an independent
acceptance suite, which is why this repository separates the four outcomes.

## What would falsify the hypothesis

A new class where three independently authored T1 specifications fail acceptance on
a first build, with the failure classified as a specification omission rather than a
builder or rule error. That would mean the template is insufficient for that class,
and the missing question would be the first addition justified by evidence.
