# Composition diagnostics on known questions

23 December 2026 in Paris. This is native-only development evidence.
Keep the [blind result](results.md) at 1/15. Development used an isolated
branch rooted at `40a8be9`, before the new blind inputs. Evaluation
happened on local synthetic fixtures. No production path changed.

## What was measured

The earlier selector offered no calculation on any of these [12 numerical
requests](diagnostic.json). This is a targeted failure set. It includes
two versions of the same threshold distinguished by equality. Do not
estimate deployment accuracy from it. The questions, eight-population
targets and their digest preceded model dispatch. Independent Python
and SQLite expressions agreed on all 96 answers. Every vector varies.
Other development probes exposed scope and wording failures, and
development received feedback on those failures and individual phrases
before the model runs. No new blind question or answer went to development.

* `aba2b2a` offered combinations of roles on seven requests and no
  calculation on five. All 12 replies proposed a missing fact. All
  were invalid. On the seven with choices the model used the word
  “none” in the missing-fact field. Zero valid plans, zero reads.
* `2537e60` made skipping explicit on the compositional route. It kept
  the earlier route on all other questions. Seven changed requests
  produced seven proposals. Six combined incompatible choices and the
  guard rejected them. One complete plan summed labour minutes on
  Completed operations at Pulley. Trino 484 returned exactly
  0, 0, 242, 99, 11, 10, 22 and 94. The eight reads are one successful
  answer. The [first diagnostic audit](diagnostic-audit.jsonl) records
  217 events, including the installation checks.
* `c0f0678` offered only complete calculations that passed typed
  assembly. It inspected at most 128 combinations and could display up
  to six distinct plans, with a choice to skip. Each of the seven
  supported requests had one checked option. The model chose it in
  every case. All seven passed Trino validation and matched both
  references on all eight populations. The [review evidence](review.json)
  records 7/12 (58.3%), 56/56 exact reads and 553 [audit events](review-audit.jsonl).
  With only one option plus skip, this does not establish that the model
  can discriminate between several valid-looking calculations.

These runs used one local Qwen3 4B Instruct 2507 Q4_K_M response per
distinct request with the same seed, output limit and request cap.
Unchanged requests reuse the exact previous response and are scored
again. Each changed request is a new development experiment. The
first preflight found two archived requests rejected as locations,
and stopped before any dispatch. The first run above includes the fix.
There were 26 distinct local calls across the three stages, 12 plus seven
plus seven. No retries, client data or hosted model charges were involved.

## Negative controls

Checks of the actual route found invalid alternatives that changed
the result on visible synthetic rows. Regression cases cover omitting
earliest-day ordering, losing paired alternatives, confusing “or”
with “and”, replacing a universal condition with existence, and
restricting the sum to the rows used to qualify the group. In the
last example the wrong interpretation gives 66,217 cents against
229,645. The corrected decision path blocked that choice and preserved
the valid one. Extra answer channels, an irrelevant survey purpose and
unreleased locations in both lower and title case were checked
separately. These controls are safety evidence only.

All three candidates replayed the same 18 native request identities
and decisions as the frozen comparison, including the calendar repeats.
The opt-in route did not activate there. Reuse that evidence without
dispatching another request. On the 33 earlier development positions
the final candidate also preserved all request hashes and decisions.
A separate set of 165 malformed variants had no accepted SQL or
credited missing fact.

Run `python -m pytest -q tests/test_op_diagnostic.py` from
`packages/engine` on the QA branch to check all 96 reference answers,
the request and decision digests, the typed calculations, scope checks,
both plans and the saved outcomes. The raw local replies remain private.

## Coverage before another comparison

The seven successes were earliest-day ties, the two distinct
station counts using inclusive and strict daily thresholds, distinct
batches by status and location, labour minutes, net adjustments, and
the number of dye houses over a threshold. On seed 4 the inclusive
threshold yields eight stations and the strict threshold yields none.

All five other requests still failed. They need a count of orders
with no visible operation, parent amounts summed once after detail
qualification, subtraction of two differently restricted signed sums,
a negative magnitude threshold with an exact marker exclusion, and
same-order events on both the request date and a later date. A menu
cannot recover an interpretation absent from the submitted options.

Keep this route opt-in. The next development work should represent
qualification and reporting populations separately, carry the parent
key and time anchors through grouping, and allow several related
predicates on the same entity. Verify the resulting plans against
counterexamples for duplicate parents, empty children, event ties,
credits and denied rows. Require new independently written requests
after freezing a new candidate. Retain the five-way end-to-end rule
and a second independent confirmation before any readiness claim.
