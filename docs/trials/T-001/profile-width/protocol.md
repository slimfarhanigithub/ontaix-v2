# Do the source savings depend on text width and eligible field count?

T-001 criterion 4, US-141. 20 December 2026 in Paris. Freeze this plan
before observing either database. Keep the existing defaults and
[service desk results](../profile-transfer/README.md) unchanged.

## Independent inputs

Use three separate implementations of the same inspection data, one
each for PostgreSQL 16.10, MySQL 8.4.6 and a Python reference. Each
source gets all 12 combinations of 13,017 or 38,011 rows, eight or 96
ASCII bytes per non-null text value and two, four or six eligible text
fields. Record the table ID as size times 1,000 plus width times 10
plus eligible text field count. All tables have the same eight fields.

Each row starts at index i from zero. Line is i modulo seven minus
three and crew is 9,007,199,254,740,991 plus i modulo five. They are
null at multiples of 17 and 19 respectively. Text fields j from one
to six are null at multiples of 19 plus j. Other values start with
the corresponding letter A through F, a hyphen and the two-digit
residue of i plus three times j. Pad with x to the chosen width.
Use modulus 12 for the first eligible fields and 13 for the rest.
The native frequency cutoff is 12. Count all fields but request
frequencies only for the two numbers and eligible text fields.

## Run order and checks

Use the [same isolation and meters](../profile-transfer/protocol.md).
No client rows, production systems or remote inference. Separate
read-only roles. No external network, host mounts or published ports.
Keep the 20 s query and source limits. Verify SQL and Trino 484 events,
validate and plan before execution, and check tagged source SELECTs
against the source, table, fields, row counts and distributed plan.
Measure stream lengths in both directions. Never log stream contents.

Compare current native UNION ALL, grouped on all eligible fields and
split with two numeric probes and a grouped text probe. Run serially.
First run the 24 eight-field inventories and verify the counts. Then
warm all three queries once on each source at 13,017 rows, eight
bytes and six eligible text fields. Use six paired passes in all 24
cells, reversing traversal on alternate passes and using each of the
six query permutations exactly once. Finish with 12 stale-count reads
at 13,017 rows and both widths, six eligible text fields, both sources
and all three methods. Lower the expected line count by one and the
expected bay distinct count by one. Require exactly those groups to
be suppressed. Include every completed observation and report failures.

## Decision

Compare each alternative with current in each cell. Require all
reference answers, complete event reconciliation, lower median time
through the last page including validation and planning, at least
four wins in six paired times, fewer tagged SELECTs and no increase
in execution traffic even if uncertain bytes are removed only from
the control. Require no increase in maximum Trino user memory for
either the read alone or all three sequential phases. Report both
separately. Also report maximum time, total traffic including checks,
processed bytes and false positives and misses in predicted pushdown.

For a method and eligible count to merit a concurrent trial, every
combination of size, width and database must pass. Report cell-level
regressions even if averages improve. No production change follows.
This study covers profiling only. It cannot establish source concurrency
limits, timeout recovery, full app latency or market leadership.
