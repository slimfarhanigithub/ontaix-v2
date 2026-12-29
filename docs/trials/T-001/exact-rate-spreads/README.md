# Exact spreads of area rates

21 December 2026 in Paris. The opt-in calculation returned the
right integer for every retained statement on all 43 meter inputs.
It repaired **14 wrong figures, one invalid floating-point cell
and one failed cast**. Repeating the originals reproduced all
16 failures in the [earlier study](../rate-spread/README.md).

| Retained SQL for 36-19 | Original correct | Corrected | Original median / p95 | Corrected median / p95 |
| --- | ---: | ---: | ---: | ---: |
| Native | 36/43 | 43/43 | 77 / 182 ms | 110 / 248 ms |
| LangChain | 41/43 | 43/43 | 80 / 259 ms | 112 / 270 ms |
| LlamaIndex | 36/43 | 43/43 | 79 / 205 ms | 115 / 254 ms |

Native originally missed inputs 92, 95–99 and 103. Its invalid
cell on 99 became 9,223,372,036,854,775,806. LlamaIndex missed
the same seven, with overflow on 99. LangChain missed 92 and 103.
No path abstained on this one known question. There was no repeat
or unsupported question to estimate stability or false acceptance.
Keep all blind grades unchanged. The native engine remains selected.

## Scope of the correction

The [opt-in compiler](../../../../packages/engine/ontaix_engine/analytics/exact_spreads.py)
handles unrounded rates from signed charges and positive quantities,
with half-up rounding of the final spread. It checks the release
and original statement and matches the full expression tree after
removing simple source aliases. It recognizes two forms, grouped
extrema with a descending limit and window extrema with row numbers.
The grouping, filters, scale, tie rule, ordering and any explicit
final BIGINT cast have to match. It checks the generated statement
again. Do not select this mode for intermediate rounding.
Ordinary Ask is unchanged.

At most one rate per permitted area remains for each entity. With
a bound of n distinct areas, use every [LEAD offset](https://trino.io/docs/current/functions/window.html)
from one through n − 1. This covers all pairs in area order.
A missing neighbour contributes zero. If any entity exceeds the
bound the query returns null. Empty input and singletons give zero.
Trino runs here covered releases with three, four and five areas.
Tests for bounds two and six checked generated statements only.

The [arithmetic](../rate-spread/README.md) splits a scaled rate
into its whole quotient and a nonnegative remainder. The original
sums must fit [BIGINT](https://trino.io/docs/current/language/types.html).
Products of two positive BIGINT denominators fit
[DECIMAL(38,0)](https://trino.io/docs/current/functions/decimal.html).
The corresponding remainder products are smaller. Compare the
absolute difference of remainder products with its complement in
the denominator product. On a tie, adjust the whole difference
only if it is zero or the adjustment moves it away from zero.
Maximize the rounded absolute distance for each offset and compare
those maxima with CASE. This avoids passing a wide exact integer
through a floating-point intermediate.

## Wider controls

The [protocol](protocol.md) includes 40 further populations over
six releases, including 28 from two separately written suites of
[wide inputs](../../../../packages/engine/trial/wide_spread_inputs.py)
and [boundary inputs](../../../../packages/engine/trial/spread_boundaries.py).
These are authored controls. Neither model selection nor general
accuracy can be inferred from them. The exact rational extrema
and a pairwise SQLite calculation with unbounded integer rounding
agreed on all 163 targets. Each control ran at scales 1, 100 and
10,000.

| Output form | Correct | Wrong figures | Failed reads |
| --- | ---: | ---: | ---: |
| Decimal integer | 120 | 0 | 0 |
| Explicit BIGINT | 98 | 0 | 22 |

All 22 failures returned NUMERIC_VALUE_OUT_OF_RANGE. In each
of releases 34 and 40, inputs 121, 123 and 125 exceeded the final
BIGINT range at all three scales. Input 122 exceeded it at 100 and
10,000. The decimal results agreed on those same 22 targets.
The failures remain misses. None of the other controls failed.

## Reproduction and limits

The [archive](controls.jsonl) covers 2,569 distinct events in
isolated Trino 484, including setup, visible data checks, validation
and distributed plans. The [results](results.json) retain all 498
reads, including 460 correct cells, 14 wrong figures, one invalid
cell and 23 failed reads across originals, corrections and controls.
The overall read median and p95 were 90 and 208 ms. Corrected
reads generally took longer in this ordered replay. These are
shared data-plane times without planning, model or framework time.
The local coordinator stopped. No provider calls or model cost.

The [offline message checks](preflight.json) include 846 earlier
messages and 54 more with 18 constructed proposals for releases
38–40 through all three handlers. Only three of the 137 retained
statements in the earlier bank changed in this step. Those meter
statements went through the SQL transformation directly. The
largest measured template remained 8,402 bytes. No model saw the
changed guide.

Review found that a single final statement terminator could
prevent correction on the native transport. The opt-in matcher
now allows one terminator after the original safety check. In
a separate follow-up all 54 constructed messages with a trailing
terminator produced the same expected SQL through the installed
handlers. This check is outside the 900-message archive. The
pinned statements and observations are unchanged. Replay also
requires recorded DECIMAL metadata for successful corrected
outputs without an explicit BIGINT cast.

From packages/engine, run the following offline checks.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_exact_spreads.py tests/test_exact_spread_study.py tests/test_exact_spread_replay.py tests/test_wide_spread_inputs.py tests/test_spread_boundaries.py
.venv/Scripts/python -B -m trial.exact_spread_preflight
.venv/Scripts/python -B -m trial.exact_spread_replay
```
