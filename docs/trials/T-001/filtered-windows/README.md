# Aggregate filters on ordered windows

21 December 2026 in Paris. This [transfer follow-up](../four-domain-transfer/README.md)
checks both archived LangChain planning failures. **One is recovered.**
The other still fails planning. This exercise cannot establish model
accuracy or a lead on new questions.

## Results

Every supported draft has to return the exact integer on every
population for its question. A rejected or unplannable statement is
a miss even on a population with a zero target.

| Archived proposal | Earlier outcome | Candidate outcome |
| --- | --- | --- |
| 34-00 native | Accepted | 47/47 correct |
| 34-00 LangChain | 47/47 plans failed | 47/47 correct |
| 34-00 LlamaIndex | Accepted | 47/47 correct |
| 36-10 native | Accepted | 16/16 correct |
| 36-10 LangChain | 16/16 plans failed | 16/16 plans failed |
| 36-10 LlamaIndex | Blocked, SQL unavailable | Blocked on all 16 |

The unchanged accepted statements were executed once per population.
Each path retains two supported questions. Native met both, LangChain
and LlamaIndex each met one. The two questions were selected because
of planning failures. These counts have no bearing on the original
blind ranking. There were no repeats or unavailable questions in this
subset, so it provides no new model stability or false acceptance rate.

Across 63 populations there were 598 evaluations including the earlier
statement for 34-00. All 535 executed reads were correct. Trino returned
NOT_SUPPORTED for 63 plans, none of which reached execution. There were
no null or malformed cells, wrong figures or execution errors. The 16
missing LlamaIndex observations are separate from those evaluations.
The [full results](results.json) retain each value, target, failed plan
and missing response. The [archive](controls.jsonl) records 2,431
distinct events on isolated Trino 484, including setup and both plan
checks before every executed read. Median read time was 59 ms and p95
was 133 ms, excluding setup, planning and model time. The coordinator
stopped. No model was called and incremental provider spend was zero.

## When the rewrite is valid

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/filtered_windows.py)
accepts a narrow subset of [aggregate filters](https://trino.io/docs/current/functions/aggregate.html)
used with [window frames](https://trino.io/docs/current/functions/window.html).
For MIN, MAX, SUM, AVG and COUNT of a simple column, supply the column
as an argument only when the condition holds. Otherwise supply null
using [CASE](https://trino.io/docs/current/functions/conditional.html).
For COUNT(*) use one for a matching row. This counts a match even
if the corresponding data field is null.

The original order, partition and frame stay intact. Removing records
from the frame could make an earlier row appear among the last three.
A false or unknown predicate must exclude only the contribution to
that aggregate. Distinct arguments, ordered arguments, computed measures,
unsupported aggregates and complex conditions are left unchanged.
The rewrite requires an eligible scalar query before and after the
change, a matching parsed expression and the same surrounding SQL.
The caller still enforces the released data scope and every plan gate.
Only `draft_filtered_report` opts into this change.

In 34-00 two filtered minima locate the first inspection by date and
event identifier. The next load or return ends the search even if that
load has a nonnegative amount and contributes nothing. In 36-10 two
MAX_BY operations would require a separate proof for ordering keys
and value selection. The archived query also requires a positive depth
after a removal. On input 41 the last available adjustment is claimed,
leaving depth zero. The reference result is 12. The query did not
execute, so this is a logical risk with no observed wrong figure.

## Controls

The [input bank](../../../../packages/engine/trial/filter_inputs.py)
uses 10,699 parcel events and 2,099 meter jobs after authorization.
There are 16 additional populations, eight for each release, including
an empty visible history, same-date identifiers, a reset before a
removal, a same-site claim consuming the newest adjustment, dense and
sparse groups, excluded sites and dates crossing a year boundary.
The earlier Python and SQLite references agree on both questions.
The [study](../../../../packages/engine/trial/filter_study.py) also
tests six authored controls on every population. Python sorts and
takes the last three rows per entity before applying eligibility.
SQLite executes the original filtered windows independently. These
378 extra checks include COUNT(*) and COUNT of a nullable field.

In the [offline transport comparison](preflight.json), 684 existing
responses reproduced the saved decision and SQL digest trace.
The installed native, LangChain and LlamaIndex handlers agreed on
18 additional cases per path. Across 137 retained statements from the
older transfer the compiler changed exactly four. Three were previously
verified percentage corrections and one was the 34-00 repair.

From packages/engine, the last command requires the installed
comparison libraries. All commands are offline.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_filtered_windows.py tests/test_filter_study.py tests/test_filter_replay.py
.venv/Scripts/python -B -m trial.filter_replay
.venv/Scripts/python -B -m trial.filter_preflight
```
