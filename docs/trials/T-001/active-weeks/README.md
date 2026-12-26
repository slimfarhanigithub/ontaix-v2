# Active weekday and weekend comparisons

The native first attempt at 36-14 asked for a missing net charge
even though the approved release included that measure. The repeat
returned a usable query. On 21 December 2026 in Paris we tested an
optional structured way to express the comparison, retained the
refusal and replayed every available proposal. **No model selected
the new plan.** The original blind results are unchanged.

## How to compare days

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/active_weeks.py)
totals the selected measure on each observed date by area or entity.
A zero or negative daily total still counts. A date without events
is absent. The comparison uses [Trino calendar functions](https://trino.io/docs/current/functions/datetime.html)
to group dates into Monday weeks and compare Saturday and Sunday
with Monday through Friday. Both sides must be present.

For the comparison, multiply each side's total by the number of
active dates on the opposite side. This avoids intermediate averages.
Daily sums, weekly sums and both products must fit
[DECIMAL(38,0)](https://trino.io/docs/current/functions/decimal.html).
The opposite count is at most five. A separate measure reports
weekend, weekday or combined totals on qualifying groups and weeks.

The caller supplies the approved release and must enforce scope,
valid dates, numeric fields and one row per visible event. The plan
has no additional event filters. Holidays, alternative week starts
and averages over inactive dates require a different operation.
Only `draft_week_report` offers the new plan. The standard Ask
path and original trial settings are unchanged.

## Full 36-14 transfer

The [input bank](../../../../packages/engine/trial/week_inputs.py)
includes 15 visible meter populations. The same 36-14 proposal was
tested against all 15. A single wrong value fails that attempt.

| Path | First attempt | Repeat | Identical on all inputs |
| --- | --- | --- | --- |
| Native | False refusal, no figure | 15/15 correct | No |
| LangChain | 13/15 correct | 15/15 correct | No |
| LlamaIndex | 15/15 correct | 15/15 correct | Yes |
| Authored active-week plan | 15/15 correct | No repeat | Not measured |

The first LangChain proposal compared filtered averages of integer
totals. On inputs 53 and 54 it returned **zero instead of 13**.
The five weekday totals comprise four equal amounts and one larger
by one cent. Both weekend totals equal the smaller amount. The exact
weekday average exceeds the weekend average by one fifth of a cent.
The two base amounts are 9,007,199,254,740,992 and
1,100,000,000,000,000,000. The latter case also exceeds signed
64-bit range in an unprotected cross product. Preserve this
comparison when testing any subsequent arithmetic correction.

The counts describe one supported historical question. No unavailable
question or new model call was included. There is no new estimate of
false acceptance or model stability. Reusing the same output across
rows cannot establish a fresh accuracy score.

## Additional controls and evidence

All six authored plans matched across all 108 populations on seven
schemas. These 648 figures include the 15 active-week controls above.
The bank includes 59 earlier populations and 49 additional ones.
The authorized inputs contain 9,045 event rows. The new cases include
incomplete weeks, a week spanning two years, multiple records per day,
ties at negative means, large integers and excluded locations.
On related releases they also include invisible parents and orphans.

The [reference calculations](../../../../packages/engine/trial/week_reference.py)
compare rational means by ISO week in Python. SQLite groups by the
following or same Sunday, counts distinct observed dates and uses
unbounded integer cross products. The original Python reference
also matched 36-14. Tests compared 648 further seeded combinations
of groups, comparisons, score measures and reporting choices.

The [archive](controls.jsonl) contains 4,030 distinct events on
network-isolated Trino 484, including both plan checks before each
read. Of 723 executed statements, 721 returned the correct figure
and two returned the wrong figure. There were no nulls, invalid
cells, planning failures or read errors. The refusal remains separate
in the [full results](results.json). Median read time was 74 ms and
p95 was 200 ms, excluding setup, planning and model time. The
coordinator stopped. Incremental model spend was zero.

The [offline transport test](preflight.json) used all three installed
handlers. The earlier 684 responses kept the same decision and
compiled SQL digest. There were 108 additional scripted responses,
including invalid sides. All paths agreed on 36 new cases per path.
The 102 recent request templates peaked at 8,402 bytes. The 258
earlier templates peaked at 8,233 bytes. The 8,500-byte check leaves
little room for further instructions.

Run offline from packages/engine. The last command requires the
installed comparison libraries.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_active_weeks.py tests/test_week_study.py tests/test_week_replay.py
.venv/Scripts/python -B -m trial.week_replay
.venv/Scripts/python -B -m trial.week_preflight
```
