# Parents with optional details

21 December 2026 · T-001 · US-141 · Local Wave 0 development study after 76a867d

A parent with multiple details has one amount of its own. Summing that
amount over joined detail rows repeats it. Deduplicating equal amounts can
also lose money when two parents have the same amount. The new
[compiler](../../../../packages/engine/ontaix_engine/analytics/related.py)
keeps the unit of calculation explicit.

**All 70 authored control reads matched their independent Python values.**
These were ten known plans on seven synthetic populations. No model or
competitor was called. The last [matched planner result](../guided-events/README.md)
remains 52/60. The new [proposal path](../../../../packages/engine/ontaix_engine/analytics/related_planner.py)
is opt-in. The application and default engine are unchanged.

## Semantics

- A parent calculation with no detail summary reads only parents.
  Otherwise it computes one summary per parent ID on the detail side
  before a left join. A filter before summarizing changes which details
  qualify. A filter after the join decides which parents remain.
- Parents without a qualifying detail receive zero counts and sums.
  Missing extrema remain null. A real detail with a missing note may
  count toward a missing-note measure. There is no extra detail row to
  count for a parent without details.
- A detail calculation uses an inner join. It can inspect the parent
  opening day and region. The parent's own amount is unavailable to
  prevent repetition. The caller must enforce unique, non-null keys and
  provide scoped views in which every visible detail has a visible parent.
  Releasing parents alone does not grant access to details.
- The release specifies both tables, role columns, types, keys, relationship
  and independent location filters. The compiler checks the catalog and
  the resulting SQL. Values are bound parameters. Changing either scope
  changes the prepared fingerprint. A question supplies no relation names,
  joins or permissions. Approval, scope verification and planning still
  precede a read.

The [Kimball Group](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multipass-sql/)
describes the risk of combining measures at different levels. Here we use
one approved relationship and preaggregate only the detail side. Trino's
[SELECT](https://trino.io/docs/current/sql/select.html) and
[aggregate functions](https://trino.io/docs/current/functions/aggregate.html)
describe the join and empty-value behavior. Sources checked 21 December 2026.

## Measured controls

The [fixtures](../../../../packages/engine/trial/related_fixture.py)
reuse nursery event rows from seven development populations, adding parent
records including childless lots and equal and signed amounts. Each
population also includes a hidden parent and four unavailable details.
One detail belongs to a hidden parent, one has an excluded location, one
has a null foreign key and one references a nonexistent parent. In the
empty sample no records are visible. The runner compared both views and
their column types with the approved snapshots before reading any answer.

Across the populations there were 218 visible parent and 1,156 visible
detail rows. The [controls](../../../../packages/engine/trial/related_controls.py)
cover parent counts and totals, childless totals, comparison of parent and
detail amounts, calendar comparisons, parent-region filters, latest
details, missing dispatches, missing notes and per-region ranking with
ties. The childless amount was 1,600 cents on every nonempty population.
The [local tests](../../../../packages/engine/tests/test_related_calculations.py)
also use unequal amounts and check duplicates, cancellation, negative
extrema, scope changes and omitted relationship metadata. This study
does not establish arithmetic behavior beyond the supported integer range.

The 70 answer SELECTs had a median duration of 161.72 ms and p95 of
429.48 ms. These times exclude validation, plans, model and application
latency. Trino 484 ran in an isolated container without external networking,
host mounts or published ports. The container was stopped. The
[observations](observations.jsonl) cover 379 distinct events, including
the schema creation, 168 setup and view verification events and three
events per answer. The audit binds the SQL, catalog, identity and status.
It cannot independently prove the container settings or production access
controls. An unavailable or invalid view must stop evaluation.

Review found two issues before any model use. Location metadata could
have carried unapproved values, and the correction classifier accepted
malformed summaries and excess steps. We now reject unexpected state
metadata, render by declared role order and share envelope and partition
checks between compilation and retry. The corrections are covered by
regressions. Replaying after these changes confirmed every recorded
query hash.

Run `python -B -m trial.related_replay` from `packages/engine` with its
environment active. The [replay](../../../../packages/engine/trial/related_replay.py)
regenerates the scoped sources, SQL and reference values locally without
reissuing archived statements or contacting a provider.
