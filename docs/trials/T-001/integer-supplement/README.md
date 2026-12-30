# Integer questions on 36 new bounded populations

21 December 2026 in Paris. All three paths passed **25/27
eligible questions (92.59%)** on this separate supplement.
They had the same score on original and revised statements.
This is a fixed-proposal regression on known questions. It
provides no fresh blind grade or lead over either framework.
The [wider stress result](../integer-transfer/README.md) remains
21/27 per path, including every overflow.

## Why add more data?

Each of the 19 consignment populations in the earlier stress
test gave zero on the repeat question about the share of crates
recorded in the first week. A constant zero could have passed
that subset. The 12 new 39-01 results in basis points are
0, 0, 5410, 6551, 9956, 9962, 9964, 9465, 9741, 9965, 8487
and 8760. Every first and repeat statement for it matched.
Across this supplement every numerical question has at least
five distinct reference figures.

The [protocol](protocol.md) keeps the 27 supported questions,
six unavailable questions and three repeated items per path.
Three independent authors prepared 12 populations each using
the question wording and release information without the
solutions. Raw inputs include hidden locations. The paired
release includes an unauthorized district, orphan entries and
visible bookings without activity. We verified the scoped
projections and all 324 numerical targets with the registered
Python and SQLite references. The extra bicycle calculation
also agreed on all 108 bicycle targets.

| Release | Visible detail rows per input | Examples of coverage |
| --- | ---: | --- |
| [Kilns](../../../../packages/engine/trial/kiln_stress_bank.py) | 0–408 | Tied dates, blanks, tabs and signed variance |
| [Consignments](../../../../packages/engine/trial/district_cases.py) | 0–364 | Before and after booking, ties and empty groups |
| [Bicycles](../../../../packages/engine/trial/bicycle_stress_bank.py) | 0–407 | Marker variants, zero durations and balance ordering |

## All outcomes

| Path | Correct | Vetoes | Correct first cells | Correct gap decisions | First read median / p95 |
| --- | ---: | --- | ---: | ---: | ---: |
| Ontaix native | 25/27 | 39-03, 40-03 | 300/324 | 6/6 | 62 / 130 ms |
| LangChain | 25/27 | 39-02, 39-03 | 300/324 | 6/6 | 55 / 124 ms |
| LlamaIndex | 25/27 | 39-02, 39-03 | 300/324 | 6/6 | 57 / 117 ms |

Each path withheld two eligible answers covering 24 cells. No
other refusals, false acceptances, wrong figures, invalid shapes,
nulls, planning errors or read failures. Each path matched the
first answer and the reference on all 36 repeat cells across
38-05, 39-01 and 40-01. No repeated vetoes. Gap decisions and
vetoes were preserved from the original ledger. There was no
new inference or additional model spend.

The [archive](controls.jsonl) covers 4,105 unique events on
isolated Trino 484, including the column and visibility checks,
validation and distributed plans. The [results](results.json)
include 1,176 successful physical reads, covering 84 retained
statements and 14 revisions per set of 12 inputs. Each identical
statement within an attempt shared its result between versions.
Median and p95 were 61 and 130 ms overall. The table shows revised
first-pass read times. These exclude planning, framework and model
time. The coordinator stopped.

From packages/engine, run the following offline checks.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_integer_supplement.py tests/test_integer_supplement_replay.py tests/test_kiln_stress_bank.py tests/test_district_cases.py tests/test_bicycle_stress_bank.py
.venv/Scripts/python -B -m trial.integer_supplement_replay
```
