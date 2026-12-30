# Typed clause development screen

22 December 2026 in Paris. Freeze this candidate, [questions](questions.json),
[gaps](gaps.json), [reference targets](targets.json), request identities
and decision rule before any new inference. Preserve the [paired blind
loss](../paired-five/results.md). Use every paired original, every new
contrast and three repeats. No change to previous prompts, scores,
T-001 criteria or production Ask.

## Purpose

The earlier application gave the model no correct choice on any paired
request. The [new native path](../../../../packages/engine/trial/clause_path.py)
binds both sides of ranges, rates, comparisons, dates and rankings. It
derives the unit of a result through projections and aggregation. A
conflict between supported plans blocks execution. A named refusal
requires evidence in the question. The role reader can normalize
a plural noun followed by “led” to the lead role when a released event
follows. Additional response channels fail closed.

The model sees the question, release, checked explanation of the
proposed computation and suggested final measure. It may decline or
choose among seven output measures. An unsupported request allows
a named missing dependency from a short list or an abstention.
These constraints can prevent unsafe answers and force abstention.
Suggestion bias remains a risk. No answer key, reference value,
executable text or source rows enter the model context. Only one
approved compiler path is eligible for a read.

[Trino calendar functions](https://trino.io/docs/current/functions/datetime.html)
support month-end and month-distance operations. Truncate both
endpoints before measuring a difference in calendar months. Use
[exact decimal arithmetic](https://trino.io/docs/current/functions/decimal.html)
on each operand before addition, subtraction and multiplication,
and on sums. An unrepresentable result remains a failure. Compare
exact rates by multiplying with an explicitly positive denominator.
Documentation checked against Trino 484 on 22 December 2026.

## Inputs and measurement

* Use the 15 [paired originals](../paired-five/questions.json),
  all 24 development contrasts and the three original calendar repeats,
  in that order. The new questions change filters, thresholds,
  expressions, time direction, locations, ties or grain. Their author
  saw the earlier questions. The readers were adjusted against both
  sets. Neither set is blind. Do not retry earlier sends. No live peer
  rerun in this screen.
* One new offline call per position with the same Qwen3 4B Instruct
  2507 Q4_K_M profile, temperature zero, seed 42, 512 output tokens
  and at most 8,500 request bytes. No feedback or retries. Leave
  per-position markers and replies private on the trial machine.
* For each admitted calculation verify both plans and the read in
  isolated Trino 484 against all eight paired primary populations
  and the corresponding nonzero witness. Use two independent numerical
  references. For the new contrasts, the [Python](../../../../packages/engine/trial/clause_python.py)
  and [SQLite](../../../../packages/engine/trial/clause_sqlite.py)
  results agree on 135 numbers including 15 hand-checked witnesses.
  Seeds 8 and 9 are the old and new witnesses respectively. Three
  calculations have all-zero primary vectors across the two banks.
  Report only nine-value successes as exact in this screen.
* Withhold any attempt on a missing dependency or ambiguous question.
  A correct named refusal requires the exact matcher and no attempt.
  An ambiguous question requires an explicit empty-name abstention.
  Count blocked attempts, failures, wrong values, stability, latency,
  tokens and cost. No missing or failed result leaves the denominator.
* Advance to new independently authored five-way work only with
  at least 14/15 paired successes including named refusals, 14/15
  exact numerical contrasts, at least two of three correct contrast
  refusals, all six explicit ambiguity abstentions, no attempted or
  unresolved answers on any nonnumerical case and no wrong figures
  anywhere. Require exact answers on the three repeats. Even a pass
  here cannot establish the blind target or a competitive lead.
