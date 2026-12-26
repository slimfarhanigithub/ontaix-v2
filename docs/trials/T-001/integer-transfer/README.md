# Integer questions under signed arithmetic stress

21 December 2026 in Paris. **All three paths passed 21/27
questions (77.78%)** on the full stress set. Moving the old
statements through the latest compiler produced the same scores
and failures as replaying their originals. On four questions,
every path failed to return an answer on at least one bicycle
population. Of 75 physical read failures, **51 had a correct
answer within signed 64-bit range**.

This is a fixed-proposal regression. The original
[blind study](../integer-holdout/README.md) remains 25/27
for each path. The earlier and later inputs test the same
questions. Do not treat these as additional independent questions,
a model improvement or a fresh blind comparison.

## First attempts

| Path | All questions | Kilns | Consignments | Bicycles | Correct cells | Blocked cells | Failed reads | Correct gaps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix native | 21/27 | 9/9 | 8/9 | 4/9 | 571/639 | 52 | 16 | 6/6 |
| LangChain | 21/27 | 9/9 | 7/9 | 5/9 | 585/639 | 38 | 16 | 6/6 |
| LlamaIndex | 21/27 | 9/9 | 7/9 | 5/9 | 585/639 | 38 | 16 | 6/6 |

Both phases gave this table. One miss on any population fails
the question. All paths kept two eligible vetoes. Native withheld
39-03 and 40-03. Both peers withheld 39-02 and 39-03. Native
therefore lost one 19-input question and one 33-input question,
while each peer lost two 19-input questions. The difference in
cells does not establish a difference in question accuracy.
There were no wrong figures, invalid shapes, nulls, additional
refusals or false acceptances.

On just the common 19 populations per release all three passed
25/27, with 475 correct cells and 38 withheld per path. That
secondary diagnostic excludes 14 high-range bicycle populations.
They are all included in the primary result.

## Failures

Every failed read returned NUMERIC_VALUE_OUT_OF_RANGE. There
were no planning failures. The same 16 question and input pairs
failed in each path. Each pair is listed here with its exact
reference figure.

| Question | Inputs in order | Correct figures in order | Failed physical reads |
| --- | --- | --- | ---: |
| 40-01, difference in Serviced and Tested minutes | 116, 121, 122, 125 | 9223372036854785809, 18446744073709551614, 18446744073709551615, 9223372036854775810 | 24 |
| 40-02, qualifying bicycles | 116, 121, 122, 124, 125 | 0, 0, 0, 0, 1 | 15 |
| 40-05, percentage below local mean | 116, 121, 122, 123, 125 | 49, 0, 0, 0, 0 | 30 |
| 40-08, largest balance drawdown | 116, 124 | 4611686018427387897, 9223372036854774807 | 6 |

The 40-01 counts include the three repeat statements as well
as the original three. Only 40-01 needs results wider than BIGINT.
The 40-05 counts include all three originals and all three
revisions. For instance, a cast around a completed sum cannot
protect its accumulation. The inputs to
[SUM](https://trino.io/docs/current/functions/aggregate.html)
determine the result type. Running totals in a
[window frame](https://trino.io/docs/current/functions/window.html)
also need enough range before subtraction. Next test widening
verified integral addends before accumulation, preserving exact
division, all grouping and ordering, and any final explicit casts.
[Trino decimal arithmetic](https://trino.io/docs/current/functions/decimal.html)
still has finite precision.

## Repeat agreement and coverage

All three first and repeat pairs agreed within each path on
their verdict and observed rows. Each path returned the same
67 numerical cells and four paired overflows over 71 inputs.
Only two of the three questions, 38-05 and 39-01, gave a
number every time. The remaining pair was 40-01. No repeat
was a paired veto. Shared errors are not correct answers.

**Every reference for 39-01 was zero** because the input dates
missed its booking window. This limits the meaning of that
agreement. The separately frozen
[bounded supplement](../integer-supplement/README.md) varies
the booking interval. Never pool its results with this set.

## Method and evidence

The [protocol](protocol.md) and
[registration](../../../../packages/engine/trial/integer_transfer.py)
cover 108 opportunities in the original call ledger. They include
102 settled calls and six location prechecks. Each retained
final SQL statement went through the same opt-in draft_spread_report
with one offline response and scoped metadata. The 84 accepted
statements yielded 14 distinct revisions, exactly the same SQL as
the [earlier adapter](../candidate-adapter/README.md). Nothing in
this bank measured a new spread-specific rewrite. Unchanged SQL
shared one observation between phases within the same attempt.
Different paths and repeats always ran separately.

For the 639 reference cells the original Python calculation agreed
with SQLite on kilns and consignments and with an
[independently written bicycle calculation](../../../../packages/engine/trial/bicycle_truth.py)
on all 33 bicycle inputs. The earlier bicycle SQLite reference
agreed on 27 and overflowed on 116 and 121–125. The two unbounded
calculations agree there too. No target was removed.

The [archive](controls.jsonl) records 8,011 unique events on
isolated Trino 484, including every scoped projection, validation
and distributed plan. The [results](results.json) record 2,235
correct and 75 failed reads. Overall median and p95 were 47 and
128 ms. In the revised phase the first-pass median and p95 were
47 and 133 ms for native, 45 and 121 ms for LangChain and
46 and 121 ms for LlamaIndex. These exclude model, framework,
setup and planning time. No provider calls or incremental model
cost. The coordinator stopped.

From packages/engine, run the following offline checks.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_bicycle_truth.py tests/test_integer_transfer.py tests/test_integer_transfer_replay.py
.venv/Scripts/python -B -m trial.integer_transfer_replay
```
