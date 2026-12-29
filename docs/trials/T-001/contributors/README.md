# Counting contributors to an exact share

21 December 2026 in Paris. The [four-domain comparison](../scoped-holdout/README.md)
included a question about meters with positive monthly charges. The
original native draft was blocked. Its SQL was discarded. We can
test whether a plan expresses that request without guessing why the
draft was rejected. The opt-in plan matched all five independently
graded results for 36-11. The original score remains 46/64.

## Operation

The caller supplies an authorized event view with unique event keys,
a non-null entity identifier, date, exact status, signed cents,
nonnegative quantity, a verified flag and an allowed area. Related
releases use only the authorized details. The operation has no access
to parent attributes or raw source rows.

The [compiler](../../../../packages/engine/ontaix_engine/analytics/contributors.py)
filters by codes and flag first. Within each chosen grouping, it totals
the measure for each entity before discarding nonpositive totals.
This ordering matters. A credit can reduce a positive charge or cancel
it entirely. A group can use area, code or all events, and a
[calendar period](https://trino.io/docs/current/functions/datetime.html)
from day to year or all dates. Weeks start on Monday.

For a positive fraction at most one, the smallest contributor count
is the shortest prefix of descending totals that reaches that share.
No smaller set can do better than the same number of largest amounts.
The query uses a [running sum](https://trino.io/docs/current/functions/window.html)
and counts each contributor whose preceding total is still below the
target. Ties use entity ID for a stable order and do not change the
minimum. A group without a positive total adds zero to the final count.

For instance, signed totals of 80, 20, zero and −200 leave 100.
Reaching 80% takes one contributor. Reaching 80.0001% takes two.
The comparison uses exact products. Both parts of the fraction are
integers from 1 to 1,000,000. Positive totals must fit 31 decimal digits
and each sum must fit its intermediate type. These bounds keep a
[decimal product](https://trino.io/docs/current/functions/decimal.html)
within 38 digits. Out-of-range values must fail instead of rounding.

## Evidence and limits

Six [authored plans](../../../../packages/engine/trial/contributor_study.py)
ran on each of 38 visible populations. Twenty came from the earlier
parcel, production, meter and agreement data. Eighteen came from the
[new synthetic data](../candidate-adapter/README.md) for kiln steps,
consignments and bicycle sessions. The six cases cover monthly positive
charges, weekly quantities grouped by code, all positive balances,
filtered daily event counts and near-zero and near-full shares.

We checked each result against [two calculations](../../../../packages/engine/trial/contributor_reference.py).
Python subtracts sorted amounts from an exact fractional target.
SQLite finds the first position to reach the share using the opposite
tie order and an exact integer comparison. The references agreed on
another 912 combinations of groups, measures, flags and fractions.
For the original meter question, two prior independent references
also agreed on **0, 25, 2, 15 and 80**.

As a separate local check we enumerated all multisets of up to six
entity totals drawn from −7, 0, 1, 2, 5 and 11. For each of six shares
(1, 1/3, 4/5, 2/3, 999999/1000000 and 1/1000000), we considered all
subsets of positive contributors and took the smallest size meeting
the threshold. Both references matched in all 5,544 cases. This checks
the reference logic without assuming that descending order is optimal.

All 228 [Trino results](results.json) matched. We verified all 1,345
[events](controls.jsonl) on an isolated Trino 484 coordinator, including
the scoped identities, authorized columns and rows, validation and
distributed plans before reads. No planning failures, read errors,
wrong numbers, nulls or invalid cells. Median read time was 89 ms and
p95 was 252 ms, excluding setup, planning and model time. The coordinator
was stopped.

The optional draft_contributor_report path adds one instruction.
The installed native, LangChain and LlamaIndex handlers regenerated
102 request templates on the previous three-domain bank. The largest
was 8,484 bytes under the 8,500-byte check. All 108 scripted replies
produced the expected SQL or rejected a zero denominator. This leaves
little prompt space. A future study will need to recheck size and
quality for its own inputs.

The operation assumes the user wants a sum of minimum counts and a
positive-only base after aggregation. It cannot answer requests for
the contributors' identities, all ties at a boundary or negative shares.
No model chose the plans. There was no spending or new blind comparison.
Ordinary Ask and the frozen comparison records are unchanged.

Run from packages/engine. The last command requires the installed
comparison libraries. None of these replay commands sends a model
request or runs a live source query.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_contributors.py tests/test_contributor_replay.py
.venv/Scripts/python -B -m trial.contributor_replay
.venv/Scripts/python -B -m trial.contributor_preflight
```
