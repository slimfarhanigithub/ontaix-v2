# Recovering from a blocked event query

20 December 2026 in Paris. T-001, US-141.

**The ordinary second attempt recovered 28 of 56 blocked drafts. Adding
the ranking instruction recovered all 56.** Each correct answer had to
match all three original populations. On two additional populations
per domain each path repeated its own result for every draft. The
extra instruction cost about half a euro cent more across the 56 calls.

These were known failures spanning 28 distinct questions. They establish
a reason to run a fresh holdout. They cannot establish a production
success rate or the best product on the market. The original first-pass
scores, the [comparison with other libraries](../paired/market.md) and
the default native behavior are unchanged.

## Paired results

We started from every archived native control draft in four studies
that the catalog rejected for linking the event table to itself without
an approved relationship. The first call and the rejection were shared
within each pair. The control used the normal correction. Only the
candidate appended the same [ranking paragraph](../station-order/protocol.md)
to the second system message. Both received identical user text with
the question, draft and release feedback. Neither received sample rows,
expected values, scoring rules or worked examples. There was no third
attempt. The [protocol](protocol.md) was fixed before these calls.

| Study | Rejected first drafts | Correct ordinary | Correct with ranking | Blocked again, ordinary | False refusal, ordinary | Plan failed, ordinary | Wrong figure, ordinary |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Meters](../meter-order/README.md) | 21 | 10 | 21 | 10 | 1 | 0 | 0 |
| [Train stops](../station-order/README.md) | 8 | 4 | 8 | 2 | 2 | 0 | 0 |
| [Locker scans](../locker-definitions/README.md) | 15 | 9 | 15 | 2 | 2 | 1 | 1 |
| [Service visits](../service-catalogs/README.md) | 12 | 5 | 12 | 6 | 0 | 1 | 0 |
| **Total** | **56** | **28** | **56** | **20** | **5** | **2** | **1** |

Across the four studies the candidate gained 28 correct answers on the
original populations and lost none. The same 28 improved on the extra
populations. In all five false refusals the ordinary correction reported
a missing way to compare or select events for the same entity. Ranking
worked in each case. Neither path returned a wrong shape. No response
was unavailable. The 15 locker drafts include
ten with definitions and five without. All questions had answers. We
cannot estimate false acceptance of unsupported questions from this run.

Each path went first in 28 pairs. The ordinary correction gave 14 right
answers in each position. The candidate gave 28 in each. There were 46
distinct correction requests per path because some rejected proposals
repeated. Of ten requests repeated exactly twice, ordinary correctness
changed on seven and candidate correctness changed on none. Counting
only the first occurrence of each request gives 24 of 46 ordinary and
46 of 46 with ranking. These are descriptive checks on related cases.

## How a valid query missed every answer

Locker A04 asks how many lockers had a warning on the scan with the
highest identifier on **that locker's** latest day. Ordinary correction
67 took one maximum date over the entire table before grouping by locker.
It passed the catalog and both planning checks and returned a single
integer. The five results were 1, 0, 1, 0 and 1. The reference values
were 32, 42, 35, 5 and 41. The paired correction ordered each locker's
scans by date and identifier, both descending, and matched all five.

In the opposite order, ordinary correction 76 for the same question
compared the result of three-argument `max_by` with a scalar. Its third
argument requests a count and the result is an array, as described in
[Trino's aggregate reference](https://trino.io/docs/current/functions/aggregate.html).
Service correction 88 attempted to cast the service date to a bigint.
Both drafts failed Trino validation with `TYPE_MISMATCH` on all five
populations and neither executed. All 56 ranked corrections used
[ROW_NUMBER](https://trino.io/docs/current/functions/window.html) to
order rows within each entity. The control used it in 23 of 29
admitted proposals. Documentation checked on 20 December 2026.

## Cost and time

| Stage | Calls | HTTP median / max ms | Input / output tokens | Estimated EUR | Reads | SELECT median / max ms |
|---|---:|---:|---:|---:|---:|---:|
| Historical first call, shared | 56 | 1338 / 2886 | 27,943 / 7,300 | 0.140981 | 0 | — |
| Ordinary correction | 56 | 1228 / 1783 | 37,042 / 6,075 | 0.147487 | 145 | 47 / 368 |
| Correction with ranking | 56 | 1136 / 1930 | 41,018 / 5,732 | 0.152434 | 280 | 46 / 152 |

The 112 new requests all returned HTTP 200 without retries. They cost
an estimated EUR 0.299921 using the [trial rates](../meter-order/README.md#time-and-usage).
No input tokens were cached. The shared calls were already counted in
their original trials. Median provider time fell while maximum time
rose. SELECT times cover only admitted reads, with different mixes
of queries. They exclude the separate validation and distributed plan.
These timings cannot establish end-to-end speed. No competing library
received a second attempt in this study.

## Checks and replay

We used the existing France Central DataZoneStandard deployment of
gpt-6-sol 2026-09-22. The [request log](events.jsonl) records parsed
responses and hashes. Those cannot independently prove provider routing.
The replay verifies the exact original native request against its own
archive, supplies the recorded response through the two-attempt adapter
and checks that planning can happen only after the second proposal.
Both paths used the same opt-in scalar check.

We rebuilt all twelve original populations and added eight more. Seeds
18371 and 31607 use 13 and 127 base entities in each domain, with
shuffled identifiers, ties, zero and repeated amounts and outcomes
absent from some groups. The service data include two registered units
without visits and visits for five unregistered identifiers on each
new population. The new populations share a pattern across domains.
These are stress tests on the same questions. The Python and SQLite
calculations agreed on every population.

Trino 484 ran on an isolated coordinator without an external network,
published port or host mount. The setup identity installed synthetic
tables and views. The native read-only identity checked the physical
fields and all 9,679 rows twice. The [setup log](setup.jsonl) accounts
for 302 events. The [observations](observed.jsonl) account for another
1,510, comprising 225 fixture checks, ten failed validations and 425
sequences of validation, distributed planning and execution. All 1,812
event identifiers were distinct. Verification checks repeated catalog
inputs too, including both scans in the wrong locker query.

From `packages/engine` in the locked development environment, run

```text
python -m pytest -q tests/test_event_correction.py
python -m trial.correction_score
```

These checks reconstruct the requests and independently score recorded
outputs without a model call or executing saved queries. The frozen
decision rule allows a fresh holdout. Include cases where the right
answer requires several events per entity and cases with missing facts
before considering any broader use.
