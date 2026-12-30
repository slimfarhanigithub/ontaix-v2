# Exact totals through projected columns

21 December 2026 in Paris. The new optional compiler recovered
**all 23 remaining arithmetic failures** from the [sum boundary
study](../sum-boundaries/README.md). It kept the 172 correct paired
observations and every prior veto. This regression uses known
proposals. No new model chose these statements.

## What changed

The [compiler](../../../../packages/engine/ontaix_engine/analytics/derived_sums.py)
tracks direct measures through projections from a single known
source. It checks every name before carrying a quantity or signed
amount through a star. A computed alias has no measure type. The
compiler can also widen daily totals consumed by first and last
value windows. In a simple CASE it checks the discriminator, codes
and quantity branches. For a joined input the signed quantity must
come directly from the detail table in a registered parent-to-detail
left join. The join and its predicates are preserved.

Both widening paths decline column lists at table references and
ambiguous nested names. These can swap signed amounts and nonnegative
quantities without changing the producing projection. The window
filter compiler rejects empty arguments before rewriting. Calls
still require the normal metadata, proposal, plan and result checks.
An unproved shape gets no new widening. In particular a conditional
SUM with an implicit null alternative is outside these changes.

## Measurements

We checked [all 372 opportunities](protocol.md) including 221 accepted
statements, six integer vetoes, 78 four-domain vetoes, one supported
refusal and 66 unavailable decisions. All 84 accepted statements on
the integer bank kept identical SQL. Only five statements on the
other bank changed. Each gained one decimal cast before accumulation.

| Question and origin | Prior range failures | Wider failures | Correct after change |
| --- | ---: | ---: | ---: |
| 34-00 LangChain | 5 | 0 | 39/39 |
| 34-11 LangChain | 5 | 0 | 39/39 |
| 36-00 native | 5 | 0 | 39/39 |
| 37-08 LangChain | 4 | 0 | 39/39 |
| 37-08 LlamaIndex | 4 | 0 | 39/39 |

Each statement has 27 earlier inputs and 12 separate boundary inputs.
All recoveries occurred in the latter. The [full results](results.json)
count a question only if every assigned input passed. Identical
statements keep their verified previous observations.

| Boundary study | Before of 5 | After of 5 | Correct cells of 60 | Still blocked |
| --- | ---: | ---: | ---: | ---: |
| Native | 4 | 5 | 60 | 0 |
| LangChain | 0 | 3 | 36 | 2 |
| LlamaIndex | 3 | 4 | 48 | 1 |

These five questions had no repeat or unavailable opportunities.
On the [full four-domain regression](../wide-transfer/README.md)
the scores remain 46, 39 and 37 of 64. Identical outcomes on
repeats remain five, six and eight of eight. Each path returned
three matching numeric pairs and accepted zero of 16 unavailable
questions. Seven wrong figures on 34-05, the native refusal on
36-14 and all 27 failed validations on 36-10 remain visible.
The original blind results are unchanged.

## Cost and audit

The [fresh archive](controls.jsonl) contains 3,052 distinct events on
117 scoped Trino 484 populations. Both versions ran after validation
and distributed planning on each population. Of 390 checks, 367
were correct and 23 failed with NUMERIC_VALUE_OUT_OF_RANGE. There
were no wrong figures, invalid results or failed plans in these new
reads. The isolated coordinator stopped.

| Compiler | New reads | Median | p95 |
| --- | ---: | ---: | ---: |
| Previous | 195 | 109 ms | 251 ms |
| Derived | 195 | 121 ms | 245 ms |

These times include failed reads and exclude setup and planning.
The result file also contains earlier timings on unchanged inputs.
No new model or external agent was called. Incremental provider
cost was zero. In the separate offline handler check all 300 messages
per approach matched the [prior trace](../wide-rankings/preflight.json).

Run from packages/engine with the trial dependencies installed.

```powershell
.venv/Scripts/python -B -m trial.derived_sum_replay
.venv/Scripts/python -B -m trial.derived_sum_preflight
.venv/Scripts/python -B -m pytest -q tests/test_derived_sum_study.py tests/test_derived_sum_replay.py tests/test_derived_sums.py tests/test_derived_guards.py tests/test_lineage_negative.py tests/test_derived_adapter.py
```
