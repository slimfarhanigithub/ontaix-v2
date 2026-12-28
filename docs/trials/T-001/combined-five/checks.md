# Additional checks

The [main protocol](protocol.md) fixes six scored populations and four
extra inputs per question. During inference, both independent reference
authors reported the same four weaknesses in these ten populations.
Two negative-variance questions could accept zero, two consignments
with the same retainer could be counted once and strict comparison
against a retainer could accept equality. The authors did not see
model outputs. A separate [boundary dataset](../../../../packages/engine/trial/combined_edges.py)
per release now detects those mistakes and checks 14, 15 and 16 minutes.

Keep seed 10 out of the locked score. Report inputs 6–9 and 10
separately. Evaluate all admitted first numerical proposals including
previously wrong results. Proposals blocked before planning cannot be
read. The additional results measure only that subset. Retain the
first score for each question. Count wins, losses and ties on paired
questions. Several populations of the same question give one result.

## Separate selector diagnostic

None of the new fifteen questions triggered an entity operation on
the frozen candidate. An independent author wrote
[ten additional requests](../entity-measures/diagnostic.json) for the
fixed selector from 0d36ff0. The author knew the set of supported
operations. Eight ask for quantities or counts within that set. One
requires an absent identity and one requires an unsupported filter.
This enriched set does not estimate overall accuracy or change the
five-way score. Use the same offline 4B model and at most one call
per request. Keep every rejection, mismatch and transport failure.

A numerical match requires an accepted operation, the expected
operation key, identical compiled SQL and ten previously verified
Trino results. These are historical reads. Do not count them as new
database calls. Negative controls report withheld versus proposed
answers, the stage where they stopped and any errors separately.
Generic withholding earns no numerical or named-refusal credit.
