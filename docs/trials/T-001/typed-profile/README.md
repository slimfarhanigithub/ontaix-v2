# Profiling speed depends on what the source can aggregate

20 December 2026, Paris. T-001 criterion 4, US-141. This is the
undelayed follow-up to the [two-slot experiment](../postgres-load/README.md).

**Keep the current reader as the default.** Grouping sets reduced the
number of tagged source statements from 408 to 120 across 120 readings
per arm. The candidate was faster in 64 pairs. It also increased Trino's
processed input from 50,715,608 to 128,980,312 bytes. The [protocol](protocol.md)
ruled out a broad change on latency and memory alone. In five cases both
of those checks passed. All five failed the processed-byte check. We used
processed bytes as a proxy because physical byte counters were zero. No
case passed all checks with that substitution.

Consider the largest two-key example. Trino received 12 rows
from each database per current query because the database grouped the keys.
The candidate fetched 120,000. Both returned the same 12 frequencies to
the client. Median client read time on the PostgreSQL path went from
89.304 to 137.857 ms and on the MySQL path from 158.786 to 178.005 ms. At the same
size on all eight fields, the candidate cut MySQL's median from 677.358
to 494.077 ms while tripling processed bytes. A reduction in statements
alone is insufficient to choose a query form.

## Measurements

The first timing covers submission through the last page of each
frequency read. The second sums the client times of validation, distributed
planning and reading for the same query. It excludes the separate inventory
counts, setup, event delivery waits and offline checks. The values in
parentheses are the largest observed times. Each row represents 120 queries
with four repeats per connector, size and projection.

| Query | Read median (max) ms | Including both checks ms | Physical input rows | Tagged source SELECTs | With source grouping |
|---|---:|---:|---:|---:|---:|
| Current UNION ALL | 140.438 (937.803) | 269.092 (1175.479) | 5,292,272 | 408 | 288 |
| GROUPING SETS | 114.509 (505.521) | 216.173 (636.571) | 5,290,280 | 120 | 0 |

Across all shapes the PostgreSQL read medians were 108.030 and 109.184 ms
respectively. MySQL medians were 162.128 and 118.781 ms. The candidate
improved 14 of the 30 read medians and 20 of the 30 medians when the two
checks were included. It won 77 of 120 pairs on that second measure.
A pooled median weights the tested mix. These four observations per cell
cannot establish a stable production latency distribution.

The candidate used a higher maximum reported peak user memory in 23 of
30 cells. It processed more bytes in 24, with ties for the six text cells.
It reduced source statement counts in every multi-field projection.
The largest single memory observations across all timed reads were
4,566,408 bytes for current and 1,779,848 for grouped. Comparing only the
two global maxima would hide most of the per-cell increases. Neither
arm reported spills.

## Complete comparison

Each pair of numbers lists current first, then grouped. Time is the
median of four reads in milliseconds. Wins count faster grouped reads
paired by pass. Memory is the largest Trino peak user memory in bytes.
Input is the sum of Trino processed bytes across those four reads.
Every physical input byte counter was zero, including for nonempty
results. We used processed input as a separate indicator for the byte
check. We could not measure database disk reads or network traffic.
These memory counters do not measure total process or database memory.

