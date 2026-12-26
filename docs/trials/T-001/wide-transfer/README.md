# Wider sums on the complete four-domain bank

21 December 2026 in Paris. The [frozen protocol](protocol.md)
compares draft_spread_report and draft_sum_report on the same
retained proposals. Both versions gave the same decisions and
figures on all 108 populations. The seven revised statements
preserved all 189 correct cells. No prior mistake disappeared.

## What passed

Every question needs a correct exact integer on all 27 assigned
populations. All 264 opportunities count. Each row describes
both versions on the 64 supported first attempts and 16 gaps.

| Draft origin | Correct | Rate | Blocked | False refusal | Wrong | Failed plan | False acceptance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 46 | 71.88% | 16 | 1 | 1 | 0 | 0 |
| LangChain | 39 | 60.94% | 23 | 0 | 1 | 1 | 0 |
| LlamaIndex | 37 | 57.81% | 26 | 0 | 1 | 0 | 0 |

All 48 unavailable questions had a correct gap decision.
Native refused the supported 36-14. The LangChain statement for
36-10 failed validation on all 27 inputs, before distributed
planning. No answer was substituted. The original [blind results](../scoped-holdout/README.md)
remain 46, 38 and 37. Later compiler revisions are development
results. The [independent sum inputs](../sum-boundaries/README.md)
are scored separately.

All seven wrong figures came from 34-05. Excluding dates with
no scoring activity can change the best calendar window.
The original filters were retained.

| Seed | Required | Native | LangChain | LlamaIndex |
| --- | ---: | ---: | ---: | ---: |
| 2 | −7 | −15 | −2 | −15 |
| 7 | −73 | −73 | 0 | −73 |
| 8 | −36 | 0 | 0 | 0 |

| Draft origin | Correct repeats of 8 | Blocked | Identical outcomes | Both numeric and equal | First cells correct of 1,728 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 4 | 4 | 5 | 3 | 1,267 |
| LangChain | 4 | 4 | 6 | 3 | 1,077 |
| LlamaIndex | 3 | 5 | 8 | 3 | 1,024 |

The other matching outcomes were vetoes on both attempts. High
agreement can therefore coexist with low numerical coverage.

## Evidence

The [audit](controls.jsonl) records 13,567 distinct events on isolated
Trino 484. Of 3,888 physical checks, 3,854 gave correct figures,
seven gave wrong ones and 27 failed before execution. Among 3,861
executed reads the median was 72 ms and p95 was 158 ms. The
[paired results](results.json) include every target, figure, error,
gap and repeat. These are local read times. They exclude setup,
planning, model and framework time. Provider calls and cost were zero.

| Draft origin | Earlier median / p95 in ms | Wider median / p95 in ms |
| --- | ---: | ---: |
| Native | 73 / 163 | 73 / 164 |
| LangChain | 73 / 162 | 73 / 162 |
| LlamaIndex | 72 / 151 | 72 / 151 |

The installed framework [preflight](preflight.json) used a separate
corpus from releases 38–40. It verified 300 offline messages per path.
Nine native, ten LangChain and nine LlamaIndex statements changed.
Proposal text, decisions, attempted answers and missing terms matched
the prior run. The bank above uses retained SQL with one offline draft
under each compiler. Neither exercise generated new model replies.

Run from packages/engine with the trial dependencies installed.

```powershell
.venv/Scripts/python -B -m trial.wide_transfer_replay
.venv/Scripts/python -B -m trial.wide_transfer_preflight
.venv/Scripts/python -B -m pytest -q tests/test_wide_transfer_study.py tests/test_wide_transfer_replay.py
```
