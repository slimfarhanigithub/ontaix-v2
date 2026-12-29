# What crosses the database connection during discovery?

20 December 2026 in Paris. T-001 criterion 4, US-141.

**The eight-field profile qualified under both memory checks.** On the two
larger tables in PostgreSQL and MySQL, keeping two integer counts in
the database and grouping the six text fields together cut measured
traffic by 34.3% over the 24 reads. Grouping all eight fields together
cut traffic by 17.2% and had the shortest median time in all four cases.
For six text fields the outcome depends on how peak memory is measured.
Keep the default reader unchanged.

## The eight-field result

Each time below is the median of six passes in milliseconds. It includes
validation, distributed planning and reading through the last page.
Numbers in parentheses are paired wins over the current query.

| Database | Rows | Current | Grouped | Split |
|---|---:|---:|---:|---:|
| PostgreSQL | 12,011 | 460 | 221 (6) | 275 (6) |
| MySQL | 12,011 | 600 | 211 (6) | 311 (6) |
| PostgreSQL | 55,003 | 657 | 313 (6) | 386 (5) |
| MySQL | 55,003 | 880 | 350 (6) | 409 (6) |

The next table **sums** the same 24 frequency reads per method.
Traffic counts both directions at a loopback meter. The first three
byte columns cover execution only. The last includes both checks.

| Query | Tagged SELECTs | From JDBC | From database | Read bytes | With checks |
|---|---:|---:|---:|---:|---:|
| Current | 192 | 598,692 | 65,371,932 | 65,970,624 | 66,794,016 |
| Grouped | 24 | 209,400 | 54,446,154 | 54,655,554 | 55,286,514 |
| Split | 72 | 349,728 | 42,965,748 | 43,315,476 | 43,977,168 |

Trino reported 50,291,424 processed bytes for current and split and
64,762,992 for grouped. All physical byte counters read zero. Processed
bytes alone would miss the transfer savings. The earlier
[typed profile study](../typed-profile/README.md) had no direct stream
measurement. Its conclusions stand on its own inputs.

## Why this should stay conditional

* **Current** uses the actual native frequency statement. Each field
  has a separate branch in a UNION ALL.
* **Grouped** uses GROUPING SETS across all requested fields.
* **Split** keeps the two original numeric branches and uses GROUPING
  SETS on the text fields only. It was tested on mixed profiles only.

