# Exact ordering of wide group rates

21 December 2026 in Paris. On the [registered paired controls](protocol.md)
the optional compiler returned **785 of 785 exact figures**. The previous
compiler returned 656 correct figures and failed 129 reads. Every
failure occurred on the new inputs. Both versions had zero wrong
figures, invalid results and planning errors. All original correct
observations held. No model selected these plans.

| Populations | Pairs | Earlier correct | Wider correct |
| --- | ---: | ---: | ---: |
| Original ranking, integer and thresholds | 242 | 242 | 242 |
| Transfer and bounded | 411 | 411 | 411 |
| New kiln rows | 60 | 1 | 60 |
| New manifest rows | 12 | 2 | 12 |
| New rental rows | 60 | 0 | 60 |

The 209 registered inputs have 199 distinct combinations of release
and visible details. Thirteen have empty visible details. Of the 785
targets, 262 are zero and 61 are outside signed BIGINT. A result can
fit BIGINT even when intermediate totals do not.

## Calculation

The [earlier ranking](../group-ranking/README.md) narrows each ratio
component to BIGINT. The [new option](../../../../packages/engine/ontaix_engine/analytics/wide_ranking.py)
keeps each total as DECIMAL(38,0). Only approved groups with positive
denominators are eligible. Inputs, filters and reported measures stay
the same. An area wins by rate and then by its specified name order.

Trino limits the product of two decimals to 38 digits. See its
[arithmetic rules](https://trino.io/docs/current/functions/decimal.html)
and [array comparator contract](https://trino.io/docs/current/functions/array.html).
For a base of ten to the nineteenth power, split each operand into
two signed parts. Divide only after subtracting the remainder.
Each product of parts fits 38 digits. Separate the two cross terms
before adding their lower parts and the carry. The middle sum has
magnitude below three times the base. Because each product has
one sign, comparing the signed parts from highest to lowest orders
the exact values. No rounded division or floating point is needed.
Each individual group total must still fit DECIMAL(38,0).

The two references use separate Python fraction ordering and SQLite
grouping with unbounded integer sums and cross multiplication.
The new [inputs](../../../../packages/engine/trial/large_rank_inputs.py)
exercise close ratios, negative amounts, cancellations, unequal
denominators and tied scores. The live inputs yield 21-digit
operands and mathematical cross products of up to 41 digits.
The archive does not log the order of individual comparisons. Separate [expression tests](../../../../packages/engine/tests/test_rank_extremes.py)
check generated operations at 38 and 76 digits. The latter are
offline arithmetic checks.

## Scope and performance

The [Trino 484 archive](controls.jsonl) contains 7,999 distinct events.
Both statements passed validation and distributed planning before
each paired read. All 129 failures were NUMERIC_VALUE_OUT_OF_RANGE.
See [every pair](results.json) including the failures.

| Compiler | Executed | Median read | p95 read |
| --- | ---: | ---: | ---: |
| Previous | 785 | 57 ms | 125 ms |
| Wider | 785 | 79 ms | 158 ms |

The wider calculation took longer in this run. Earlier timings
include failed reads, and the order was fixed. These measurements
exclude setup, planning, framework and model time. Provider cost
was zero. The isolated coordinator stopped.

The [offline handler comparison](preflight.json) used 300 scripted
or retained messages per approach. Exactly 11 area-rate plans per
path changed SQL. Other decisions matched. This study has no
unsupported or repeat model questions. The 39-03 parent operation
is outside the comparison. The compiler can execute an authored
40-03 plan. Both prior native ranking vetoes still count as misses.

Run from packages/engine with the trial dependencies installed.

```powershell
.venv/Scripts/python -B -m trial.wide_rank_replay
.venv/Scripts/python -B -m trial.wide_rank_preflight
.venv/Scripts/python -B -m pytest -q tests/test_wide_ranking.py tests/test_rank_extremes.py tests/test_wide_rank_study.py tests/test_wide_rank_replay.py
```
