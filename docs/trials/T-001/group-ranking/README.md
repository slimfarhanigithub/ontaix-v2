# Ranking across groups

21 December 2026 in Paris. This development trial tests two operations
that could express the two native abstentions in the
[blind comparison](../integer-holdout/README.md). The optional compiler
returned **330 correct figures in 330 reads** from authored plans. This
measures execution given the right plan. There was no new inference.
The blind score remains 25/27 for each of the three paths.

## Operations

[The compiler](../../../../packages/engine/ontaix_engine/analytics/group_ranking.py)
builds one statement from the authorized release and a closed set of
choices. The caller supplies scoped views with checked metadata, unique
keys, allowed rows and a verified boolean. For a related release, every
visible detail must belong to a visible parent. Eligibility and status
codes cannot name arbitrary tables, columns or SQL. The ordinary Ask
path remains unchanged.

* **Parent winners.** Group eligible details by area and parent, then
  [rank](https://trino.io/docs/current/functions/window.html) the totals
  within each area. Keep every tie for first. Count or sum a parent's
  signed amount once across all winning areas, even when two different
  parents have the same amount. A parent without a qualifying detail
  cannot tie with an eligible zero. This covers 39-03.
* **Area rates.** Rank ratios of totals across at most 100 visible areas.
  A scoring filter applies to both totals, with an optional further
  restriction on the numerator. A row with zero units can still contribute
  cents. Exclude groups with a nonpositive denominator. Select one group
  with the stated alphabetical tie rule, then return a separately
  filtered total from that group. This covers 40-03 and the distinct
  share calculation in 38-03. Both operations give zero for an empty
  result.

The area operation uses a bounded [array comparator](https://trino.io/docs/current/functions/array.html).
It compares two cross products without subtracting them. Each operand
must fit a [signed BIGINT](https://trino.io/docs/current/language/types.html)
after aggregation. Two such operands multiply within DECIMAL(38,0).
An operand outside that bound must fail the cast. This design does not
cover unlimited groups, language-specific collation or arbitrary numeric
expressions. Unknown plans and conflicting response fields fail before
planning. A valid plan can still represent the wrong interpretation.

## Evidence

Five [controls](../../../../packages/engine/trial/rank_controls.py) on
each of three releases covered both rank directions, the first and last
label on a tie, scoring and reporting filters, verified flags, negative
amounts, and tied winners counted once. Each ran on all 22 corresponding
populations. All 15 plans were authored directly. Each population is
one release's visible data for a particular seed. There were 60
distinct combinations of a release and its visible rows. Each set
includes the empty case for all three releases. We kept those
repetitions in the counts.

| Source | Populations | Correct / required |
| --- | ---: | ---: |
| [New ranking inputs](../../../../packages/engine/trial/rank_inputs.py) | 18 | 90/90 |
| [Original blind inputs](../integer-holdout/README.md) | 18 | 90/90 |
| [Arithmetic boundary inputs](../weighted-rates/README.md) | 30 | 150/150 |

Every read matched both a [Python rational reference](../../../../packages/engine/trial/rank_reference.py)
and a separate [SQLite reference](../../../../packages/engine/trial/rank_sql_reference.py).
The latter uses exact Python integer multiplication in a comparison
function. An additional 2,640 deterministic combinations of filters,
metrics and tie rules agreed between the two references without Trino
execution.

### Two discrepancies in earlier reference SQL

The old SQLite expressions and the original Python computations agreed
on 160 of the 162 answers for the 18 new ranking inputs. In seed 5,
two cross products differ by exactly one but exceed the signed 64-bit
range. [SQLite can promote overflowing arithmetic to floating point](https://sqlite.org/lang_expr.html).
That comparison produces a false tie. The new references, original
Python calculation and Trino agreed on the exact winner in both cases.

| New seed 5 | Original SQLite | Exact references and Trino |
| --- | ---: | ---: |
| 38-03, signed amount at the best kiln | 646 | −848 |
| 40-03, relocated balance at the best station | −71 | 353 |

The [results](results.json) preserve both discrepancies and every
control outcome. Neither occurred on the original blind inputs.
We ran Trino 484 with external networking disabled. Startup checked
its version and container isolation separately. The [event archive](controls.jsonl)
verifies 2,047 distinct events, including validation and distributed
planning before all 330 reads. There were no planner or read failures and no wrong,
null or invalid cells. Median read time was 82 ms and p95 was 264 ms,
excluding planning, setup and model time. The coordinator was stopped.

## Comparison limits and replay

The optional draft_rank_report path supports the earlier SQL, refusal,
rate and rolling-window cases alongside the ranking operations. We
regenerated all 102 request templates on the previous question bank
using the installed native, LangChain and LlamaIndex interfaces. The
largest body was 8,157 bytes. The offline check gave each interface the
same authored ranking proposal and five invalid variants for each
of 38-03, 39-03 and 40-03. All 54 format checks matched their expected
outcome. Nine valid examples passed and 45 invalid examples failed.
For peers the check parses the original output and calls the new compiler
directly. The native check also exercises the drafting adapter with a
local plan recorder. The original comparison harness remains frozen
and rejects these new plan types. A new comparison needs a shared
adapter with the same checks for all three paths. This is a transport
check, with no paid requests or model accuracy estimate. We have no evidence yet that the model will select
these plans, or that extra guidance improves latency or cost.

Run from packages/engine. The last command requires the installed
comparison libraries. No command sends a provider request or executes
a source query.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_group_ranking.py tests/test_rank_replay.py
.venv/Scripts/python -B -m trial.rank_replay
.venv/Scripts/python -B -m trial.rank_preflight
```
