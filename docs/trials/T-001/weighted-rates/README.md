# Whole percentages at arithmetic boundaries

21 December 2026 in Paris. The [blind comparison](../integer-holdout/README.md)
remains a 25/27 tie on its original inputs. On additional development
inputs the saved rate proposals gave **17 wrong numbers in 120 reads**.
The new opt-in compiler corrected all 17 and preserved the 103 correct
numbers. This is a result on four previously seen questions. It cannot
establish a new blind score, a competitive lead or general readiness.

## What failed

We retained all 12 first proposals for 38-01, 39-01, 39-06 and 40-05
from the three paths at 45cfbe8. Each had passed the original six
populations. A separate data author created six new populations per
domain targeting empty denominators, rounding and floor thresholds.
Each path answered one question per kiln population, two per consignment
population and one per bicycle population. That gave 24 answers per
path. All 72 were correct. We added four more populations per domain
to probe larger integers and signed ties. All 17 errors occurred in
this second set. All attempts and both sets remain in the denominator.

| Original proposal source | First 18 new populations | Next 12 | All new | After common compiler on all new |
| --- | ---: | ---: | ---: | ---: |
| Native | 24/24 | 13/16 | 37/40 | 40/40 |
| LangChain | 24/24 | 9/16 | 33/40 | 40/40 |
| LlamaIndex | 24/24 | 9/16 | 33/40 | 40/40 |

**Weighted percentages.** At seed 6, all three paths returned 1
instead of 0 on each of three questions. In 38-01 the numerator
after multiplying by 10,000 was 200,000,000,000,000,000 and the
denominator was 400,000,000,000,000,001. That fraction is just
below one half. In 39-01 and 40-05 the scaled numerator was exactly
one less than that denominator. Flooring must give zero. These
are artificial BIGINT boundary inputs, well beyond the small
weights in the original study. They test arithmetic limits and do
not represent typical business volumes.

**Signed differences.** Both peer proposals produced a magnitude
of 187 instead of 188 on each of seeds 6 through 9 for 39-06.
For example, (1/5 − 7/32) × 10,000 is exactly −187.5. Both proposals
converted counts to floating point before subtracting. The native
proposal used a different expression and was correct on these cases.
That expression is outside the new compiler and has no general proof
of exactness. All [observations](results.json) retain the original
proposal source, seed and expected and actual numbers for every miss.

## What changed

[The optional drafting path](../../../../packages/engine/ontaix_engine/analytics/rate_draft.py)
accepts a request for exact whole rates over an authorized release.
It reuses the existing integer prompt and one-call limit. It does not
change ordinary Ask. The same deterministic compiler processed all
three sources of historical proposals. No provider ran during this
development study.

* [Weighted rates](../../../../packages/engine/ontaix_engine/analytics/weighted_rates.py)
  require a supported final rounding or floor expression over proven
  integer weights. The code checks the physical column types and
  follows simple projected names. Paired conversions to DOUBLE can
  be removed only immediately before division of verified integer
  columns. The compiler subtracts the signed remainder before
  dividing and then adjusts for the requested rounding rule.
* [Differences](../../../../packages/engine/ontaix_engine/analytics/rate_difference.py)
  require two explicit zero-defaulted COUNT_IF rates and one final
  rounding. A single physical counting source can supply the counts
  directly or through a projection. The compiler subtracts the
  integer quotients and compares the residual with half of its
  denominator using cross products. It handles opposite signs and
  ties away from zero without doubling a product of two BIGINTs.

[Trino decimal operators](https://trino.io/docs/current/functions/decimal.html)
have bounded precision and scale. The compiler uses DECIMAL(38,0)
for integral products and divides only exact multiples. It cannot
rescue overflow in an upstream sum. The two guards check both the
proposal and the replacement. Binding, source authorization, planning
and typed result checks remain required. Unrecognized queries keep
their existing path. A proposal that passes can still answer the
wrong business question.

## Evidence

The [data](../../../../packages/engine/trial/thresholds.py) include
excluded rows, excluded parents and orphans. We compared the original
Python and SQLite references on all 270 numerical answers from the
30 new populations. The live checks target only the four rate
questions. The same checks on all six original inputs per domain
gave 72/72 after compilation. The difference expression also matched
exact rational references on 40,328 small cases in a separate SQLite
test using the translated arithmetic expression.

| Local Trino 484 pass | Correct reads | Audit events | Read median / p95 ms |
| --- | ---: | ---: | ---: |
| [Original, seeds 0 to 5](baseline.jsonl) | 72/72 | 505 | 148 / 271 |
| [Original, seeds 6 to 9](stress.jsonl) | 31/48 | 336 | 76 / 166 |
| [Weighted, new and original inputs](weighted.jsonl) | 144/144 | 1,080 | 70 / 160 |
| [Signed, new and original inputs](difference.jsonl) | 48/48 | 432 | 75 / 137 |

Of the 192 post-change reads, 176 used newly compiled SQL and 16
reused the unchanged native signed formula as a control. Every
statement passed validation and distributed planning before execution.
The 312 reads and 2,353 distinct events include no failed reads,
missing audit events or additional model costs. The coordinator ran
without external networking and was stopped. Timings exclude setup
and planning. Trial order, cache effects and query mix prevent a
latency improvement claim.

An offline test reapplied the compiler to every accepted numerical
proposal from the blind study. All 84 passed the scoped checks and
compiling twice had no further effect. Eleven first attempts and three
repeats changed. Replaying all 28 accepted native proposals through
draft_rate_report preserved one model opportunity, one planning call
and no answer execution in the drafting path. This checks the integration
with the original replies. The Trino passes above scored first
proposals only.

Independent review reproduced the reference values, query hashes,
row counts, timing summaries and errors. The review also found
malformed function arguments, placeholder collisions, cast modifiers
and sampled inputs that should not be rewritten. Regression tests
now cover these cases. No verified audit record changed.

From packages/engine, use the local trial environment to replay
the archive and compare the results with the stored summary.

```powershell
.venv/Scripts/python -B -m trial.threshold_replay
.venv/Scripts/python -B -m pytest -q tests/test_rate_report.py tests/test_rate_difference.py tests/test_weighted_rates.py
```
