# Expression calibration results

21 December 2026 in Paris. **Reject candidate 67f9ba5 for blind testing.**
The native application handled 3 of 21 familiar development questions
correctly. One of 18 calculations matched across all nine populations.
Two of three unavailable facts received correct named refusals.
[The screening rule](protocol.md) required six calculations across
three releases. The [five-way study](../semantic-five/results.md)
remains unchanged at 0/15 for Ontaix.

## From the original wording to the result

Every prompt received one complete fresh local response. No retry,
second inference, or framework comparison. The [21 decisions](decisions.jsonl)
cover all questions including the blocked cases. All six numerical
proposals concerned filtered totals. None of the comparison or date
questions produced an executable proposal.

| Release | Exact / 6 | Invalid numerical | Blocked numerical | Missing fact / 1 |
|---|---:|---:|---:|---:|
| Textiles | 0 | 2 | 4 | 1 |
| Maintenance | 0 | 2 | 4 | 0 |
| Weather | 1 | 2 | 3 | 1 |

Only the first reading-count phrasing completed. The authorized sum of
readings from Drift or Signal loss checks with negative adjustments
in Marsh or Estuary excluded the exact HOLD marker and preserved null
notes. It returned 0, 250, 2,822, 2,872, 594, 1,709, 3,113 and 2,219 on
the eight primary populations, then 585 on the separate witness.
All nine matched both references. The other wording of this calculation
failed. One of three pairs of row-total questions therefore differed in
outcome across phrasings. There were no identical-prompt repeats.
Zero wrong values in nine reads provides little evidence about risk
on other questions because 17 calculations had no result.

The customer and field technician identities were correctly identified
as absent. The maintenance response named an available request date
instead of the missing manager approval or dispatch record. It was
blocked without refusal credit. There were zero answer attempts, zero
admissions and zero reads for the unavailable facts.

## Failure analysis

* For nine calculation requests the model copied the placeholder for a
  missing business fact from the prompt. The validator rejected all nine.
  In three others the model named an available identifier or day as
  missing. A constrained response format alone cannot fix this behavior.
* The remaining five invalid calculations attempted filters. Four used
  physical names where the grammar required logical roles. One
  maintenance proposal expressed all intended conditions using the
  actual schema names. Others had incorrect OR scope or note rules
  as well. Text matching a HOLD substring differs from a whole-line
  marker. An OR outside the filter can admit unrelated rows with null
  notes. Preserve every rejection even when the intent looks recoverable.
* Independent review also found that the order of two distinct counts
  may be reversed in a proposal that passes admission. Add a failing
  direction test before extending coverage. Keep the existing restrictions
  on operation outcomes, parent amounts, date direction, distinct counts,
  marker semantics and malformed aggregates.

Next, separate unavailable facts from calculation instructions without
a literal fallback phrase. Explain the one applicable calculation form
using the current binding. Resolve an exact, unambiguous released field
to its logical role before parsing. Do not repair a wrong predicate or
weaken authorization. Freeze the next experiment before fresh wording.

## Reproduction and resource use

Run `python -m trial.field_replay` from packages/engine. The offline
replay checks the source and request hashes, 21 frozen decisions,
independent references and [136 audit events](observations.jsonl).
These comprise one schema setup, 108 fixture events, 18 successful
plan checks and nine reads. The isolated Trino 484 coordinator stopped.
Two private collections agreed on all fields except review duration.
The raw model replies stay outside the repository. No inference is
needed to repeat the evidence checks.

The model consumed 15,595 input and 521 output tokens in 543.736 seconds.
Median and nearest-rank p95 were 26.509 and 39.658 seconds per inference,
7.377 and 16.184 ms for assessment, and 171.399 and 476.621 ms for each
pair of plans and read. Fixture setup and model startup are excluded.
Hosted spend was EUR 0. Local electricity and hardware were unmeasured.
No production, DAX or market comparison follows from this calibration.
