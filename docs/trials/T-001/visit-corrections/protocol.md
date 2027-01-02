# Can an ordinary correction recover a rejected event choice?

T-001, US-141. 20 December 2026 in Paris. This is a paired diagnostic
on known failures. No correction has been requested yet. It does not
replace a first-attempt score.

## Choose cases before corrections

Take every native control response whose proposed statement failed
the release check for an unapproved link from an event table to itself.
Use both original orders, the [meters](../meter-order/README.md),
[stops](../station-order/README.md), both [locker](../locker-definitions/README.md)
catalogs and [service](../service-catalogs/README.md) catalogs. The
expected counts from the sealed archives are 21, 8, 15 and 12. Do not
retry prior refusals. Do not use reference values to select cases.

Recreate the native first request and check its hash against the saved
one. Supply the original parsed synthetic draft to the actual adapter.
Require rejection before any planner call. Capture the ordinary second
request with the proposed SQL and current catalog feedback. Run this as
the control. On the other path append only the [ranking paragraph](../station-order/protocol.md)
to the second system message. Require an identical second user message.
Alternate which path runs first across the 56 pairs. Do not insert
answers, scoring labels, rows, or examples. Retain the opt-in aggregate
check on both paths. No third attempt.

## Execution

Use the approved EU deployment and [token rates](../meter-order/README.md#time-and-usage).
Reserve at most 5,000 uncached input tokens and 1,200 output tokens per
request, 112 requests and a separate EUR 2.70 estimated ceiling. No
automatic retries. Stop for a provider failure.

Generate the three original primary populations for each domain and two
additional stress populations with seeds 18371 and 31607 per domain.
Use 13 and 127 base entities. Mix ties, single dates, missing outcomes,
repeated amounts and zero amounts. Include unregistered visits and units
without visits in the service case. Check physical rows and types in
isolated Trino 484, verify Python and SQLite agree and withhold statements
that fail release or planning checks. Match every query and input catalog
to its audit event. Require the exact numeric scalar across all three
primary populations and report both extra populations separately.

## Decision rule

Count both gains and losses by first response. For continued evaluation
require at least five additional correct primary responses, no lost
correct primary or stress answers, no new wrong figures or wrong shapes,
no increase in false refusals and no domain with a lower score. Report
outages and rejections separately. Compare the second provider calls
and SELECT times, including token costs. Account for the original calls
separately. This test does not compare the cost of a new second attempt
against a competitor's first answer. A positive result authorizes only
a new holdout. These failures are related and the original questions
were already known. No product behavior changes in this trial.
