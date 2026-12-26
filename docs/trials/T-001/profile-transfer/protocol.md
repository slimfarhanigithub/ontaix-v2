# Can we cut source traffic by keeping numeric grouping in the database?

T-001, US-141. 20 December 2026 in Paris. Freeze this plan before the
first observations. Keep existing measurements and defaults intact.

## Scope

Build service desk tables of 521, 12,011 and 55,003 synthetic rows in
each of PostgreSQL 16.10 and MySQL 8.4.6. Use a separate author's Python
reference and implement both database fixtures separately. Include two
bigints and six variable-length text fields with nulls, repeated values,
spaces, case, punctuation, non-ASCII text and long strings. Check counts
and all frequencies. Include stale counts on a numeric and text field.

Use Trino 484, a dedicated read-only role per source, 20 s query and
source limits and the existing trial policies. Use temporary containers
on loopback only, no published port, external network or host bind.
Measure bytes in each direction on dedicated local JDBC connections.
Count stream lengths only, never inspect or save connection contents.
Capture timings, source tags, summary plan evidence and query event
metadata separately, with validation and distributed planning before
each read. Check for cross-source traffic, missing events and unmatched
source counts. Keep warm-up and calibration separate.

## Measurements

Compare native UNION ALL with one GROUPING SETS statement. On mixed
projections also compare keeping both numeric probes separate and
combining just the text probes. Decide these groups by declared type
before the test. Do not select by the observed winner.

Use the two numeric fields, all six text fields, two numeric plus the
first two text fields, and all eight fields. Run six passes. Alternate
forward and reverse traversal of the cells. Balance query order with
three starts and their reversals on three-arm cells and three starts
per arm on two-arm cells. Run serially. Include all completed reads.
Report any errors and any repeated runs. Do not pool timings across
sizes to decide which method wins.

Compare predicted source aggregation from distributed plans with
observed tagged source SELECTs. Report missed and spurious predictions.
Measure time to the last page, time including both checks, statement
counts, actual stream bytes, processed bytes and peak Trino user memory
separately. Stream counts include database protocol overhead. They do
not represent disk I/O or link-layer traffic. The meter can affect timing.

## Decision

Require exact results, complete event evidence and no loss of the stale
count protections. For a candidate to justify a fresh trial in a given
cell require a lower median time including both checks, at least four
paired wins on that measure out of six, strictly fewer tagged SELECTs,
no increase in total read-phase stream bytes and no rise in maximum
reported peak user memory. A method has to pass on both databases at
both larger sizes in the same projection to merit a broader evaluation
of that projection. A tie on time is not a win. No change to production
or to the original trial scores follows from these results.
