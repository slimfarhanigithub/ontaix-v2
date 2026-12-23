# Registration of the multistage comparison

23 December 2026 in Paris. The [protocol](protocol.md) and data
generator preceded authorship. Local QA revision `4c3a54e` locked
the candidate, including development revision `c7294c4`, the shared
evaluation code and an inventory of 599 Python sources. All work on
later candidates stays outside this checkout.

## Selection

Three independent authors each received the same brief and the
business vocabulary of one release. No author received a previous
question, candidate code or data. The brief requested a filtered
calculation with a boundary, a grouped comparison, a calendar
calculation, a multistage calculation and a request missing one fact.
It specified natural wording, a single integer, precision around
ties and signs, and an interpretation for review. Each author wrote
their own replacements. The reviewer screened against 277 earlier
questions before any candidate coverage check. The common scheduler
also verified eligibility and normalized text uniqueness.

The following seven initial requests were retired solely for
semantic overlap. The original wording and reasons are retained
here. Every [final question](questions.json) stays in the denominator.

* 51/0 “How many net metres of fabric were recorded on Tinted treatments costing at least 5,000 cents that had no hold instruction? Include treatments with no colour note.” Same metres, cost floor and no-hold intent as the earlier Fixed treatment question.
* 51/1 “What was the difference in cents between the highest and lowest net dye costs among Amber, Madder, Lichen and Flax? Include any dye house with no treatments at a net cost of zero.” Same range calculation including zero for empty locations as the earlier network spread.
* 52/0 “For Basin work orders authorised for at least 50,000 cents, what was the net labour time in minutes recorded on Started operations at Pulley? Include negative adjustments.” Very close to earlier labour totals filtered by authorised amount, region, workshop and outcome.
* 52/3 “What was the total cost overrun in cents on work orders with at least one undocumented Completed operation? Compare each order’s authorised amount with the net charges for all its Completed operations across all workshops. Do not offset one order’s overrun with another order’s savings.” Same positive Completed overrun operation as the earlier Piston qualification.
* 52/4 “How many distinct work orders had at least one Completed operation covered by a warranty? Count each order once, even if warranty coverage applied to several operations.” Earlier distinct-entity count with a warranty status dependency.
* 53/0 “What was the net adjustment in cents for Drift checks with a reading count of at least 50 and an observer note of exactly HOLD, with matching capitalization and no extra characters?” Same net adjustment with reading floor and exact marker as the earlier Leak question.
* 53/1 “How many stations had more Signal loss checks than Power fault and Leak checks combined?” Nearly the same station comparison of one diagnosis against two combined, with direction reversed.

Some familiar steps remain. For example, 51/3 uses a known hold
and subsequent fix sequence but sums the signed length of tied
fixes on one day. The earlier reserve calculation used costs over
an interval, grouped by house, with a positive balance test. On
52/2 pre-request completions are discarded before computing the
first date and the seventh day starts the qualifying interval.
On 53/4 gross labor cost per check is missing, distinct from an
assumed uniform fee. Registered [names](gaps.json) are limited to
the unavailable business facts. Use the existing exact matcher.

## Independent answers

One implementation uses [Python](../../../../packages/engine/trial/pipeline_python.py).
A second uses [SQLite](../../../../packages/engine/trial/pipeline_sqlite.py).
A third author designed [small examples](../../../../packages/engine/trial/pipeline_counterexamples.py)
and supplied hand calculations without access to either implementation.
All three worked from the final questions and release definitions.
None had access to the candidate or model outputs.

All 96 primary values agree, including after reversing row order.
The 24 primary and three witness installations have unique source
fingerprints. Two primary vectors are constant. The idle-order range
on 52/1 is always one and 53/2 has no successive leak dates. Both
questions stay. The independent witness changes both answers to two.
Every other primary vector varies.

| Domain | Index | Witness | Hand calculation |
|---|---:|---:|---|
| 51 | 0 | 12 | 7 + 1 + 2 + 1 + 0 + 1 rolls across batches |
| 51 | 1 | 2 | Lichen wins on batches 101 and 104 |
| 51 | 2 | 3 | Batches 101, 103 and 106, once each |
| 51 | 3 | 42 | 51 − 6 + 24 − 27 metres |
| 52 | 0 | 7 | 3 + 2 + 1 + 1 operations |
| 52 | 1 | 2 | Counts of 2, 1, 1 and 0 across the four regions |
| 52 | 2 | 4 | Four waits of 7, 9, 10 and 9 days |
| 52 | 3 | 3 | Orders 207, 211 and 215. This question has no date cutoff. |
| 53 | 0 | 401 | 200 + 1 + 1 + 199 cents |
| 53 | 1 | 4 | Three pairs among 301–303, one between 304 and 305 |
| 53 | 2 | 2 | March 1 and 2, 2024, once each |
| 53 | 3 | 8 | 3 + 2 + 1 + 0 + 2 Drift checks |

## Preflight

After the wording was final, the native path offered no calculation
on any of the twelve numerical requests. It offered only a skip on
51/1 and 53/3, and a missing-fact field on the other ten. This caps
the candidate at three points before inference. All configurations
still receive all 90 scheduled positions between them. The protocol
and scoring remain unchanged. No model selection, target or recorded
response informed the choice of questions.
