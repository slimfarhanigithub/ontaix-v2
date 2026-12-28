# Wide integer sums

21 December 2026 in Paris. **All 60 failed observations from the
previous opt-in compiler now match the exact references.** All
1,060 previously correct changed observations stayed correct.
The three paths returned to **25/27 (92.59%)** on the full stress
regression. They remain tied. This result measures recompiled
SQL on known questions. It does not change the original blind
score or establish a lead.

| Path | Stress before | Stress after | Correct first cells after | Unchanged vetoes | Bounded before and after |
| --- | ---: | ---: | ---: | --- | ---: |
| Ontaix native | 21/27 | 25/27 | 587/639 | 39-03, 40-03 | 25/27 |
| LangChain | 21/27 | 25/27 | 601/639 | 39-02, 39-03 | 25/27 |
| LlamaIndex | 21/27 | 25/27 | 601/639 | 39-02, 39-03 | 25/27 |

Each path recovered 16 first cells on 40-01, 40-02, 40-05
and 40-08. It also recovered four repeat cells on 40-01.
For example, the change in minutes on input 122 was
18,446,744,073,709,551,615. The running balance drop on input
116 was 4,611,686,018,427,387,897. All three paths now return
both integers. No wrong figures, invalid results, nulls,
new blocks, planning errors or read failures were observed.

Each path still withheld two supported answers. They account for
52 stress cells for native and 38 for each peer. All paths matched
300 of 324 bounded cells, with 24 withheld. The six gap decisions
per path remain correct with no false acceptances. The three
repeat pairs per path now agree numerically on all 71 stress
and 36 bounded cells. Recompiling repeat proposals does not
test the stability of new model calls.

## What changed

The opt-in [wide sum compiler](../../../../packages/engine/ontaix_engine/analytics/wide_sums.py)
casts proven integral addends to DECIMAL(38,0) before
[SUM](https://trino.io/docs/current/functions/aggregate.html).
Casting a finished total cannot prevent overflow inside the
aggregate. The same issue applies to running totals over a
[window frame](https://trino.io/docs/current/functions/window.html).

A measure must trace through direct projections to the released
quantity or signed amount. A conditional input must select one
measure with a zero fallback. Only a nonnegative quantity may be
negated before this cast. An expression cannot acquire the measure's
type just by reusing its name. The matcher excludes joins, unsupported
casts, multi-argument extrema, computed frame bounds, ambiguous
sources and ordinary division. It checks tokens, replaces only the
proven operands, reparses the entire statement against the intended
tree and reruns the release checks. Metadata and planning gates
remain mandatory. The ordinary Ask path is unchanged.

For 40-05 the compiler first recognizes the exact final percentage.
Every occurrence of a repeated eligible sum must be widened in
the resulting quotient and remainder. Starting with SQL that
already includes a generated remainder would fail the check for
ordinary division. We used the original retained SQL and compared
with the previous compiler's output. No proposal was inferred
from an earlier veto.

This is a finite-range improvement. Sums, scaled numerators and
differences must fit [decimal arithmetic](https://trino.io/docs/current/functions/decimal.html).
The compiler can leave an unrelated or unproven sum in its
original type. The check does not guarantee that all integer
expressions in arbitrary SQL will be safe. Other explicit result
limits still apply, including the 22 out-of-range final BIGINT
casts in the [spread controls](../exact-rate-spreads/README.md).

## What the regression measures

The [protocol](protocol.md) freezes the
[registration](../../../../packages/engine/trial/wide_sum_study.py)
of all 108 original opportunities. Each of the 84 retained SQL
statements was recompiled offline. All 28 changes ran on every
assigned input, including statements with no previous failure.
The other 56 retained exactly the previous SQL and results.
The 18 gap decisions and six supported vetoes are unchanged.
Repeats are separate from first attempts.

| Questions | Changed statements | Inputs each | Physical checks |
| --- | ---: | ---: | ---: |
| 38-06 and 38-08 | 4 | 31 | 124 |
| 39-00 and 39-04 | 6 | 31 | 186 |
| 40-01, including repeats | 6 | 45 | 270 |
| 40-02, 40-04, 40-05 and 40-08 | 12 | 45 | 540 |

The earlier [integer stress](../integer-transfer/README.md)
recorded 75 failed physical reads across *both* SQL versions.
Fifteen of those are the superseded percentage statements on
40-05. The previous opt-in candidate for this comparison
had 60 failed observations, counting first and repeat attempts.
Keep every original result. Reusing an observation for identical
SQL does not make it an independent measurement.

## Evidence and latency

The [archive](controls.jsonl) covers 5,017 distinct events in
isolated Trino 484, including every visibility check, validation,
distributed plan and revised read. The [results](results.json)
preserve each reference, observed value and comparison. Of 1,120
new reads, 784 were on the stress set and 336 on the supplement.
All returned one correct integer. The audit includes 940 integral
DECIMAL cells, each checked against its original typed value.
Another 1,218 stress observations and 672 bounded observations
came from unchanged SQL in the two pinned prior result files.

Median and p95 were 59 and 152 ms for the 1,120 new reads.
Native recorded 59 and 143 ms on 363 reads, LangChain 59 and
162 ms on 394 reads and LlamaIndex 59 and 148 ms on 363 reads.
These cover different mixes of revised statements on a shared
data plane, excluding model, framework, setup and planning time.
The combined summaries also include the earlier times on
identical SQL. Neither timing measures application speed.
The coordinator stopped. No provider calls or model cost.

## Handler checks

Review identified a difference in how the peer transports and
native path treated repeated trailing statement terminators.
The optional [adapter](../../../../packages/engine/trial/candidate_adapter.py)
now checks the original content before using the normalized SQL.
The [offline transport test](../../../../packages/engine/trial/wide_sum_preflight.py)
sent each of the 28 proposals through all three installed handlers.
The 168 messages with zero or one final terminator produced the
expected SQL. The 84 messages with two terminators were rejected.
These constructed inputs test handler agreement. No model chose
a new proposal.

From packages/engine, run the following offline checks. The final
command requires the existing framework environment.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_wide_sums.py tests/test_wide_sum_study.py tests/test_wide_sum_replay.py
.venv/Scripts/python -B -m trial.wide_sum_replay
.venv/Scripts/python -B -m trial.wide_sum_preflight
```
