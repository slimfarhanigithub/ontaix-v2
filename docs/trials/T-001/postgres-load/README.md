# Two Trino slots can still mean eight active PostgreSQL statements

20 December 2026, Paris. T-001 criterion 4, US-141. Internal synthetic
trial on PostgreSQL 16.10 and Trino 484. No client data or model calls.

**The coordinator held its two-query limit. The database still ran
eight view queries at once.** The native discovery reader combined
four frequency checks using `UNION ALL`. Each branch could open a
separate remote query. A trial alternative using `GROUPING SETS`
returned the same 21 values and counts from one remote view execution
per read. The highest sampled activity fell from eight to two in the
repeat. These are observed peaks. The experiment establishes no general
two-statement limit on a source.

## A direct comparison with known totals

We generated 12,000 entries. Entry number i, starting at one, belongs to
band `i % 4` and has `(17 * i + 3) % 97` cents. The four expected sums
in cents are 143,997, 144,063, 143,944 and 144,019. A direct sum over the
base table and an independent Python calculation agreed. Every one of
the 16 timed reads returned all four sums exactly.

The [amount protocol](protocol.txt) compares a single grouped statement
with four filtered totals combined into one statement. Each form ran
once alone and then with three concurrent submissions, followed by a
second pass reversing batch and reader order. All plans completed before
the corresponding reads. The three identities were native, the dedicated
ERP reader and the trial checker. They used the same PostgreSQL role.

| Shape | Reads | Completed view executions | Trino peak | PostgreSQL peak alone / mixed | Client median / max ms |
|---|---:|---:|---:|---:|---:|
| Four filtered totals | 8 | 32 | 2 | 4 / 8 | 815.67 / 1,679.25 |
| Group by band | 8 | 8 | 2 | 1 / 2 | 454.82 / 846.21 |

Each delayed view evaluation includes one 350 ms pause to make overlap
visible. These times measure a controlled workload on one machine.
The experiment does not estimate normal connector performance.

## Native frequency profiling

The [follow-up protocol](frequency-protocol.txt) was locked after the
amount comparison and before profiling. We measured the actual
[discovery reader](../../../../packages/engine/trial/trino_source.py)
count query once. PostgreSQL logged one view execution lasting 357.34 ms.
The client measured 1,233.70 ms from submission through the final result.
We supplied the same measured counts to both frequency queries. The table included a four-value integer band, a nullable text
tier including an empty string, a nullable Boolean named `group` and a
date with exactly twelve values. An all-null field, an identifier and a
field with thirteen values were excluded. The client received only
synthetic aggregate values and counts. PostgreSQL still supplied data
to Trino, which reported 12,000 or 12,018 physical input rows per
frequency read.

The [alternative](../../../../packages/engine/trial/profile_groups.py)
groups each field in its native type, uses a grouping bit mask to identify
the field, removes nulls and only then checks the counts for each
field. It returns groups only when both the distinct and filled counts
agree with the original profile. It is confined to the experiment and
accepts one to eight fields. We measured four eligible fields. It is
not enabled for discovery or Ask.

| Pass | Frequency query | Reads | Completed view executions | Peak alone / mixed | Client median / max ms |
|---|---|---:|---:|---:|---:|
| First | Current | 8 | 32 | Unavailable | 926.84 / 1,565.87 |
| First | Grouping sets | 8 | 8 | Unavailable | 691.68 / 1,271.67 |
| Repeat | Current | 8 | 32 | 4 / 8 | 679.67 / 1,191.40 |
| Repeat | Grouping sets | 8 | 8 | 1 / 2 | 541.99 / 1,049.55 |

All 32 ordinary frequency reads matched the independently generated
21 rows exactly. Across the two passes, the median fell from 797.91 to
583.28 ms. The candidate was slower alone on the first pass, with
719.21 ms versus 589.67 ms across two reads apiece. On the repeat these
medians were 488.64 and 519.20 ms. Request order, compilation and caching
could affect the difference. Timings use a monotonic client clock from
submission to last response, excluding prior plan validation.

**Fewer executions did not mean proportionally fewer connector rows.**
Trino reported 12,018 physical input rows per current frequency query
and 12,000 per candidate. This counter measures connector input. It
does not measure PostgreSQL disk reads or all rows scanned inside a
remote plan. We observed 64 versus 16 completed view executions across
the 16 ordinary frequency reads per arm.

