# Comparing signed rates near rounding boundaries

21 December 2026 in Paris. **All three archived statements missed
the rate-spread question** on the expanded regression. All matched
on the first 27 inputs. Sixteen additional synthetic populations
exposed failures in every path. The earlier grades remain unchanged.

| Path | Previous inputs | Additional inputs | Correct out of 43 | Wrong figures | Invalid cells | Read failures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 27 | 9 | 36 | 6 | 1 | 0 |
| LangChain | 27 | 14 | 41 | 2 | 0 | 0 |
| LlamaIndex | 27 | 9 | 36 | 6 | 0 | 1 |
| Authored control, unscored | 27 | 16 | 43 | 0 | 0 | 0 |

No draft abstained. There were no nulls or planning failures. This
one supported question has no repeat or unsupported counterpart,
so there is no new estimate of stability or false acceptance. This
check measures arithmetic on fixed proposals. It cannot measure
the accuracy of a new model or establish a lead in a blind study.

## Every failure

Figures are whole hundredths of a cent per minute. All three
statements divide each pair of totals before subtracting the rates.
Native and LlamaIndex used DOUBLE. LangChain used DECIMAL(38,12).

| Input | Exact | Native | LangChain | LlamaIndex |
| --- | ---: | ---: | ---: | ---: |
| 92 | 92 | 93 | 93 | 93 |
| 95 | 1 | 0 | 1 | 0 |
| 96 | 2 | 0 | 2 | 0 |
| 97 | 2 | 0 | 2 | 0 |
| 98 | 1 | 0 | 1 | 0 |
| 99 | 9,223,372,036,854,775,806 | Invalid DOUBLE | Correct | Overflow |
| 103 | 0 | 1 | 1 | 1 |

On 92, the exact scaled difference is just below 92.5. On 103
it is just below 0.5. Input 104 changes the second denominator
by two minutes and crosses that boundary. Each path returned one
on both 103 and 104. A fixed number of decimal places can collapse
the difference before final rounding. On 95 through 98 subtracting
nearby large rates after floating-point division lost the distance.

On 99 the native statement returned 9.223372036854776e+18.
The [integer-cell check](../../../../packages/engine/ontaix_engine/analytics/precise_draft.py)
rejects floating-point values outside the exact range. Converting
this one to an integer yields 9,223,372,036,854,775,808. The
LlamaIndex cast failed with NUMERIC_VALUE_OUT_OF_RANGE. No
substitute number was scored.

## Verification

The [protocol](protocol.md) and [input register](../../../../packages/engine/trial/spread_study.py)
preserve all three retained attempts at 36-19. For each meter and
depot sum charges and minutes only on jobs with positive minutes.
Compute the largest within-meter difference in cents per minute,
multiply by 100 and round the final distance to the nearest integer,
taking exact halves up. Return zero without a pair. This is a
regression on a known question. Every input must pass. Forty-three
populations of one question still represent one question.

The [additional inputs](../../../../packages/engine/trial/spread_inputs.py)
cover sparse and dense jobs, zero minutes, reversals, ties, equal
negative rates, charges of opposite signs, half steps and adjacent
values near a half. Each includes an excluded depot. All 43 targets
agree between Python, which compares exact rational extrema, and
SQLite, which enumerates unordered pairs and uses integer division
and remainder on unbounded products. The 19 inputs shared with the
[calendar transfer](../calendar-transfer/README.md) reproduce its
57 observations and targets.

### Separately authored control

The control uses [Trino decimal arithmetic](https://trino.io/docs/current/functions/decimal.html)
after the original BIGINT totals. It is valid here because the
release admits **at most three depots**. At a given meter we order
depots by name and pair each one with its successor. At the end,
[LEAD and FIRST_VALUE](https://trino.io/docs/current/functions/window.html)
close the cycle. This covers every pair for two or three depots.
A single depot contributes zero. With four depots the extreme rates
could be at nonadjacent positions. Do not extend this control to
larger groups without enumerating the missing pairs.

For each rate scaled by 100, split its numerator into a whole
quotient and a remainder. Add the positive denominator to any
negative remainder before calculating the quotient. Each rate
is then q + r/d with 0 ≤ r < d. For a pair of rates let z be the
difference between whole quotients. The signed fractional difference
is t/m where t = r₁d₂ − r₂d₁ and m = d₁d₂. Each product fits
DECIMAL(38,0) for positive BIGINT denominators. Each remainder
product is nonnegative and strictly smaller than m.

Compare |t| to m − |t| to avoid doubling a large remainder. If
greater, move z by one unit in the direction of t. At equality move
only if z is zero or its sign agrees with t. Then take the absolute
value and maximize across the pairs. Rounding nonnegative distances
is monotone, so the largest rounded distance equals the rounded
largest distance. No path receives credit for this calculation.

Four extra offline reference tests cover an exact half with zero
whole difference in either direction and with either sign.
They were added separately and are outside the 43-input run.

## Audit

The [archive](controls.jsonl) records 1,039 distinct events in
isolated Trino 484. It covers the released columns, visible rows,
setup, validation, distributed plans and all 172 answer reads.
The [results](results.json) record every value, expected answer,
error and read time. There were 156 correct cells including 43
authored controls, 14 wrong figures, one invalid cell and one
failed read. No provider calls or incremental model cost. The
coordinator stopped.

The overall read median and p95 were 97 and 273 ms. Corresponding
figures were 92 and 264 ms for native, 92 and 276 ms for LangChain,
106 and 238 ms for LlamaIndex and 110 and 245 ms for the control.
These cover shared query execution only. They exclude planning,
model, framework and setup time. They cannot rank application speed.

The next engine task is to verify a reusable exact calculation
under the same scope and precision checks. A separately authored
answer must never replace a failed draft in this report.

From packages/engine, run the following offline checks.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_spread_inputs.py tests/test_spread_study.py tests/test_spread_replay.py
.venv/Scripts/python -B -m trial.spread_replay
```
