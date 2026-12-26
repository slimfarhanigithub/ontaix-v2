# Calendar and signed inputs across the four domains

**Native answered 47 of 64 supported questions on all 19 inputs.**
Sixteen proposals remained blocked. The refusal on 36-14 also
remained. This is a replay on previously seen questions. The
original 25/27 blind tie on different domains stands.

## First attempts

| Path | Correct of 64, archived → candidate | Blocked | False refusal | Failed plan | Read error | Wrong figure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 47 → 47 | 16 | 1 | 0 | 0 | 0 |
| LangChain | 38 → 40 | 23 | 0 | 2 → 1 | 0 | 1 → 0 |
| LlamaIndex | 36 → 36 | 26 | 0 | 0 | 2 | 0 |

All three correctly declined 16 unavailable questions each in the
original archive. Zero false acceptances. No null or malformed cells.
The 64 supported questions per path are the denominator. The breakdown
below counts correct candidate answers per release and per input.

| Path | Parcel events of 16 | Productions of 16 | Meter jobs of 16 | Agreements of 16 | Correct cells of 1,216 | Blocked | Refused | Failed plans | Failed reads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 15 | 13 | 9 | 10 | 893 | 304 | 19 | 0 | 0 |
| LangChain | 14 | 10 | 7 | 9 | 760 | 437 | 0 | 19 | 0 |
| LlamaIndex | 12 | 9 | 6 | 9 | 718 | 494 | 0 | 0 | 4 |

Of the 1,216 targets, **867 are zero**. The first-pass success
of 34-05 on these inputs does not remedy the two earlier negative
totals that some of these statements missed. Keep the
[earlier misses](../four-domain-transfer/README.md) in regression.

## Repeats

| Path | Correct of 8, archived → candidate | Wrong | Blocked | Identical after compilation | Blocked twice | Both numeric | Same numbers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 3 → 4 | 1 → 0 | 4 | 5 | 2 | 3 | 3 |
| LangChain | 3 → 4 | 1 → 0 | 4 | 6 | 3 | 3 | 3 |
| LlamaIndex | 3 → 3 | 0 | 5 | 8 | 5 | 3 | 3 |

Identical means the same verdict and rows as the first attempt.
Every path had only three pairs with two numerical results on every
input. Matching vetoes explain much of the apparent stability.

## Failures and changes

- On 34-04 the archived native and LangChain repeats gave 70 on
  input 56. Both now give 67. Three other changed percentage
  statements preserved correct answers.
- On 36-14 the archived LangChain first attempt gave zero instead of
  13 on inputs 53, 54 and 60 through 63. It gave 8 instead of 32 on
  input 71. The [mean correction](../exact-mean-comparisons/README.md)
  matched on all 19. These seven failures overlap that prior check.
- Trino rejected all 19 archived LangChain plans on 34-00 and all
  19 on 36-10. The [filtered minima](../filtered-windows/README.md)
  corrected 34-00 on all inputs. MAX_BY on 36-10 remains unsupported.
- Trino reported NUMERIC_VALUE_OUT_OF_RANGE on two LlamaIndex
  statements. For 34-19 the expected quantities were 21, 14 and 16
  on inputs 54, 61 and 65. For 36-11 the expected count was two on
  input 54. Both statements compare products of running amounts
  and small integers. Keep all four failures in the archive.

## Method and coverage

On 21 December 2026 in Paris we used the archived drafts from the
[scoped study](../scoped-holdout/README.md) with the opt-in
`draft_mean_report` at f958048. These are regressions. None of the
questions are new. No model chose SQL or a new operation. Neither the
previous [four-domain transfer](../four-domain-transfer/README.md)
nor the [blind comparison](../integer-holdout/README.md) changes.

