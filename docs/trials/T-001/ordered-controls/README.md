# Ordering and consecutive days

20 December 2026 · T-001 · US-141 · Local Wave 0 diagnostic after 5b0aa15

The compiler now supports ordering records by a numeric field, ranking
groups by a computed total and finding runs of consecutive dates.
We wrote calculations for the eight questions the guided planner missed
in [sample B](../guided-events/README.md). Trino returned the expected
integer for each calculation on all 12 populations of its domain.
This is a compiler check. We supplied the plans ourselves.

**The last measured planner score remains 52/60 (86.7%).** There were
no new model calls, blind questions or peer runs in this diagnostic.
The application and selected engine are unchanged.

## What changed

The [calculation compiler](../../../../packages/engine/ontaix_engine/analytics/calculation.py)
accepts two new window operations.

- `["row_by",["units","desc"],["id","asc"]]` assigns consecutive positions
  by quantity with smaller IDs first on ties. Nulls come last. Each
  position is deterministic if the release meets its unique event ID
  contract. With grouped results, the partition and sort fields together
  must cover every key of the most recent group. An incomplete tie
  order, repeated field, unknown name or invalid direction fails validation.
- `["day_run"]` assigns a local grouping key. Subtracting the dense rank
  of the day from its offset in days keeps the same difference through
  adjacent dates. A missing date changes it. Rows on one day share a
  rank. Count distinct days per group for the run length. A run key can
  appear only in key lists alongside its partition fields. Otherwise
  two independent timelines could be merged.

See Trino's [window functions](https://trino.io/docs/current/functions/window.html)
and [date differences](https://trino.io/docs/current/functions/datetime.html),
checked 20 December 2026. The new [drafting instructions](../../../../packages/engine/ontaix_engine/analytics/ordered_events.py)
are opt-in. The original guided instructions and prior observations
remain frozen. Rendering the new instructions on the 76 prior questions
offline checked 76 initial and 380 possible revision requests. The largest
was 5,607 bytes in compact JSON, within the prior 5,900-byte bound.
Added validation cannot prove the model picks the right measurement,
order, entity or time span.

## Authored control results

The first three answers refer to the original three populations in order.
Each row also passed on two previous stress populations and seven additional
populations. All eight questions are known regression cases.

| Question | B outcome | Control calculation | First three answers |
| --- | --- | --- | --- |
| 28-23 | Unsupported | Longest uninterrupted stretch of production at Ash | 2, 3, 3 |
| 28-34 | Unusable | Count inspections after an earlier production day at the same mill for the batch | 14, 19, 43 |
| 29-08 | Unsupported | Longest uninterrupted stretch of transplants at Rose | 2, 2, 3 |
| 29-11 | False refusal | Count verified blank notes after excluding null and empty text | 49, 83, 106 |
| 29-14 | Unusable | Count lots with at least seven days from first receipt to first dispatch | 3, 2, 2 |
| 29-19 | Unusable | Sum the last signed value per lot, using the higher ID on tied dates | 39,259, 129,089, 126,601 |
| 29-27 | Wrong figure | Sum the five largest dispatch quantities with the requested ID tie order | 768, 1,070, 1,368 |
| 29-35 | Wrong figure | Sum receipts on the earliest day tied for the most movements | 79, 24, 116 |

The two numeric ordering cases and the two consecutive-day cases use
the added operations. The other four use existing operations. An exact
control establishes that the compiler can express an answer. How often
the model will supply such a plan remains open.

## Evidence and bounds

The [controls and datasets](../../../../packages/engine/trial/order_controls.py)
use the two previously released event schemas. The additional populations
per domain are an empty view, a leap-day example with duplicates, and five
seeded samples spanning different calendar boundaries and signed amounts.
They add 1,218 of the 4,201 visible rows across the 24 populations. One
extra record per population was outside the allowed areas. The runner
compared all visible rows with the expected rows before answer reads.
The view and the compiled plan both filter by location. This check does
not isolate each layer or establish production authorization.

All 96 answer reads matched the [independent Python and SQLite references](../../../../packages/engine/trial/guided_truth.py).
The Trino 484 container ran without an external network, host mounts or
published ports and was stopped after the run. The [observations](observations.jsonl)
contain 505 distinct events. One schema creation, 24 sets of nine setup
and verification events, and 96 sets of validation, distributed planning
and reading account for all events. The answer SELECT median was 71.53 ms
and the 95th percentile was 140.89 ms. These timings exclude planning,
model and application time. Network isolation is a runner observation
and cannot be inferred solely from the query audit.

The run used the compiler before the additional check on partition
fields. Both streak controls cover a single partition. Replay after
hardening verifies that every generated statement still has the same
digest. [Tests](../../../../packages/engine/tests/test_ordered_calculations.py)
cover invalid partition reuse and composite keys separately. From
`packages/engine` with its environment active, run
`python -B -m trial.order_replay` for the
[offline check](../../../../packages/engine/trial/order_replay.py)
of the recorded observations, both references, event order and query
hashes. It executes no archived model SQL.

## Larger populations and partition checks

A separate [set of three calculations](../../../../packages/engine/trial/order_scale.py)
exercises partitioned windows after the validation change. For each lot
we select the three largest movements by quantity, lower ID first on ties,
then sum signed cents. For each lot and site we find the longest run of
consecutive dates, then sum those lengths. Finally we sum each lot's cents
on its own busiest date, choosing the earliest on ties.

| Generated rows | Visible | Top three, cents | Longest runs, days | Busiest dates, cents |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 858 | −149,101 | 106 | −335,263 |
| 10,000 | 8,572 | −14,605 | 212 | 19,627 |
| 100,000 | 85,715 | −14,605 | 31,058 | −324,498 |

All nine [scale reads](scale.jsonl) matched the separate Python calculations.
The inputs are nested. The same 159 IDs win in the two larger populations,
and all 106 lot and site combinations have equal longest runs within each
population. These regularities limit the evidence. We ran the same three
calculations on [seven less regular populations](irregular.jsonl), including
an empty case, from the earlier nursery controls. All 21 matched. These are
609 reused visible rows. Across 116 lot and site combinations the longest
runs range from one to five days. There are 88 repeated dates within
those combinations. Of 43 lots across these populations, 25 have ties
at the cutoff for the third position and 21 have ties for busiest day.
The three calculations have Python references only.

In these two additional network-isolated Trino runs we recorded 55 and
127 events. Median and p95 answer SELECT times were 388.88 and 684.07 ms
for the larger inputs and 184.34 and 340.28 ms for the other seven.
Each run used a fresh container. These small samples differ in warm-up
and input size. They do not measure production latency or connector load.
Both containers were stopped. The same replay command verifies all three
archives.

Before any new accuracy claim, freeze a harder independent comparison
with distinct logical schemas, matched opportunities and both peers.
Retain all failures and require another fresh confirmation before rollout.