| Source | Rows | Fields | Median ms | Wins /4 | Memory bytes | Processed input bytes |
|---|---:|---|---:|---:|---:|---:|
| PostgreSQL | 257 | one | 67.880 / 70.698 | 1 | 1141664 / 1483440 | 280 / 5140 |
| MySQL | 257 | one | 58.005 / 66.019 | 1 | 1141664 / 1375448 | 280 / 5140 |
| PostgreSQL | 257 | numeric | 82.105 / 74.317 | 1 | 1142016 / 1591376 | 784 / 14392 |
| MySQL | 257 | numeric | 81.413 / 77.149 | 3 | 1141800 / 1591376 | 784 / 14392 |
| PostgreSQL | 257 | text | 77.076 / 95.373 | 2 | 1142184 / 1472800 | 19652 / 19652 |
| MySQL | 257 | text | 121.113 / 109.156 | 3 | 960 / 1472800 | 19652 / 19652 |
| PostgreSQL | 257 | mixed | 150.981 / 79.885 | 4 | 4566408 / 1659160 | 11400 / 26440 |
| MySQL | 257 | mixed | 174.389 / 80.506 | 4 | 1049736 / 1659160 | 11400 / 26440 |
| PostgreSQL | 257 | all | 286.970 / 112.778 | 4 | 2100176 / 1779848 | 22420 / 59744 |
| MySQL | 257 | all | 362.927 / 102.021 | 4 | 2248 / 1054744 | 22420 / 59744 |
| PostgreSQL | 12000 | one | 52.187 / 68.796 | 0 | 1141664 / 2912 | 280 / 240000 |
| MySQL | 12000 | one | 65.015 / 74.675 | 0 | 360 / 2912 | 280 / 240000 |
| PostgreSQL | 12000 | numeric | 77.732 / 84.298 | 1 | 1142040 / 3328 | 784 / 672000 |
| MySQL | 12000 | numeric | 94.423 / 101.525 | 3 | 696 / 3328 | 784 / 672000 |
| PostgreSQL | 12000 | text | 107.885 / 77.019 | 4 | 960 / 3456 | 916484 / 916484 |
| MySQL | 12000 | text | 97.784 / 102.917 | 2 | 960 / 3456 | 916484 / 916484 |
| PostgreSQL | 12000 | mixed | 143.735 / 84.338 | 4 | 1142280 / 4072 | 467724 / 1234316 |
| MySQL | 12000 | mixed | 233.647 / 105.232 | 4 | 864 / 4072 | 467724 / 1234316 |
| PostgreSQL | 12000 | all | 296.197 / 117.222 | 4 | 4198096 / 4992 | 919252 / 2788484 |
| MySQL | 12000 | all | 488.843 / 131.703 | 4 | 1142296 / 4992 | 919252 / 2788484 |
| PostgreSQL | 120000 | one | 69.352 / 102.204 | 0 | 360 / 2912 | 280 / 2400000 |
| MySQL | 120000 | one | 116.753 / 134.919 | 0 | 360 / 2912 | 280 / 2400000 |
| PostgreSQL | 120000 | numeric | 89.304 / 137.857 | 0 | 1056 / 3328 | 784 / 6720000 |
| MySQL | 120000 | numeric | 158.786 / 178.005 | 1 | 696 / 3328 | 784 / 6720000 |
| PostgreSQL | 120000 | text | 163.991 / 148.445 | 2 | 984 / 3456 | 9165044 / 9165044 |
| MySQL | 120000 | text | 205.594 / 210.306 | 2 | 984 / 3456 | 9165044 / 9165044 |
| PostgreSQL | 120000 | mixed | 182.021 / 235.536 | 0 | 872 / 4072 | 4664824 / 12343416 |
| MySQL | 120000 | mixed | 257.370 / 271.752 | 1 | 1528 / 4072 | 4664824 / 12343416 |
| PostgreSQL | 120000 | all | 417.231 / 420.760 | 1 | 1864 / 4992 | 9167812 / 27885044 |
| MySQL | 120000 | all | 677.358 / 494.077 | 4 | 1352 / 4992 | 9167812 / 27885044 |

## Equal inputs and checks

We generated 132,257 inspections per connector over three table sizes.
A separate author supplied the [PostgreSQL fixture](postgres.sql) and
[Python reference](../../../../packages/engine/trial/inspection_reference.py).
The [MySQL fixture](mysql.sql) independently populates the same fields.
The Python calculation reproduced the aggregate results, with no row
exports. All ten filled and distinct counts per table and the date and
timestamp maxima matched in six initial inventory reads. Those six reads
preceded the addition of the processed byte counters.

