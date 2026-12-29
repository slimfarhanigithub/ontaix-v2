# Event programs on known questions

On 21 December 2026 the optional compiler could express all 28 numerical
misses from the [two-schema trial](../dual-shape/README.md). A developer
supplied the replacement plans after seeing the questions and results.
**The blind score remains 36/64 with five wrong figures.** There were no
new model calls or estimates of model accuracy in this exercise.

## What ran

Two isolated local Trino 484 runs used synthetic inputs, released columns
and authorized scopes. Both coordinators stopped. Times cover individual
reads, excluding provisioning, planning by a model and user-facing work.

| Check | Reads | Result | Median ms | p95 ms |
| --- | ---: | --- | ---: | ---: |
| Pair counts and limits | 30 | 27 exact and three expected refusals | 207 | 368 |
| Plans across two domains | 416 | 308 authored and 108 carried answers exact | 102 | 279 |

The [pair log](pairs.jsonl) covers 18 snapshots. Cases include duplicated
activity, several locations on a day, ties, different locations on later
days, excluded rows and extreme signed IDs. On the four original repair
snapshots the number of distinct pairs sharing a location on at least two
dates was 0, 5, 34 and 80. The three overflow cases returned SQL null.
At the respective limits the results were 19,900 pairs, 50,000 pairs and
one pair. Empty input legitimately returned zero.

The [plan log](programs.jsonl) covers 22 snapshots. The 28 replacements
ran on four original populations, four earlier controls and three new
populations per domain. The 36 previously correct drafts ran unchanged
on the three new populations each. Seeds 18181, 19219 and 20323 include
23, 199 and 779 archive events and 10/15, 48/164 and 106/650 repair
parents/details after scoping. The cases include hidden records, events
before opening and parents with no work. The replay verifies the Python
and SQLite references on scoped input. The [new plans](controls.json)
extend the [earlier controls](../coverage-controls/README.md).
The trial harness reads the old labels to select controls. Keep it
out of every inference path and future blind test.

## Optional compiler

Use `program_planner.propose` with an explicit release and a metered
callback. It makes at most two proposals. An eligible structural or coverage
failure can trigger one retry with fixed guidance. Keep policy, authorization, read and result
validation separate. The default engine has not changed.

* Conditional first and last values retain the rest of the partition.
  A conditional sort key orders matching rows by day and unique ID. See
  [Trino aggregates](https://trino.io/docs/current/functions/aggregate.html)
  and [conditional expressions](https://trino.io/docs/current/functions/conditional.html).
* Lag and lead on daily groups require unique order within the partition.
  They navigate observed days. Calendar comparisons still need an interval.
  Rankings can use available location or region keys to resolve ties.
  See [Trino window functions](https://trino.io/docs/current/functions/window.html).
* Optional parent ranking considers authorized parents, including those
  with no activity, before joining to details. Opening day and parent ID
  specify the order. The existing relationship and scopes remain mandatory.
* `shared_days` counts unordered entity pairs. Deduplicate IDs within a
  day and location, canonicalize each pair, deduplicate it per date across
  locations and count qualifying pairs. The
  [array functions](https://trino.io/docs/current/functions/array.html)
  specify limits on combinations and leave ordering unspecified.

The pair operator checks 10,000 eligible rows, 200 distinct entities per
location and day, and 50,000 candidate pairs across groups before daily
deduplication. Use `event_program.pair_value` on the single read result.
Reject null, malformed or out-of-range values. Never convert an overflow
to a count of zero. These limits bound pair expansion in the tested SQL.
They do not bound source scan cost or prove safety at production scale.

## Reproduce

From `packages/engine` run `python -B -m trial.program_replay` in the
engine environment. Compare the parsed output to [results.json](results.json).
This offline check reconstructs the scoped statements, pins the logs and
inputs, checks 2,204 distinct audit events and recomputes figures and
timings. It sends no requests. New drafting, performance on unfamiliar
questions and independent confirmation remain open.
