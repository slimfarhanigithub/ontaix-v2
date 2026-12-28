# Portable answer path and verification controls

21 December 2026 in Paris. **The new typed proposals matched 131/131
authorized Trino results.** These were authored operations, with no
language-model selection. In the [live five-way study](results.md)
under the [registered protocol](protocol.md), native scored 0/15.
None of the authored control results count as language credit.

## Change

The [native trial](../../../../packages/engine/trial/portable_path.py)
provides the same operation vocabulary on every authorized request.
The model can propose a filtered total, a grouped comparison or a
bounded sequence of filters, groups and windows. It can name a missing
field or abstain. A prompt heuristic cannot silently remove those
operations. The native response cannot supply SQL, an arbitrary constant
sum, a second proposal, a different catalog or an unapproved join.
A typed proposal can still express the wrong business question.

The [admission code](../../../../packages/engine/trial/portable_admission.py)
takes a checked event release or a checked parent and event release.
It reuses the established validation and planning policy independently
of the older study's three domain IDs. All five transports use this
same guard. The two-stage compiler casts every typed integer sum input
to DECIMAL(38,0) before aggregation, including sums over derived groups
and parent rows. Values beyond that precision remain outside the test.
These changes are isolated to the trial. Ordinary Ask, DAX execution
and the earlier comparisons are unchanged.

## Independent checks

| Authored operation set | Populations | Correct reads |
|---|---:|---:|
| Kiln filtered sum and distinct kilns within lot and day | 14 | 28/28 |
| Consignment parent amount, grouped quantity and signed detail sum | 1 | 3/3 |
| Bike same-day presence and station-day balance with a positive event | 14 | 28/28 |
| Dye treatments, work orders and instrument checks | 24 | 72/72 |
| Total | 53 | 131/131 |

The two kiln and two bike calculations used both frozen references
from the prior comparison. The other cases used separate calculations
over the scoped Python rows. All passed the same binding checks, two
Trino 484 plans and an audited read. The run verified 1,138 unique
events, then stopped the isolated coordinator. [Control definitions and
offline replay](../../../../packages/engine/trial/portable_controls.py)
verify the [archived observations](controls.jsonl) without a live read.

The kiln sum now returns 9,223,372,036,854,775,809 on the population
where all five original paths overflowed. Counting distinct kilns
within each lot and day gives 0, 0 and 2 on the three populations that
exposed a misleading all-zero original pass. The original measurements
retain their original credit.

The [new synthetic data](../../../../packages/engine/trial/portable_fixtures.py)
cover 24 populations with three empty views and 21 distinct nonempty
event distributions. An independent SQLite check also materialized the
raw values and evaluated the supplied view filters. Coverage includes
ties, negative amounts, multiple note definitions, denied detail,
hidden parents, visible parents with no visible detail and request-day
boundaries. All three domains still share a common event abstraction.

## Comparison readiness

The [request builder](../../../../packages/engine/trial/portable_requests.py)
and [capture processor](../../../../packages/engine/trial/portable_capture.py)
exercised all five installed handlers on fixed synthetic controls.
Each rendered 18 positions and parsed one scalar and 17 missing-fact
messages. The largest request was 5,654 bytes. The ordered request
digest was `229ea5df4e1645d4d5b00ca485e569b09918d11d8503d497b3be5f9e515d5ed8`.
No model was called for those controls. The [scorer](../../../../packages/engine/trial/portable_score.py)
requires all 96 independent target pairs to agree before any numerical
proposal is read. It counts every first question once, tracks all 15
repeats separately and withholds attempts on unavailable facts.
Decision timing excludes peer handler processing and report extraction.
An unclassified timeout loses credit and cannot establish a read count.
See the [live results](results.md) for all 90 decisions.

## Registered questions and execution status

Candidate 21d96a2 was frozen before three independent authors wrote
[15 questions](questions.json). Each saw only one domain description.
The normalized questions are distinct from 87 earlier questions.
No questions were excluded. An independent reviewer supplied the
[missing facts and aliases](gaps.json). The registration preceded inference.

Two independent [Python](../../../../packages/engine/trial/portable_truth_python.py)
and [SQLite](../../../../packages/engine/trial/portable_truth_sqlite.py)
implementations agreed on all 96 primary numerical targets. The
Python calculation uses the raw note. SQLite uses the verified
Boolean column. Reversing row order preserves every result.
Question 52/0 has eight zero answers. The other eleven numerical
questions each have at least two different primary values.

All twelve [additional checks](../../../../packages/engine/trial/portable_counterexamples.py)
have nonzero expected results. The extra charge on 52/0 is 550 cents.
These cases must be checked separately on admitted first attempts.
They cannot improve the score. Counts and figures for this section
come from the [independently verified targets](targets.json).

The [registration](inputs.json) pins the inputs and authorized
populations. All five installed handlers rendered the 90 scheduled
positions under the size limit. The largest request was 6,138 bytes.
The [ordered hashes](requests.json) cover every first and repeat
position. The [runner](../../../../packages/engine/trial/portable_study.py)
checks those hashes and existing dispatch markers before inference.
Dispatch requires a contiguous prefix of original positions. A marker
without a final response is a missed opportunity. The private capture
remains unchanged even if its message is malformed. Missing message
metadata yields an incomplete response or transport error, with no
answer credit. Preserve the digest of any malformed reply.
