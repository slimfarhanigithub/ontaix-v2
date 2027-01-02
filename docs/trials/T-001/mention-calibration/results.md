# Selection calibration results

22 December 2026 in Paris. **Reject candidate 453c7ba.** Four of
30 calculation requests matched all nine figures. None of six missing
facts received a justified refusal. Six attempted answers were blocked
before planning. The [registered screen](protocol.md) failed. No new
blind score, competitor ranking or production change.

## Full process on existing questions

| Bank | Exact calculations | No approved calculation | Correct refusals | Attempted on missing | Total |
|---|---:|---:|---:|---:|---:|
| [Clause variants](../relational-clauses/language-questions.json) | 2/18 | 16 | 0/3 | 3 | 2/21 |
| [Wording originals](../role-five/questions.json) | 2/12 | 10 | 0/3 | 3 | 2/15 |
| Combined | 4/30 | 26 | 0/6 | 6 | 4/36 |

All 39 [decisions](decisions.jsonl) used real local model calls on the
registered synthetic requests. The 36 originals represent different
phrasings of only 15 known tasks. All four correct requests cover just
two distinct tasks. Both timing calculations counted dye batches or
individual instrument checks. No repair-order calculation passed.
The timing repeats reproduced all three original texts and outcomes,
including the blocked repair-order request. They add no points.

## Failure analysis

* Before inference the typed compiler and authorizer could admit 26
  of 30 original calculations given an agreeing report type. This is
  a structural observation. The three multistage tasks and one reference
  to a visit without a released synonym remained unsupported.
* The model chose the event count on 30 of 39 calls, distinct entities on
  five, the quantity sum on two and locations and dates on one each.
  It never chose the monetary sum, a missing fact or abstention. These
  classifications were checked against the private captures. The model
  disagreed with the candidate on 22 of 26 expressible originals.
  All six unavailable requests received a proposed calculation and all
  six were blocked. No model call was lost or truncated.
* The [observations](observations.jsonl) cover 36 original and 18
  repeated reads. All 54 values matched both references, including
  six nonzero witnesses. No wrong figures, failed plans, read errors
  or timeouts. Zero wrong figures reflects narrow coverage. No result
  was calculated for the remaining original requests.

## Reproduction and cost

Two offline collections agreed on all fields except measured assessment
duration. From packages/engine, run `python -m trial.mention_replay`.
This recomputes both references, checks all job identities and
reconstructs the six admitted plans, verifies the two plans per read and all 379
audit events across 18 populations, and applies the decision criteria.
Raw replies remain private. All original results stand.

Inference took 911.93 seconds in total for 24,476 input and 265 output
tokens. Median / p95 inference was 22.75 / 32.02 seconds. Assessment
was 10.48 / 215.72 ms. Planning and execution across all 54 reads took
305.64 / 734.76 ms, excluding fixture setup. Hosted spend EUR 0.
Hardware and electricity were unmeasured.

The next development test should ask the model to review a specific
business interpretation with the question in plain language. Check
whether it can reject a wrong interpretation and name an absent fact.
Keep the independent scope, output and authorization checks. Require
another registered development pass before the next five-way comparison.
