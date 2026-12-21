# Integer products in cumulative shares

21 December 2026 in Paris. The [calendar transfer](../calendar-transfer/README.md)
exposed four execution failures in two previously accepted statements.
A further 16 independently generated inputs exposed eight more.
The opt-in compiler **corrected all 12 overflows**. Both affected
statements came from LlamaIndex. The original native veto on 36-11
remains. This is a regression study on known questions.

## Outcomes

A numerical attempt passes only when every input returns one exact
integer. The two questions were chosen because of arithmetic failures.
Both first attempts are counted for each path.

| Original path | 34-19 archived → candidate | 36-11 archived → candidate | Complete answers of two |
| --- | ---: | ---: | ---: |
| Native | 35 → 35 | Blocked → blocked | 1 → 1 |
| LangChain | 35 → 35 | 35 → 35 | 2 → 2 |
| LlamaIndex | 28 → 35 | 30 → 35 | 0 → 2 |

On 34-19, order strictly positive adjustments by amount and event ID
at each hub and include the first event to reach 75% of the total.
Sum the selected quantities. On 36-11, group by depot, month and meter
first. Count the minimum number of meters accounting for 80% of
positive net charges in each depot-month and sum the counts.

| Archived LlamaIndex query | Inputs with NUMERIC_VALUE_OUT_OF_RANGE | Expected figures in the same order |
| --- | --- | --- |
| 34-19 | 54, 61, 65, 82, 83, 84, 85 | 21, 14, 16, 62, 19, 19, 16 |
| 36-11 | 54, 82, 83, 84, 85 | 2, 3, 2, 2, 4 |

There were no other read errors, wrong figures, null or malformed
cells or failed plans. Each of the five available candidate statements
returned 35 correct figures. All 114 overlapping observations before
correction matched the calendar archive, including the 19 unexecuted
native cases. The full set has 35 unexecuted cases for the same
single native veto. No SQL was reconstructed. There were no repeats
or unavailable questions in this subset, so it cannot measure
stability or false acceptance. No model was called. No blind score
or previously reported result changes.

## Correction

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/integer_products.py)
recognizes one final comparison of two integer products in a WHERE
clause or a single CASE condition under SUM. Each side must have a
positive integer literal within the signed 64-bit range and a column
proven integral by following the released metadata and projections.
A direct column, its sum, a difference of integer columns and an
integer value with a zero fallback can qualify. The compiler changes
only the two literal tokens. Casting the result after multiplication
would leave the overflow in place.

Each factor fits 19 decimal digits. Even the product of the maximum
absolute [BIGINT values](https://trino.io/docs/current/language/types.html)
fits 38 digits. Each literal is cast to DECIMAL(19,0) before
multiplication under [Trino decimal arithmetic](https://trino.io/docs/current/functions/decimal.html).
The original sums and differences must still fit their input types.
The comparison, ordering, tie rule, nulls and first matching event
are preserved.

The compiler declines unproven projections, fractional or inexact
types, ambiguous names, alias column lists, comments, alternate
function spellings, empty arguments and unsupported syntax. Scope
checks precede and follow the change. The new SQL must parse as the
original tree with only the intended casts. Only `draft_product_report`
opts in. It preserves one attempt and caller-side planning. Tests
cover metadata drift before model access and planner rejection.
The ordinary Ask path is unchanged.

## Independent measurements

Each release has 27 earlier inputs and eight [additional populations](../../../../packages/engine/trial/product_inputs.py).
The additional rows cover ties, leap day, signed cancellation, a
cent on either side of the threshold near the 64-bit ceiling, dense
and sparse activity and an excluded location. The [study](../../../../packages/engine/trial/product_study.py)
checks each target against the original Python code and a SQLite
calculation. Python compares cumulative products using unbounded
integers. For positive integer total T, SQLite compares the prior
total to T minus the integer quotient of T by four or five. That is
the smallest integral amount reaching the specified share.

The earlier SQLite calculation for 36-11 promoted overflowing
products to [floating point](https://www.sqlite.org/lang_expr.html)
and gave two instead of three on input 82. The exact references
agree on all 70 inputs. Retain the old reference for diagnosis.
Further controls compare two products whose positive 19-digit
multipliers differ by one. All 210 sign checks matched independent
totals for the negative, zero and positive amounts.

The [offline handler comparison](preflight.json) reproduced the
819 earlier messages. Another 27 scripted responses matched across
the three installed handlers. Exactly two of 137 retained statements
changed under the added rule. No provider saw a new question.

The [Trino 484 archive](controls.jsonl) records 2,212 distinct events
including setup, checks of scoped rows and metadata, validation,
distributed plans and 455 reads. There were 443 correct figures and
12 errors in the original statements. The [results](results.json)
include every read and veto. The study fingerprint covers all
statements, populations, setup commands and reference targets.

`6142b7a67483cfde4a5a46c025e0aef227a78d50c8cc823f36309819a2c6a8b4`

The median read was 52 ms and p95 was 131 ms. For the available
candidate queries the corresponding timings were 68 and 185 ms
for native, 61 and 158 ms for LangChain, and 63 and 135 ms for
LlamaIndex. Native had one available query, the others had two.
These are shared execution timings. They exclude planning, setup,
framework and model latency. Incremental provider cost was zero.
The isolated coordinator stopped.

From packages/engine, run the following offline checks. The final
command uses the installed comparison libraries.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_integer_products.py tests/test_product_inputs.py tests/test_product_study.py tests/test_product_replay.py
.venv/Scripts/python -B -m trial.product_replay
.venv/Scripts/python -B -m trial.product_preflight
```
