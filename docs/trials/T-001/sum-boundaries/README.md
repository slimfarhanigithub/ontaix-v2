# Sum boundaries on independent inputs

21 December 2026 in Paris. The [registered supplement](protocol.md)
uses the five known questions with at least one revised proposal in
the [larger comparison](../wide-transfer/README.md). Two independently
written references agreed on all 60 targets. Seventeen targets lie
outside the signed BIGINT range. The 48 populations include empty and
dense inputs, ties, cancellation, hidden data and large signed adjustments.

The wider sums recovered **34 of 57 execution failures**. They retained
all 87 correct figures and all three previous vetoes. No incorrect
figure, invalid cell or new failure occurred. The 23 remaining read
failures matter even where another statement for the same question
worked. They all came from unchanged SQL.

| Draft origin | Complete questions of 5, earlier → wider | Correct cells of 60 | Failed reads | Blocked cells | Median / p95 in ms, earlier → wider |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 0 → 4 | 36 → 55 | 24 → 5 | 0 | 93 / 198 → 101 / 189 |
| LangChain | 0 → 0 | 22 → 22 | 14 → 14 | 24 | 138 / 286 → 138 / 286 |
| LlamaIndex | 0 → 3 | 29 → 44 | 19 → 4 | 12 | 88 / 238 → 94 / 238 |

## Remaining failures

| Retained input | Failed seeds | What the original widening pass could not prove |
| --- | --- | --- |
| 34-00 LangChain | 156–160 | Projected stars after filtered window aggregates |
| 34-11 LangChain | 156–160 | First and last values over daily totals with implicit subquery aliases |
| 36-00 native | 156–160 | Qualified star and null-safe comparison |
| 37-08 LangChain | 156, 158–160 | Simple CASE on the detail side of a left join |
| 37-08 LlamaIndex | 156, 158–160 | Simple CASE with positive and negative quantities |

The missing statements are 35-17 for LangChain and LlamaIndex
and 36-00 for LangChain. Keep the vetoes without inferring their
proposals. No unsupported or repeated opportunities were registered
for these five questions. No model was called. This is separate
development evidence and changes no blind score.

## Audit

The [local Trino archive](controls.jsonl) has 1,549 unique events.
All 228 checks reached a read after validation and planning.
There were 171 exact results and 57 NUMERIC_VALUE_OUT_OF_RANGE
errors. Each unchanged statement has a single observation per
seed for the two versions. The [paired results](results.json)
include both sets of grades and all errors. Median read time
was 95 ms and p95 was 238 ms including failures. Timings exclude
setup, planning, framework and model time. Provider cost was zero.
Both isolated coordinators stopped.

Run from packages/engine.

```powershell
.venv/Scripts/python -B -m trial.sum_boundary_replay
.venv/Scripts/python -B -m pytest -q tests/test_sum_scope_controls.py tests/test_sum_scope_reference.py tests/test_sum_boundary_study.py tests/test_sum_boundary_replay.py
```
