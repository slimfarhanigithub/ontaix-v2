# Following labels through SQL aliases

On 21 December 2026 in Paris we verified the optional
[draft_label_report](../../../../packages/engine/ontaix_engine/analytics/scoped_labels.py)
on the three releases from the [integer comparison](../integer-holdout/README.md).
The test concerns a proposed query's use of the approved vocabulary.
It provides no new model score. The last blind result remains a three-way
tie at 25/27.

## Why names alone failed

A projected quay can be called place, or a note can be called quay.
The earlier check looked for the column spelling in each comparison.
It could accept a nonexistent place and return a plausible zero. It could
also reject a valid lower-case label after the column was converted to
lower case. Neither changes the rows the scoped source makes available.

The extra check starts with a bound aggregate and follows qualified
columns through projections to their originating fields. It distinguishes
a free-text note from a closed status, area or zone. It follows parentheses
and ASCII case conversion in order. Trino documents
[limits on case conversion](https://trino.io/docs/current/functions/string.html).
The checker declines unverified non-ASCII conversions of known labels and
literal comparisons. It checks equality, inequality, distinctness,
membership lists and simple CASE comparisons. A literal on the left of
IN only needs a match in one of the candidate fields.

Accepted SQL stays byte-identical wherever possible. If the earlier
name check objects, recovery requires a single known field or case
projection with an explicit unquoted alias and only outer WHERE
references. The compiler changes just the alias token and references
in the original text. It rebinds the changed statement, requires the
same tree apart from that name, then runs the earlier checks. Complex
expressions, computed strings and subquery membership do not have a
general proof of vocabulary. A legitimate collision beyond the narrow
rewrite can still be declined.

This is an additional quality check. The caller must still provide
authorized, prefiltered views, approved relationships, checked metadata,
planning, metering and audited execution. The ordinary Ask path is
unchanged. The optional draft still uses at most one model call and
one planning request, with no row reads by the drafter.

## Evidence

We applied 56 [authored SQL templates](../../../../packages/engine/trial/label_controls.py)
to 22 visible populations per release, including sparse, dense, boundary
and empty data. There are 66 populations across the three releases,
with 60 distinct release and row combinations. There are only 56 distinct
decisions about SQL vocabulary because those decisions never use rows.

| Template category | Earlier preflight | New preflight | Templates | Runs |
| --- | --- | --- | ---: | ---: |
| Valid | Accepted | Unchanged | 14 | 308 |
| Valid | Rejected | Relabeled | 14 | 308 |
| Invalid | Accepted | Rejected | 22 | 484 |
| Invalid | Rejected | Rejected | 6 | 132 |

All 616 valid counts matched independently calculated Python counts
and SQLite queries. The other 616 had no plan or read events. We did
not execute the earlier invalid proposals. Zero wrong counts, planning
failures, read errors, invalid cells or invalid admissions occurred
on these controls. The free-text controls include excluded place names
as note comparisons, but those exact names do not occur in the notes.
All 84 previously accepted final statements from
the integer study passed the new label check byte-for-byte, 28 per
path. This cannot establish why earlier discarded replies failed.

The [event log](controls.jsonl) records 2,905 distinct events on an
isolated Trino 484 coordinator, including both plan checks for every
read. Median read time was 46 ms and p95 was 122 ms. This excludes
setup, planning and model time. The coordinator was stopped. No
provider calls or spend. The decision, SQL, population and target digest
was unchanged after adding correlated, set-operation and comparison
edge tests. The additional edge cases were checked offline.

From packages/engine, compare the pinned records with the [results](results.json).

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_scoped_labels.py tests/test_label_controls.py tests/test_label_replay.py
.venv/Scripts/python -B -m trial.label_replay
```