| Fields | Eligible columns | Expected frequency rows |
|---|---|---:|
| one | Integer bay | 5 |
| numeric | Bay and 64-bit asset ID | 12 |
| text | Group and inspection note | 10 |
| mixed | Pass flag, inspection date, exact decimal fee and note | 29 |
| all | All the above and a millisecond timestamp | 53 |

Every eligible field contained nulls. The text cases distinguished an
empty string, leading and trailing spaces and an embedded quote. A field
containing only nulls and one with 13 distinct codes remained excluded.
The same native reader produced the control SQL and interpreted the
reference results. The alternative used the existing trial implementation.
Each condition started twice per cell. Cell order reversed on passes two
and four. Four warmup reads used the smallest full projection and were
excluded from timing.

**No measured query failed.** All 240 ordinary reads matched the complete
expected sets of values and counts. All 12 stale-count controls withheld
the two affected fields and returned the remaining 44 groups. In the four
[replacement controls](replaced.sql), both queries accepted the new word
`resample` for all 1,951 affected notes. Neither detected that the old
category had disappeared. The filled and distinct counts were unchanged.
This is a demonstrated limitation, even when the new frequencies are
correct. Same-count changes need independent snapshot evidence.

## Source observations and limits

- All 798 Trino 484 events were present. There were 266 validations,
  266 distributed plans and 266 reads. Each plan ran before its read.
  Our single client used the native identity in the two-slot group.
  The generated databases ran on PostgreSQL 16.10 and MySQL 8.4.6 in
  an isolated network namespace with no external interface or published
  port. Only the generated tables and replacement view were granted to
  the two read-only accounts. Each source and Trino had a 20-second
  statement execution limit. Temporary services were removed.
- The [Trino PostgreSQL](https://trino.io/docs/current/connector/postgresql.html)
  and [MySQL](https://trino.io/docs/current/connector/mysql.html)
  connectors support query comments. The [field log](fields.json)
  links each source observation to a hashed query ID. PostgreSQL used
  [duration logging](https://www.postgresql.org/docs/16/runtime-config-logging.html).
  An initial tally counted continued fetches as new executions. Rechecking
  the original messages separated 20 such fetches for the current timed
  queries and 72 for grouped. The [PostgreSQL protocol](https://www.postgresql.org/docs/16/protocol-flow.html)
  permits a portal to resume repeatedly. MySQL used the
  [general log table](https://dev.mysql.com/doc/refman/8.4/en/log-destinations.html)
  and counted Query and Execute requests. These are tagged SELECTs for
  the fixture tables, excluding preparation, metadata and connection
  setup. MySQL's log records issued work. It does not prove individual
  remote completion.
- The [grouping syntax](https://trino.io/docs/current/sql/select.html)
  explains the single scan. Trino documents
  [limits on aggregate pushdown](https://trino.io/docs/current/optimizer/pushdown.html).
  The source logs showed grouping for all six nontext fields in the
  current full query, and neither text field. The grouped alternative
  fetched the columns together and delegated no grouping. This observation
  concerns these versions, sources and query shapes. Documentation was
  checked on 20 December 2026.

## Verify offline

From `packages/engine` run `python -m trial.typed_profile` and
`python -m pytest -q tests/test_typed_profile.py tests/test_postgres_load.py`.
The [replay](../../../../packages/engine/trial/typed_profile.py)
checks the protocols, regenerates every statement and reference, and
validates the [archived measurements](measurements.json) and field
attribution. The [isolated reader](../../../../packages/engine/trial/profile_reader.py)
records one event per phase. Replay needs no database or language model.
The original delayed-run evidence remains separate.

Next, test whether the actual distributed plan can identify when to
preserve source aggregation. Measure fresh, wider text-heavy cases
before applying any routing rule. A per-source concurrency limit remains
an independent requirement.
