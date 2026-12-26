# Multistage development checks

23 December 2026 in Paris. The local opt-in revision is `c7294c4`.
See [architecture](../../../../packages/engine/trial/stage_architecture.md)
and [protocol](protocol.md). This work measures development behavior
on synthetic data before question authorship. None of these counts
is a blind accuracy estimate.

## Execution

Eleven typed readings from the [compiler tests](../../../../packages/engine/tests/test_stage_compiler.py)
were checked against independent arithmetic on the eight earlier
synthetic populations per release. The cases covered parent exclusion,
parent amount once, qualification and a separate reported condition,
original rows of qualifying entities, two separate existence tests,
both readings of a signed difference, last-day ties, filtering before
ranking, group count comparison and a negated predicate with a threshold.
The difference has two legitimate readings and is deliberately ambiguous.
These are eleven plan checks, not eleven independently authored questions.

Trino 484 returned 88 exact scalars from 88 reads with 649 audited
events. The private control digest is
`3f7b43df84a19ba2a8b57e10e0925c282256e824a114079602a33ff6689c8dbb`.
The final revision reproduced the same plan inputs, statements, references
and audit. Eight readings appeared as choices with the corresponding
stage plan identity. The other three were verified at compiler level
only. No model selected these plans. This exercise cannot show whether
the model would distinguish the two readings of the difference.

## Transfer risk

On the [twelve diagnostic intents](../operation-five/composition.md),
only the seven previously supported calculations had complete checked
choices. For those seven, SQL translated to SQLite agreed with direct
arithmetic in 224 of 224 checks across 32 additional randomized histories.
The five other questions still had no usable plan. This secondary check
does not establish Trino equivalence or end-to-end accuracy.

No numerical plan was available on the twelve previous
[operation questions](../operation-five/results.md). A named refusal
was possible on all three missing facts. This limits attainable credit
on that known set to 3/15 regardless of which offered choice is selected.
The recorded score stays at 1/15. Development checks used no new
inference and never resubmitted an archived position.

## Regression controls

Early versions lost qualifiers referring to a time period or an
unreleased subset, accepted a per-entity first day for a global question,
and confused group exclusion with row exclusion. Initial corrections
also blocked previously correct date predicates, a global parent-day
anchor and strict comparisons that exclude ties. The final replay
reproduced 33 prior decisions on identical requests and rejected 165
altered responses. All four installed peer handlers reproduced
72 archived decisions. Ruff, Pyright and 173 development tests passed.

A qualifier the candidate cannot represent receives only a skip
and earns no point. The harness preserves that same failure if a
common-eligible request hits the stricter native location check.
Keep every such position in the denominator. The pre-authorship
[source inventory](sources.json) covers the trial and engine Python
modules. The three reference and witness modules depend on the
independently authored questions and are registered separately.
