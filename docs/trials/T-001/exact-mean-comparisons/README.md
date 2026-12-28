# Exact comparisons of filtered means

21 December 2026 in Paris. The [calendar transfer](../active-weeks/README.md)
exposed two wrong figures in a retained LangChain statement. The
weekend and weekday averages differed by a fraction of a cent at a
magnitude where floating-point averages can lose the distinction.
The statement returned zero instead of 13 on both inputs.

## Scope of the correction

Only use [the opt-in compiler](../../../../packages/engine/ontaix_engine/analytics/exact_means.py)
when the question requires comparing unrounded means of integer
totals. It checks that both compared values are filtered averages
of named totals derived directly from a released integer measure.
The report must sum a different field. The average aliases must
have no other consumer in the final selection.

For each average, compute the sum of the included integer totals and
the count of those non-null values with the same predicate. Multiply
each sum by the count on the opposite side. Both factors must fit
the input types and each product must fit [DECIMAL(38,0)](https://trino.io/docs/current/functions/decimal.html).
The original grouped sums must also fit their declared types.
If no value qualifies for an average, [SUM returns null](https://trino.io/docs/current/functions/aggregate.html)
and the comparison does not select that group. COUNT(*) would change
the denominator for nullable inputs.

The compiler declines unproven projections, different reporting
expressions, explicit divisions, casts of the compared averages,
rounding, distinct values, ambiguous aliases and unsupported filters.
The caller still validates the rewritten SQL, enforces permission
and plans under the released identity. `draft_mean_report` uses one
attempt with the same instructions as the weekly candidate. The
ordinary Ask path is unchanged.

## Procedure

The [study](../../../../packages/engine/trial/mean_study.py) keeps
all six archived responses to 36-14, including the native first
refusal. It reuses 15 earlier meter populations and adds 12 for a
total of 27. The [additional inputs](../../../../packages/engine/trial/mean_inputs.py)
cover positive and negative near ties, equal means with unequal
record counts, empty sides and multiple weeks. Hidden locations,
excluded parents and orphan events are outside the eligible data.

Across seven releases there are 135 populations. Three additional
controls per population exercise strict comparisons in both
directions and exact equality, including area and entity grouping.
Python computes rational means by ISO week. SQLite groups by Sunday
and uses exact products over totals and distinct dates. The original
meter reference provides a third check on the historical question.

## All earlier attempts

On the exact comparison path the retained first LangChain proposal
went from 20 to 27 correct figures. All 27 figures in the other
four available statements remained correct. Native's first refusal
is a miss on every input. An authored plan receives no substitute
credit. Each path still has one supported question, one first
attempt and one repeat.

| Path | First attempt before correction | First attempt after correction | Repeat | Identical after correction |
| --- | --- | --- | --- | --- |
| Native | False refusal | False refusal | 27/27 | No |
| LangChain | 20/27 | 27/27 | 27/27 | Yes |
| LlamaIndex | 27/27 | 27/27 | 27/27 | Yes |

The original LangChain query returned zero instead of 13 on inputs
53, 54, 60, 61, 62 and 63. On input 71 it returned 8 instead of 32.
All seven corrected outputs matched the references. The 15 prior
input results reproduced the earlier archive exactly. Two misses
came from those inputs and five came from the additional histories.

One reference requires care. A diagnostic using the original SQLite
statement for 36-14 returned zero on input 54. Its integer products
[overflow into floating point](https://www.sqlite.org/lang_expr.html).
The two independently implemented calendar references and the
original Python calculation all returned 13. Only the exact references
were used for this study. No historical grades were changed.

Across all 567 executed reads, 560 matched and seven earlier outputs
were wrong. All 405 extra aggregate controls matched. There were no
nulls, invalid cells, failed plans or read errors. The isolated
Trino 484 coordinator stopped. Median read time was 73 ms and p95 was
169 ms, excluding setup, planning and model time. The [archive](controls.jsonl)
contains 3,973 unique events. The [results](results.json) retain the
refusal, original figures, corrections and per-read times.

All 792 earlier offline handler responses reproduced the earlier
checks. For nine additional scripted statements per path all three
handlers agreed. The standalone transformation changed exactly one
of 137 retained four-domain SQL drafts. See the [transport checks](preflight.json).
These results cover response handling on previously seen questions.
No model was called and incremental provider spending was zero.
There is no new blind score, estimate of false acceptance or proof
of a lead over the other paths.

Run from packages/engine. The last command requires the installed
comparison libraries. All three commands run offline.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_exact_means.py tests/test_mean_study.py tests/test_mean_replay.py
.venv/Scripts/python -B -m trial.mean_replay
.venv/Scripts/python -B -m trial.mean_preflight
```