For the stale-count control we changed two expectations in the same
query. We raised the expected number of distinct bands by one and reduced
the expected number of filled tier values by one. Both queries withheld
exactly those two groups in both passes. Each returned 14 unaffected
rows. This tests changed counts. Replacements preserving the counts
can still escape detection.

## Timeout and recovery

For this test the read-only role and the JDBC connection used a 1,500 ms
statement timeout. A separate generated view deliberately waited three
seconds. PostgreSQL recorded a statement timeout 1,500 ms after binding.
Trino returned `JDBC_ERROR` in 1,560.96 ms with no rows. The next normal
read returned the four correct totals in 428.39 ms. This checks one
failure path. It does not certify the regular trial's 20-second setting,
all cancellation paths, a daily budget or a total row limit.

## Evidence and limits

- The PostgreSQL instance ran with external networking disabled. Trino
  and the measurement client shared only that isolated network namespace.
  No host port or outside source was available. The read-only account
  could select the generated views. We checked it could neither read
  the base table nor update the views. The coordinator used the existing
  file access policy, two-slot group and completion listener. Temporary
  services and their in-memory credentials were removed after the run.
- The [archive](measurements.json) contains 116 distinct coordinator
  event digests. All 58 `EXPLAIN (TYPE VALIDATE)` checks succeeded before
  reads. This is SQL validation only. It does not inspect a distributed
  execution plan. Of 58 reads, 57 succeeded and one hit the intended
  timeout. These totals include three successful warmup or instrumentation
  reads, one profile count read, recovery and four stale-count controls.
- A preliminary validation failed because `ROLLUP` was unquoted.
  The recorder also assumed a failed validation had a start time. No
  source read ran for that attempt. The failed preflight is outside the
  116 recorded events. We quoted the identifier and allowed a missing
  execution start on failed submissions before measuring.
- The PostgreSQL aggregate statistics did not record the observed JDBC
  view executions. We therefore used duration logging for the synthetic
  reader and matched the Trino query ID in SQL comments. The counts
  shown here are successful, tagged view executions. They exclude parse
  and bind steps, metadata, session setup and failed attempts. Broader
  log totals in the archive have different coverage. Only attributed
  events are retained for the first frequency pass and count query.
- The independent activity monitor collected 1,160 samples on each
  measured run with a usable trace, approximately 25 ms apart. Sampling
  can miss short overlaps. A parser error lost the samples for the first
  frequency pass. We recovered its completed view executions from the
  tagged logs and repeated the same comparison with the parser fixed.
  We did not backfill the first pass with repeat measurements.
- Trino documents [PostgreSQL query comments and pushdown](https://trino.io/docs/current/connector/postgresql.html)
  and [grouping sets](https://trino.io/docs/current/sql/select.html).
  PostgreSQL documents [per-statement timeouts](https://www.postgresql.org/docs/16/runtime-config-client.html)
  and [duration logging of separate protocol steps](https://www.postgresql.org/docs/16/runtime-config-logging.html).
  We consulted these on 20 December 2026.

## Verify the result

Run `python -m trial.postgres_load` and `python -m pytest tests/test_postgres_load.py`
from `packages/engine`. The [offline replay](../../../../packages/engine/trial/postgres_load.py)
pins the two protocols and measurements, rebuilds statement digests, verifies
plan order and checks the answers and timing evidence. It does not open a
database or execute saved SQL.

Within each run flatten batches in file order. A source branch entry gives
the zero-based event position, phase, completion time in epoch milliseconds
and duration in microseconds. The failed statement has no duration and
carries zero in that field. Samples give epoch milliseconds and the active
backend count for each position. The SQL can be regenerated with
`trial.postgres_load.templates()`. The generated view definitions are in
[the isolated fixture](fixture.sql).

Before changing the default, repeat on wider and mixed-type inventories,
several data sizes, more connectors and an undelayed source. Check memory,
bytes, timeouts and pushed-down aggregates. A source limit also needs
independent enforcement for other statements with multiple scans. Neither
the tested rewrite nor coordinator admission alone provides that guarantee.
