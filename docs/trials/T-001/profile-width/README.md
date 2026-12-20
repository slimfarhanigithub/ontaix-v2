# Which frequency query works for wide text?

**Keep the current reader.** Grouping all eligible fields won 141 of
144 timed pairs, yet increased database traffic in 16 of 24 conditions.
Grouping only text reduced traffic in every condition, but four
conditions got slower on median time and twelve had a higher read
memory peak. Neither approach met the [rule for a concurrent trial](protocol.md).

20 December 2026 in Paris. Internal T-001 criterion 4, US-141. This
tests the cost of obtaining frequent values during discovery on two
real database engines with synthetic data. It leaves the original
[support ticket measurements](../profile-transfer/README.md) and
the implementation in use unchanged.

## Why the width matters

The same eight columns were present in every inventory. Only columns
with at most 12 distinct non-null values qualified for these frequency
reads. The two numbers always qualified. Independently, two, four or
six text fields had 12 values each. The rest had 13. The short and
long texts took eight and 96 ASCII bytes per populated value.

* **Current** uses the actual native UNION ALL statement, one branch
  per eligible field.
* **Grouped** combines all eligible fields with GROUPING SETS.
* **Split** retains the two native numeric branches and combines only
  the eligible text fields using GROUPING SETS.

The table sums traffic during execution over 24 reads per method per
row, covering two databases, two row counts and six passes. A minus
sign means fewer bytes than current. Wins use time including validation
and distributed planning. Passing conditions also require lower work
and no increase in either measure of peak Trino user memory.

| Text bytes | Eligible text fields | Current traffic in bytes | Grouped change | Split change | Grouped wins /24 | Split wins /24 | Grouped passes /4 | Split passes /4 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 2 | 19,845,408 | +47.4% | −17.4% | 24 | 13 | 0 | 0 |
| 8 | 4 | 39,245,016 | +6.2% | −26.5% | 24 | 24 | 0 | 3 |
| 8 | 6 | 58,680,072 | −7.6% | −29.6% | 24 | 24 | 3 | 3 |
| 96 | 2 | 122,423,400 | +7.7% | −2.8% | 21 | 10 | 0 | 0 |
| 96 | 4 | 244,869,732 | +1.0% | −4.3% | 24 | 24 | 0 | 1 |
| 96 | 6 | 367,742,904 | −1.2% | −4.7% | 24 | 24 | 3 | 3 |

Across all eligible counts, splitting saved 26.52% of read traffic
for short text and 4.25% for long text. It saved about 31.24 million
bytes in **each** width group. Long text increased the denominator
without materially changing the absolute savings. Applying one savings
percentage to every dataset would misstate the benefit.

## Cost and failures

The [complete measurements](conditions.md) give median and maximum times,
wins, source statements, bytes, memory and failures in all 48 comparisons.
A condition is one database, row count, width and eligible count.
A method had to pass all eight conditions at the same eligible count
to advance. No averaging across conditions was used for this decision.

| Method | Tagged SELECTs | Read traffic in bytes | With checks in bytes | Processed bytes | Wins /144 | Passed /24 |
|---|---:|---:|---:|---:|---:|---:|
| Current | 864 | 852,806,532 | 857,401,206 | 802,518,144 | — | — |
| Grouped | 144 | 867,581,226 | 871,208,904 | 868,619,328 | 141 | 6 |
| Split | 432 | 790,335,726 | 794,322,096 | 802,518,144 | 119 | 10 |

* Grouped reduced median total time in all 24 conditions. It used
  more bytes with two or four eligible text fields, and more peak
  read memory in 11 conditions. Failures overlap.
* Split won all 96 pairs with four or six eligible text fields.
  With two, it missed the four-win minimum in six conditions. Four
  median totals increased. For example, on 38,011 PostgreSQL rows
  with long text the median increased from 241.1 to 252.2 ms.
  One other increase was under 0.01 ms. The rule uses the original
  nanosecond values.
* At six eligible text fields, both methods lost the memory check
  on the smaller PostgreSQL table with long text and the smaller
  MySQL table with short text. For the former the read peak rose from
  10,272 bytes to 18,080 grouped and 1,156,752 split. For the latter
  it rose from 4,120 to 5,304 grouped and 4,904 split.
* Using just the highest peak across any phase would pass 8 grouped
  and 17 split conditions. Using only execution would pass 6 and 10
  respectively. A validation or planning peak exceeded the read peak
  in 436 of 474 sequences. Neither scope measures total process memory
  or memory in the underlying database. The protocol required both.

## Source verification

Trino's [grouping documentation](https://trino.io/docs/current/sql/select.html)
explains how multiple groups can share an input scan. Its
[pushdown limits](https://trino.io/docs/current/optimizer/pushdown.html)
exclude complex grouping operations. In these runs, separate numeric
branches allowed PostgreSQL and MySQL to send seven line groups and
five crew groups. Grouping all fields moved the numeric values for
the whole table instead. Fewer statements alone did not establish
lower source traffic.

We checked the [distributed plans](https://trino.io/docs/current/sql/explain.html)
against independently tagged database SELECTs. All 600 grouped counts
at the sources matched plan predictions, with zero missed or spurious
field predictions among 1,536 tagged statements. Physical row counts
matched too. The physical byte counters reported zero throughout.
Use the loopback stream counts for traffic. They include protocol
overhead in both directions. Tables and percentages show raw totals.
For qualification only, we retained the full candidate bytes and
subtracted uncertain bytes from current. The meters recorded 640 such
bytes in timed reads and 840 across all phases, with no resets.

Trino's [resource documentation](https://trino.io/docs/current/admin/properties-resource-management.html)
describes the scope of query user memory. These sources were checked on
20 December 2026. Plans can change between versions. These measurements
apply to Trino 484, PostgreSQL 16.10 and MySQL 8.4.6 in this setup.

## Audit and reproduction

Separate implementations generated the [PostgreSQL](postgres.sql)
and [MySQL](mysql.sql) tables and the [Python reference](../../../../packages/engine/trial/width_reference.py).
The 24 tables contained 612,336 synthetic rows, counting each copy in
each database. Distinct and filled counts matched for every field. The
432 timed reads, six warm-ups, 24 inventories and 12 stale-count reads
all matched exactly on their first run. In each stale read, changing
the expected line count and bay cardinality suppressed just those two
groups. No ineligible field appeared in the frequency results.

Each read had its own validation and distributed plan. The
[1,422 events](measurements.jsonl) reconcile by statement, identity,
source, physical table and phase. There were no failed reads or
repeated batches. The test used separate read-only accounts, 20 s
limits and containers sharing an isolated loopback network. No external
model calls or client data were involved. The temporary services were
removed after the capture.

From `packages/engine` in the test environment, run these offline checks.

```console
python -m pytest -q tests/test_profile_width.py tests/test_profile_transfer.py
python -m trial.width_score
python -m trial.transfer_score
```

The [schedule](../../../../packages/engine/trial/profile_width.py) and
[scorer](../../../../packages/engine/trial/width_score.py) regenerate
the statements and references. The live setup uses the same
[isolated reader and meter](../profile-transfer/README.md#replay) as
the earlier study. This comparison ran serially. Concurrent statement
limits, timeout recovery and full application latency remain open.
