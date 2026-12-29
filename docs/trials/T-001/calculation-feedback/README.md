# One correction after a calculation fails validation

20 December 2026 · T-001 · US-141 · Local development check

**Ten of 15 revised calculations returned the correct figure on all three
original populations.** Adding those ten to 35 original successes gives
45/50 (90%) on previously seen questions. Five attempts still failed
validation. More than 90% requires at least 46/50. This result cannot show
a lead over either library. Both libraries only had their original attempt.

| Ledger | Original exact | Additional proposals | Additional exact | Combined exact |
| --- | ---: | ---: | ---: | ---: |
| Service entries | 16/25 | 9 | 7 | 23/25 |
| Ticket transactions | 19/25 | 6 | 3 | 22/25 |
| Total | 35/50 | 15 | 10 | 45/50 |

Every accepted revision matched both the Python and SQLite references on
each seed. No wrong figures, policy blocks, planning failures or read errors
were observed. All 14 original refusals were carried forward without a new
request. The diagnostic provides no new refusal or false acceptance evidence.
The [original comparison](../ledger-holdout/README.md) remains the reference
for single attempts. Native stays selected and this option has no app wiring.

## What changed

The [calculation compiler](../../../../packages/engine/ontaix_engine/analytics/expressions.py)
can now test a note for exact equality to a bound string. The comparison
is case sensitive. It preserves empty text and spaces, and returns false
on a missing note. Negating the predicate therefore includes missing notes.
To require a present, nonempty note, exclude both null and the empty string.

The opt-in [feedback function](../../../../packages/engine/ontaix_engine/analytics/feedback.py)
uses the original request first. If a bounded calculation fails in a
recognized step or the result, the caller can fund one additional proposal.
It gets the same authorized question and release, a fixed stage hint and
a syntax guide. No rejected text, exception, rows or expected answer
enters that prompt. A missing fact, unsupported operation, provider failure,
invalid JSON, unknown step or explicitly unlisted place or state constructor
gets no revision. The compiler checks the new proposal from scratch. The
function performs no reads. The caller still enforces access, release,
budget, validation, planning and audit for any execution.

The [protocol](protocol.md) selects the 15 previously rejected calculation
responses using only their archived categories. The first raw messages were
discarded. We cannot tell which would have been accepted by the expanded
compiler on a first pass, or which rejections would have been eligible for
a revision in the new function. This diagnostic measures a fresh proposal,
new syntax and stage guidance together. It cannot isolate the contribution
of each change. The 45/50 composite is a development result.

## Remaining errors

| ID | Requested calculation | Rejection stage on both attempts |
| --- | --- | --- |
| 26-21 | Nonempty notes without manual review, counting spaces | Filter |
| 26-26 | Seven days ending on the last recorded date | Filter |
| 27-20 | Bookings with transactions on consecutive days | Window |
| 27-24 | Bookings with both missing and nonempty notes | Group |
| 27-31 | Net cents on each booking’s latest day, including ties | Filter |

The stored labels indicate where validation stopped. They cannot reconstruct
the precise mistake. Keep these questions as regressions. Use a fresh,
independently authored comparison with equal opportunities for correction
and separate first-attempt scores before proposing any change in direction.

## Data checks

On the original populations, service 26-31 always returned zero and was one
of the ten new successes. Ticket 27-09 and 27-18 also had constant reference
values. Excluding all three as a sensitivity check changes 33/47 first
successes to 42/47 combined. Both original denominators stand.

A [separate writer](../../../../packages/engine/trial/feedback_population.py)
created four more visible populations per ledger without seeing the proposals.
All 50 expected answers varied. The three earlier constants now varied
across 1, 4, 2, 6 for 26-31, across 2, 5, 1, 3 for 27-09 and across 6,
3, 4, 9 for 27-18. Both reference programs agreed on all 200 figures.
The [transfer check](transfer.md) kept each chosen proposal fixed, including
the five failed revisions. All 45 usable plans held on all four populations.
Across 403 new visible records the [audit](transfer.jsonl) recorded 613
events. The [results](transfer.json) show 180 exact reads, 20 repeated
failures and 56 withheld observations of the 14 unavailable requests, each
repeated four times. Median and p95 SELECT time were 81 and 199 ms. This checks sensitivity to new data on known questions. It adds
no new business questions or model responses.

The independent [text controls](../../../../packages/engine/trial/note_oracle.py)
supplied five small populations including empty, missing, case changes,
whitespace, apostrophes, punctuation, embedded line breaks and visually
similar Unicode strings. All 40 aggregate checks matched in Trino 484
before additional model calls.

A separate review found a trial adapter bug. Walking the parsed SQL tree
could swap two parameters inside a date difference and reverse its sign.
The [adapter](../../../../packages/engine/trial/typed_literal.py) now
labels parameters in original SQL order before parsing and binds values
by those labels. All 45 accepted ledger calculations retain the same SQL.
A separate isolated run checked positive, negative and zero differences
across the five text populations. All 15 matched Python, with 76 distinct
events in the [date audit](dates.jsonl). These controls are outside the
accuracy denominator.

## Can the compiler express the last five questions?

A separate writer received the question list and compiler language,
without the recorded proposals, outcomes, populations or reference
programs. After the diagnostic, we tested the [five authored
calculations](authored.json) for the unresolved IDs against all three
original and four additional populations per domain. The [control
audit](authored.jsonl) recorded 232 events. All 35 answers matched both
references. Median and p95 SELECT time were 125 and 287 ms.

These checks establish that the current language can express the five
requests on these data. The planner still failed to produce them. None
of these calculations entered a model prompt or replaced a scored result.

## Cost and replay

The same approved EU deployment and trial rates as the earlier ledger study
applied. There were 15 additional responses with 16,995 input tokens,
zero cached tokens and 882 output tokens. Estimated incremental cost was
EUR 0.046827, taking the series to EUR 5.840150 of 12. Peak exposure with
reservations was EUR 0.193759 within the additional EUR 0.40 stop.
The median and p95 were 1,046 and 1,236 ms per model request, and 118 and
241 ms per admitted SELECT across 30 reads. Read timing excludes planning.
Separate runs cannot establish end-to-end application latency.

The [setup](setup.jsonl), [text controls](controls.jsonl) and
[answer reads](reads.jsonl) contain 385 distinct Trino event IDs, separate
from the original 1,531. The runner used an isolated networkless Trino
container with no mounted directories or published ports, checked every
visible record and ran both validation and distributed planning before
each read. Hashed events bind the observed queries and catalogs. They cannot
independently demonstrate network isolation or production authorization.
See the [model observations](calls.jsonl) and [full results](results.json).

From `packages/engine` with its virtual environment active, run
`python -B -m trial.feedback_score` and
`python -B -m pytest -p no:cacheprovider -q tests/test_calculation_feedback.py`.
The [tests](../../../../packages/engine/tests/test_calculation_feedback.py)
also replay the date, transfer and authored calculation checks. They use no network and execute
no model SQL.
