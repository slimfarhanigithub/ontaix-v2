# Entity counts and ranked amounts

The native path in the [five-way study](../end-to-end-five/README.md)
counted repeated events and removed zero-duration hires. The original
5/15 score stands. This work checks how to prevent both errors on a
reviewed operation. It does not measure free-form question accuracy.

## Findings

All **350** independent reads on the isolated Trino coordinator agreed
with both Python and SQLite. Every read followed validation and
distributed planning. The [event archive](controls.jsonl) verifies
1,531 unique events including setup. No hosted calls were made.

| Synthetic release | Choices | Populations | Correct reads |
|---|---:|---:|---:|
| Kiln steps | 12 | 10 | 120 |
| Consignment entries | 13 | 10 | 130 |
| Rental sessions | 10 | 10 | 100 |

The ten populations consist of the original six, the two additional
stress inputs and [two more](../../../../packages/engine/trial/entity_extra.py)
per release. The new data include zero ties in every status, competing
IDs on one date, orphaned entries, denied locations and parents without
visible details. Forty cells also agree with the original references.

Both previously incorrect operations now give the right number on all
ten inputs for their release. A distinct entity count uses the approved
parent link and the parent identifier. The ranked amount filters by the
approved status, retains zero quantities and takes the signed amount on
the selected event. Ties use earliest day and smallest event identifier.
The trial varies the status and the ranking direction on all three releases.

## Boundary

The [selector](../../../../packages/engine/ontaix_engine/analytics/entity_measures.py)
offers a release-specific set of business operations. A model may name
one key. It may decline. It cannot provide filters or SQL in this path.
A reviewed suggestion is bound to the exact question, proposal and live
release, including the scope. The digest only detects changes. It grants
no access. Always require policy authorization and both plan checks.
Ordinary Ask is unchanged.

English vetoes cover some mismatched identities, counting subjects,
dates, orderings and qualifiers. They cannot establish that every phrase
was understood. A known location or record can be unsupported without
being a missing identity. The current validator treats equality between
two date fields as a second relationship. It remains unavailable under
this release. Only strict before and after comparisons are offered.
This path targets Trino. There is no new live DAX evidence.

## Offline verification

Run the following from `packages/engine`. The tests recompute both
answers, check the exact ordered statements, source snapshots, query
events, plans and readings, and fail if any result is missing.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_entity_measures.py tests/test_entity_trial.py
```
