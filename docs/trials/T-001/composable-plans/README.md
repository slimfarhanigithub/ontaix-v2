# Combining operations for previously unanswerable calculations

20 December 2026 · T-001 · US-141 · Local Wave 0 development diagnostic

**The new planner returned 30 exact figures out of 40 (75%).** The guided
planner had returned seven. There were 24 gains and one loss. The new
compiler could express all 40 calculations when supplied with independently
authored plans. Recognizing the requested calculation remains the main
limitation. The 90% target remains open.

The [previously blind questions](../blind-releases/README.md) were known
when designing this language and its prompt. The earlier library runs
scored 28/40 each. No library was rerun here. Do not rank the products on
this diagnostic. The new planner remains opt-in.

## What changed

Previously a calculation could select one status or one verified condition.
It could not require both. The new [compiler](../../../../packages/engine/ontaix_engine/analytics/calculation.py)
accepts up to six steps, including filters, computed fields, grouping
and windows. Groups can qualify one unit, such as a studio on a date,
then count a different unit, such as a distinct manuscript and date.
An explicit row order handles ties. Calendar offsets operate on whole
days. The [expression rules](../../../../packages/engine/ontaix_engine/analytics/expressions.py)
limit fields and operations, check types and bind comparison values.
Trino documents the difference between [ordered row functions](https://trino.io/docs/current/functions/window.html)
and [value ranges](https://trino.io/blog/2021/03/10/introducing-new-window-features.html).
The compiler also handles [empty sums](https://trino.io/docs/current/functions/aggregate.html)
at each step according to the release's zero convention.

The [proposal entry point](../../../../packages/engine/ontaix_engine/analytics/calculation_planner.py)
distinguishes an absent fact, an unsupported operation, an invalid reply
and an unavailable model. A compiled query is still a proposal. Release
authorization, SQL validation, planning and execution remain the caller's
responsibility. No autonomous fallback, new data access or app default.

## Development results

The [protocol](protocol.md) froze 52 requests after design. The same
approved EU deployment, original question order for guided and released
fields were used. The instructions are longer. They include operator
syntax, advice about group averages and maxima, and guidance for temporal
direction. No worked answers, sample rows or labels entered the requests.
Each request received a single response without retries. The two joined
views and three original populations per view were verified row for row
before scoring. A supported question needs the exact integer on all
three populations. No misses were excluded.

| Path | Exact /40 | Collections /20 | Imaging /20 | Wrong figure | False refusals | Invalid |
|---|---:|---:|---:|---:|---:|---:|
| Previous guided | 7 | 5 | 2 | 1 | 30 | 2 |
| New planner | 30 | 17 | 13 | 3 | 1 | 6 |

The planner returned numbers on 33 questions. Seven earlier answers were
also attempted by the new planner on the same questions. The new plans
got all seven right, the earlier plans got six. The lost answer, 25-17,
became unusable. There were no policy rejections or planning failures
on the admitted calculations. Four previously unsolved questions now
have a correct answer, 24-18, 24-24, 25-08 and 25-16. Five of the nine
previously unsolved questions remain incorrect.

All 12 absent facts were declined and the prescribed nouns were present.
The noun test is limited. For 24-03 the reply suggested a conversion from
kilograms to bin capacity. The actual missing fact is the capacity of each
bin. A noun match does not establish a correct explanation. None of the
12 triggered a plan or read. The trial also blocked missing-fact proposals
using the labels as a precaution. No false acceptance was observed.

### Failures

| Question | Observed behavior |
|---|---|
| 24-06 | Counted district and date combinations. The request required dates when all three districts recorded an emptying. Returned 77, 113 and 183. All reference values were zero. |
| 24-17 | Reversed which stop came first. Returned 20, 40 and 63 instead of 22, 42 and 82. |
| 24-25 | Excluded earlier stops on the first emptying day. Returned 95,709, 70,780 and 207,137 cents instead of 136,575, 192,688 and 436,882. |
| 25-20 | The model called the comparison of studios on consecutive days missing. The hand-authored plan proves it can be calculated. |
| 25-13, 25-15, 25-17, 25-19, 25-24, 25-25 | Six unusable replies. The archive retains a failure marker. The exact rejection reasons cannot be reconstructed. |

### Compiler and transfer checks

The [authored controls](author.json) are separate from the model scores.
They use one district per registered bin for 24-18. All 120 original
figures matched both Python and SQLite references on Trino 484. Hand
plans also passed all 120 original and 340 additional SQLite checks.
The [17 additional populations](../../../../packages/engine/trial/pressure_samples.py)
contain 128 synthetic events, including empty inputs, signed values,
integer totals above 2^53, duplicate groups, seven-day intervals and date
ties. They include positive witnesses for the earlier constant-zero cases.

A [separate check](pressure-protocol.md) recompiled all 33 admitted model
plans and used new Trino tables behind the same view names. These tables
held the projected records directly. It tested transfer across records,
without new model requests or new business questions. All 30 earlier
correct plans stayed correct in 257 checks. The three wrong plans also
agreed by accident on 19 of 27 checks. The combined 276/284 is a count
of repeated calculations on admitted proposals. It cannot replace the
30/40 question score. The seven questions without admitted plans remain
misses. See the [transfer results](transfer.json) for the eight mismatches.

### Cost and time

Times in milliseconds show median / p95. HTTP time excludes compilation,
planning and execution. SELECT time covers only admitted reads. The
query mix differs. Cost is estimated for all 52 calls at the prior trial
rates, excluding infrastructure. No cached input tokens were reported.

| Path | HTTP ms | Reads | SELECT ms | Tokens in / out | EUR |
|---|---:|---:|---:|---:|---:|
| Previous guided | 794 / 977 | 24 | 92 / 164 | 36,124 / 972 | 0.0897 |
| New planner | 993 / 1,397 | 99 | 71 / 120 | 47,044 / 2,765 | 0.1332 |

The isolated coordinator was removed. The two runs contain 1,921 unique
audited events, including 503 answer reads. The cumulative estimated model
cost across the event, blind and composition studies was EUR 5.3081.

## Reproduce

From `packages/engine` run `.venv/Scripts/python.exe -B -m trial.composed_score`
for the [question results](results.json) and
`.venv/Scripts/python.exe -B -m trial.composed_transfer` for the extra
records. The offline checks regenerate prompts, recompute references,
validate the compiled statements and verify paired audit IDs, source hashes,
plan hashes and read hashes. They do not execute saved model proposals.
Run `.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q tests/test_calculations.py`
for the compiler, proposal and archive checks.

Before making an accuracy claim, freeze any revisions, collect questions
from writers who have never seen the grammar and compare all paths again
at equal budgets. Preserve failures and record bounded diagnostic categories
for invalid replies without retaining raw model content.