Trino calls the delegation of work to the underlying database
[pushdown](https://trino.io/docs/current/optimizer/pushdown.html).
Its documentation lists complex grouping operations among the limits.
In these runs, the numeric branches could return just three and five
groups respectively. The text probes fetched ungrouped rows. Combining
only text preserved the numeric grouping. Combining numbers alone
proved particularly costly. For example, on 55,003 PostgreSQL rows the
six reads transferred 60,282 bytes with separate counts and 8,106,384
when grouped together.

The distributed plan identified all 376 source SELECTs with a grouped
count, with zero missed or spurious field predictions across 1,134
tagged SELECTs. The replay compares the plan's connector query with
the field grouped in the independently logged statement. All physical
row counts also agreed with the independent reference. The prediction
is specific to these statements, Trino 484 and the two connectors.
[EXPLAIN](https://trino.io/docs/current/sql/explain.html) can change
format across versions. Documentation checked on 20 December 2026.

Grouped won 129 of 144 timed pairs and passed all checks in 9 of 24
cases. It increased read bytes in ten cases. Split won 53 of 72 and
passed in 5 of 12. It reduced traffic in all twelve but increased maximum
reported peak user memory in four. Both strategies failed the memory
check on the smallest eight-field tables. These counters measure
Trino's reported user memory, which can vary considerably across
executions. They do not measure total process or database memory.

## Sensitivity to peak memory

The protocol specified maximum reported peak user memory without saying
which phases to include. The main table uses SELECT peaks, as in the
earlier typed study. A second calculation takes the largest of the
three peaks for each query, including validation and distributed planning.
One of those checks exceeded the read peak in 318 of 378 sequences.
The phases run sequentially, so their peaks are never added together.

Including those phases raises passing comparisons from 14 to 18 of 36.
Grouped passes 12 of 24 and split passes 6 of 12. Both methods now pass
on the smallest MySQL eight-field table. Grouping six text fields also
passes at 12,011 rows on MySQL and 55,003 on PostgreSQL. There are no
other changes, even with the conservative byte calculation below.

The six-text query won all 24 paired time comparisons on the larger
tables and used fewer bytes in each of the four cases. Read peaks
of 4,736 bytes versus 2,944 and 3,216 respectively were its only two
misses there. That projection merits a separate memory check. Both
eight-field methods qualify for another trial regardless of which
memory measure we use.

## Evidence and limits

The [protocol](protocol.md) specifies six balanced passes across 24
combinations of database, size and projection. Each method was first
equally often. We alternated traversal direction and ran one Trino
query at a time. The 360 timed reads exclude six inventory reads,
six warm-ups and six stale-count checks. Timing excludes the meter's
wait for closed connections and the wait for each matching audit event.
Latency includes any impact of forwarding traffic through the meter.
This is a local comparison. Network distance, concurrency and production
performance remain open.

An independent author supplied the [Python calculation](../../../../packages/engine/trial/ticket_reference.py)
for ticket numbers beginning at one. Separate [PostgreSQL](postgres.sql)
and [MySQL](mysql.sql) statements generated 67,535 synthetic tickets
per database. All 378 reads matched, including exact frequencies for
empty strings, case variants, spaces, non-ASCII text and 64-bit keys.
We changed one supplied filled count and one supplied distinct count.
Every method withheld just those two groups on both databases. These
checks do not detect a change that preserves both counts.

The [measurements](measurements.jsonl) cover 1,134 unique Trino events,
three per read. Setup used separate database administrators. Trino used
dedicated read-only accounts and the trial policy. The three services
and client shared an isolated loopback namespace with no external network,
published port or host mount. There were no model calls. All temporary
containers were removed. The archive alone cannot verify container
isolation. Source tags identify executions by a digest of the Trino
query identifier. Fetches and preparations earn no additional credit.

The [calibration](calibration.md) records the first failed connection
check and the revised accounting before the sweep. Each phase's
`stream` array reports bytes arriving from JDBC, bytes arriving from the
database, lengths of blocks with write errors, read resets and accepted
connections. Across 386,038,169 measured bytes, 31 MySQL phases had
write errors on blocks totaling 1,480 bytes. Of those, 1,320 bytes were
in reads. No read resets occurred. Those bytes are counted as arriving
at the meter. Successful delivery at the other end is unknown.
Subtracting every such byte from the current method alone changed none
of the 36 decisions. Counts include protocol and connection overhead.
They exclude packet headers, retransmissions and disk traffic.

## Full results

Each pair lists current first and the candidate second. **Read** and
**Total** show median milliseconds. **Max** is the slowest total.
**Wins** counts faster totals out of six. Traffic is the sum of
read-phase stream bytes. Memory is the maximum reported SELECT peak in bytes.
All candidates used fewer source SELECTs. Current used one per field,
grouped used one and split used three per read. A pass also requires
a lower median total, at least four wins and no increase in traffic or
memory. A projection must pass at both larger sizes on both databases.
The final column lists each unmet condition.

| Database | Rows | Fields | Query | Read | Total | Max | Wins | Traffic | Memory | Result |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| PostgreSQL | 521 | 2 numbers | grouped | 65.9 / 61.3 | 141.6 / 137.3 | 351.9 / 543.1 | 5 | 60,030 / 120,630 | 1,141,680 / 1,607,568 | bytes, memory |
| PostgreSQL | 521 | 6 text | grouped | 334.1 / 80.4 | 501.2 / 168.8 | 691.1 / 254.7 | 6 | 373,188 / 243,708 | 3,152,448 / 1,700,696 | pass |
| PostgreSQL | 521 | 2 + 2 | grouped | 100.5 / 62.1 | 210.9 / 136.7 | 589.2 / 275.8 | 6 | 169,770 / 175,638 | 2,191,576 / 1,689,184 | bytes |
| PostgreSQL | 521 | 2 + 2 | split | 100.5 / 113.1 | 210.9 / 211.5 | 589.2 / 539.6 | 3 | 169,770 / 149,754 | 2,191,576 / 1,142,656 | time, wins |
| PostgreSQL | 521 | 2 + 6 | grouped | 231.7 / 87.3 | 426.3 / 193.6 | 1060.5 / 256.4 | 6 | 402,174 / 319,764 | 29,656 / 1,776,920 | memory |
| PostgreSQL | 521 | 2 + 6 | split | 231.7 / 125.1 | 426.3 / 253.0 | 1060.5 / 382.3 | 6 | 402,174 / 272,694 | 29,656 / 2,193,752 | memory |
| MySQL | 521 | 2 numbers | grouped | 76.7 / 69.2 | 168.7 / 158.6 | 366.5 / 260.8 | 5 | 181,866 / 165,348 | 1,141,680 / 1,607,568 | memory |
| MySQL | 521 | 6 text | grouped | 368.1 / 75.1 | 514.8 / 165.6 | 1196.8 / 323.3 | 6 | 559,722 / 252,060 | 3,335,656 / 1,700,696 | pass |
| MySQL | 521 | 2 + 2 | grouped | 154.4 / 75.5 | 280.1 / 173.2 | 382.8 / 340.9 | 6 | 346,104 / 202,110 | 2,284,176 / 3,968 | pass |
| MySQL | 521 | 2 + 2 | split | 154.4 / 173.8 | 280.1 / 329.9 | 382.8 / 476.8 | 3 | 346,104 / 293,262 | 2,284,176 / 3,640 | time, wins |
| MySQL | 521 | 2 + 6 | grouped | 543.2 / 102.6 | 751.2 / 221.1 | 1466.0 / 295.4 | 6 | 687,522 / 288,708 | 3,688 / 5,248 | memory |
| MySQL | 521 | 2 + 6 | split | 543.2 / 135.0 | 751.2 / 289.9 | 1466.0 / 390.3 | 6 | 687,522 / 379,860 | 3,688 / 4,408 | memory |
| PostgreSQL | 12,011 | 2 numbers | grouped | 89.0 / 72.2 | 178.3 / 171.7 | 266.0 / 200.8 | 4 | 60,354 / 1,804,908 | 1,141,680 / 1,051,952 | bytes |
| PostgreSQL | 12,011 | 6 text | grouped | 351.9 / 88.3 | 481.0 / 214.2 | 1104.1 / 282.7 | 6 | 7,166,040 / 4,623,588 | 1,052,368 / 4,736 | pass |
| PostgreSQL | 12,011 | 2 + 2 | grouped | 149.9 / 95.6 | 299.0 / 170.6 | 349.7 / 320.5 | 6 | 2,338,848 / 3,063,462 | 1,050,336 / 3,968 | bytes |
| PostgreSQL | 12,011 | 2 + 2 | split | 149.9 / 180.9 | 299.0 / 358.7 | 349.7 / 403.9 | 2 | 2,338,848 / 1,836,276 | 1,050,336 / 1,142,680 | time, wins, memory |
| PostgreSQL | 12,011 | 2 + 6 | grouped | 260.2 / 130.1 | 459.8 / 221.2 | 1046.9 / 341.8 | 6 | 7,195,218 / 5,901,246 | 1,144,336 / 5,248 | pass |
| PostgreSQL | 12,011 | 2 + 6 | split | 260.2 / 150.5 | 459.8 / 274.8 | 1046.9 / 485.8 | 6 | 7,195,218 / 4,652,766 | 1,144,336 / 4,368 | pass |
| MySQL | 12,011 | 2 numbers | grouped | 99.9 / 87.9 | 246.9 / 176.8 | 331.1 / 334.2 | 5 | 182,250 / 1,230,678 | 480 / 3,328 | bytes, memory |
| MySQL | 12,011 | 6 text | grouped | 309.2 / 124.8 | 501.5 / 223.5 | 1278.9 / 327.0 | 6 | 4,876,494 / 3,188,316 | 2,944 / 4,736 | memory |
| MySQL | 12,011 | 2 + 2 | grouped | 166.5 / 96.6 | 298.6 / 207.7 | 677.7 / 230.8 | 6 | 1,689,702 / 2,058,450 | 1,142,456 / 3,968 | bytes |
| MySQL | 12,011 | 2 + 2 | split | 166.5 / 143.0 | 298.6 / 265.8 | 677.7 / 523.7 | 4 | 1,689,702 / 1,360,884 | 1,142,456 / 1,144,880 | memory |
| MySQL | 12,011 | 2 + 6 | grouped | 387.1 / 117.3 | 600.4 / 211.2 | 1126.5 / 266.6 | 6 | 5,004,534 / 4,013,922 | 2,685,888 / 5,248 | pass |
| MySQL | 12,011 | 2 + 6 | split | 387.1 / 178.2 | 600.4 / 310.9 | 1126.5 / 560.3 | 6 | 5,004,534 / 3,316,356 | 2,685,888 / 4,256 | pass |
| PostgreSQL | 55,003 | 2 numbers | grouped | 82.1 / 95.1 | 164.3 / 192.4 | 209.4 / 224.5 | 1 | 60,282 / 8,106,384 | 480 / 3,328 | time, wins, bytes, memory |
| PostgreSQL | 55,003 | 6 text | grouped | 356.5 / 176.2 | 510.0 / 266.6 | 845.1 / 373.0 | 6 | 32,583,936 / 21,013,632 | 3,216 / 4,736 | memory |
| PostgreSQL | 55,003 | 2 + 2 | grouped | 135.5 / 131.9 | 260.1 / 221.4 | 509.5 / 520.8 | 5 | 10,453,542 / 13,868,550 | 1,142,512 / 3,968 | bytes |
| PostgreSQL | 55,003 | 2 + 2 | split | 135.5 / 147.5 | 260.1 / 250.5 | 509.5 / 403.3 | 2 | 10,453,542 / 8,145,426 | 1,142,512 / 3,488 | wins |
| PostgreSQL | 55,003 | 2 + 6 | grouped | 428.0 / 221.7 | 656.8 / 312.6 | 912.9 / 351.5 | 6 | 32,613,042 / 26,787,156 | 1,144,784 / 5,248 | pass |
| PostgreSQL | 55,003 | 2 + 6 | split | 428.0 / 259.7 | 656.8 / 386.4 | 912.9 / 487.3 | 5 | 32,613,042 / 21,042,738 | 1,144,784 / 4,256 | pass |
| MySQL | 55,003 | 2 numbers | grouped | 126.8 / 116.6 | 226.1 / 229.4 | 303.1 / 254.4 | 3 | 182,274 / 5,215,746 | 480 / 3,328 | time, wins, bytes, memory |
| MySQL | 55,003 | 6 text | grouped | 375.0 / 202.5 | 534.8 / 304.9 | 1173.7 / 340.4 | 6 | 21,029,766 / 14,175,552 | 1,401,504 / 4,736 | pass |
| MySQL | 55,003 | 2 + 2 | grouped | 227.2 / 172.0 | 383.8 / 282.5 | 455.5 / 441.8 | 5 | 6,715,800 / 9,003,336 | 1,050,008 / 3,968 | bytes |
| MySQL | 55,003 | 2 + 2 | split | 227.2 / 222.7 | 383.8 / 360.5 | 455.5 / 432.6 | 4 | 6,715,800 / 5,353,722 | 1,050,008 / 3,488 | pass |
| MySQL | 55,003 | 2 + 6 | grouped | 653.3 / 245.2 | 880.3 / 350.4 | 1217.5 / 516.1 | 6 | 21,157,830 / 17,953,230 | 1,402,072 / 5,248 | pass |
| MySQL | 55,003 | 2 + 6 | split | 653.3 / 274.2 | 880.3 / 408.6 | 1217.5 / 453.6 | 6 | 21,157,830 / 14,303,616 | 1,402,072 / 4,176 | pass |

## Replay

From `packages/engine` in the locked environment, run

```text
python -m pytest -q tests/test_profile_transfer.py
python -m trial.transfer_score
```

These regenerate the query text, schedules, references and decision
table without starting the services. The tests use local socket pairs
for the counter. The [live reader](../../../../packages/engine/trial/transfer_reader.py)
is for the isolated namespace only. It expects Trino on loopback with
JDBC routed through the [meters](../../../../packages/engine/trial/transfer_stream.py)
on 15432 for PostgreSQL and 13306 for MySQL. The trial used the existing
query comment format `profile-id-$QUERY_ID`, separate source logging
and the native trial resource group. Only the aggregate results, plan
descriptors, source field names, digests and counters are retained in
the evidence. The next comparison needs independently varied text
widths, numbers of eligible fields and concurrent source activity.