The [register](../../../../packages/engine/trial/calendar_study.py)
includes all 264 opportunities. For each of the 137 retained statements,
check authorization before and after compilation and apply the same
compiler to every path. Two versions of seven statements differ. For
all other SQL we use one observation for both versions within the same
attempt. A repeat is always a separate opportunity. The 78 discarded
proposals and one false refusal stay as misses. The 48 unsupported
attempts use their original judgments and receive no numerical credit.
No attempt was inferred from a digest.

Across four releases there are 76 populations. Include seeds 50 through
56 from the [calendar inputs](../../../../packages/engine/trial/week_inputs.py)
and seeds 60 through 71 from the [signed inputs](../../../../packages/engine/trial/mean_inputs.py).
These include single-week groups, multiweek groups, repeated dates,
hidden rows, absent parents, sparse and dense inputs and near ties at
large magnitudes. Many expected numbers are zero. The [source fixtures](../../../../packages/engine/trial/related_fixture.py)
apply the same visibility rules as the original release. Each query
requires a single exact integer answer on all 19 inputs. Missing or
failed results are misses. A question with multiple input failures is
still one miss. Per-input counts are dependent observations.

The candidate, retained drafts, commands, visible data and references
were hashed before execution. The digest is
`85b50ad0fe4abcd44794c1dd788c6a0926be23502d66e62e768736c2ae2b8494`.

### Reference checks

Python and SQLite agreed on all 1,520 targets including missing
facts after using the [calendar references](../../../../packages/engine/trial/week_reference.py)
for 36-14. On input 54 the original SQLite comparison multiplied
two pairs of integers to 11,000,000,000,000,000,000 and
11,000,000,000,000,000,002. Both products exceed the signed 64-bit
range. [SQLite arithmetic](https://www.sqlite.org/lang_expr.html)
lost that two-unit distinction. The old query gave zero. The exact
answer is 13. The replacement groups on Sunday in SQLite and uses
unbounded integer products. The Python check uses ISO weeks and
fractions. Both also match the earlier Python implementation.
The existing [36-19 correction](../../../../packages/engine/trial/transfer_reference.py)
remains in force. We preserved all historical inputs and results.

## Audit

The [archive](controls.jsonl) contains 9,501 distinct Trino 484 events,
including scoped metadata and data checks, setup and planning on the
isolated coordinator. Validation and distributed planning preceded
each read. Across both versions the 2,736 evaluations yielded 2,685
correct figures, nine wrong figures, 38 planning failures and four
execution failures. See the [complete results](results.json) for the
two versions of every attempt, including individual values and errors.

Across 2,698 reads including failures, the median was 64 ms and p95
was 152 ms. By origin of the draft, candidate median and p95 were
66 and 160 ms for native, 65 and 153 ms for LangChain and 63 and
142 ms for LlamaIndex. These times cover only the shared data plane.
They exclude the model, framework, setup and planning. Incremental
provider cost was zero. The isolated coordinator stopped.

## Budget check for a new comparison

At 09:23 Paris on 21 December 2026 the approved trial account listed
one deployment, gpt-6-sol 2026-09-22 on DataZoneStandard. There was
no batch deployment. Microsoft describes [Data Zone Batch](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/deployment-types)
as a separate deployment with a 24-hour turnaround target. The stated
50% saving does not establish a price or availability for this model.

Using the [archived rates and limits](../../../../packages/engine/trial/candidate_budget.py),
102 simultaneous outstanding requests would require EUR 2.454582692400
at their full bounds. Even half that exposure is EUR 1.227291346200,
above the EUR 0.306556379850 outside the confirmation reserve. This
is a hypothetical single submission. The actual synchronous protocol
allows at most four outstanding requests. Its [historical costs](../candidate-adapter/README.md)
already exceed the available amount even one request at a time.
No deployment change, file submission or new paid call was made.

From packages/engine, run the following offline checks.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_calendar_study.py tests/test_calendar_replay.py tests/test_transfer_replay.py
.venv/Scripts/python -B -m trial.calendar_replay
```
