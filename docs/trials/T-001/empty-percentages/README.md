# Empty-set percentages and calendar-window controls

A [previous transfer](../four-domain-transfer/README.md) found two
incorrect repeat answers to 34-04. The first correction handled the
native draft. The LangChain draft still returned **10 instead of 11**.
The second draft rounds a scaled decimal average after defaulting it
to zero. A low-scale average can discard precision before the final
rounding. The reference had one qualifying parcel out of nine.

## What changed

The [optional percentage compiler](../../../../packages/engine/ontaix_engine/analytics/empty_percentages.py)
recognizes an explicit numeric zero fallback inside final rounding
or between a positive scale and a total binary average. This preserves
the requested [empty-input behavior](https://trino.io/docs/current/functions/conditional.html)
of the [aggregate](https://trino.io/docs/current/functions/aggregate.html).

For m qualifying rows and n eligible rows, compute the quotient of
2 × scale × m + n divided by 2 × n, dropping the remainder first.
This rounds a nonnegative proportion to the nearest whole percent
or basis point, with exact halves up. With no rows the denominator
is null and the explicit zero fallback applies. The total indicator
includes false and unknown predicates in the denominator. A nullable
indicator without ELSE zero would require a different denominator.

The transformation leaves nonzero defaults, nonbinary measures,
nullable indicators, different denominators, explicit filters on
aggregates and ambiguous expressions alone. Original and rewritten
SQL pass the same scope and scalar checks. A recognized pattern
cannot fix an incorrect population. `draft_concise_report` requires
`exact_fallbacks=True` to enable the rewrite. The model prompt,
number of attempts and ordinary Ask path are unchanged.

## What the extra rows exposed

The [study](../../../../packages/engine/trial/empty_study.py) used all
nine archived proposals for 34-04 and 34-05, including the three
percentage repeats. There are 31 visible populations with 5,413
rows altogether. Five came from the original study, eleven from
the earlier precision controls and three from the ranking boundaries.
Twelve additional populations contribute 1,959 rows. They include
repeated collections, lookalike annotations, hidden rows, leap days,
inactive categories and different ways to obtain a zero score.

Python and SQLite independently computed each percentage and window
total. The basis-point variant uses set differences over annotation
text and a separate calculation over grouped verified flags.
A [fingerprint](../../../../packages/engine/trial/empty_replay.py)
fixed all 15 statements, inputs and targets before execution.

| 34-04 | Original correct of 31 | With earlier arithmetic | With zero fallback support |
| --- | ---: | ---: | ---: |
| Native first | 31 | 31 | 31 |
| Native repeat | 11 | 31 | 31 |
| LangChain first | 27 | 27 | 27 |
| LangChain repeat | 11 | 11 | 31 |
| LlamaIndex first | 31 | 31 | 31 |
| LlamaIndex repeat | 30 | 30 | 30 |

The corrected repeat recovered **20 wrong figures**. A separate
authored basis-point variant improved from 8 to 31 correct figures.
Unchanged statements reuse their original reads. These are known
questions and correlated populations. They cannot establish a
new accuracy score or a lead over either framework.

There are five further incorrect percentages. With the scale inside
an average of a projected flag, the first LangChain draft returned
1, 34, 15 and 72 instead of 0, 33, 14 and 71 on inputs 10, 12, 14
and 15. With a binary floating-point cast, the LlamaIndex repeat
returned 14 instead of 15 on input 9. Both statements project an
indicator in a grouped subquery. A safe correction must establish
the projection's values and preserve the treatment of nulls.

For 34-05 the free-form statements gave 7, 6 and 7 correct figures
for native, LangChain and LlamaIndex respectively. The previously
authored window plan gave 31. The SQL explicitly filters out dates
or groups. Removing those filters without evidence of the intended
population could change the business meaning. No replacement was
credited to a model.

The [complete archive](controls.jsonl) includes 1,771 distinct
events on isolated Trino 484. All 465 statements reached execution.
No planning errors, failed reads, nulls or invalid cells. Median
read time was 63 ms and p95 was 191 ms, excluding setup and planning.
The coordinator stopped. See the [complete results](results.json)
for all figures. There was no model spend and no new test of refusal,
false acceptance or model stability.

From packages/engine, run the checks offline.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_empty_percentages.py tests/test_empty_study.py tests/test_empty_replay.py
.venv/Scripts/python -B -m trial.empty_replay
```
