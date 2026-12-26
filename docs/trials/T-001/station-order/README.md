# Selecting stops with a single-table window

20 December 2026, Paris. T-001, US-141. This follows the
[meter comparison](../meter-order/README.md). We added one paragraph
to the native system prompt inside the trial. It asks for one row per
entity, all requested sort directions and a distinction between eligible
events and properties tested on the chosen row. The [exact text and test
rule](protocol.md) were frozen before receipt of the questions.

**Keep testing the paragraph separately.** It raised native's exact
answers from 6 to 13 of 20 on this release. The other two paths still
answered more questions overall. The trial leaves product behavior,
the opt-in scalar validator and the approved-relationship check unchanged.

## What changed

One answer must match all three populations. Each pass covers ten
answerable questions and two missing facts. Results count responses
across both passes. These are repeated questions.

| Path | Choose then test | Restrict then choose | No ranking | Total supported | Missing fact named |
|---|---:|---:|---:|---:|---:|
| Unchanged native | 3/8 | 0/4 | 3/8 | 6/20 | 4/4 |
| Native with ranking instruction | 8/8 | 2/4 | 3/8 | 13/20 | 4/4 |
| LangChain Classic | 6/8 | 3/4 | 6/8 | 15/20 | 4/4 |
| LlamaIndex | 7/8 | 3/4 | 6/8 | 16/20 | 4/4 |

- On the six ordered questions, native went from 2 to 5 correct in the
  forward pass and 1 to 5 in reverse. The candidate gained A03, A08
  and A10 twice each, plus A06 in reverse. It lost no correct answer,
  control or named refusal. This meets the predeclared rule for more
  testing. All ten successful ranking answers used `ROW_NUMBER`.
- Against LangChain the candidate gained two A03 responses and lost both
  A02 responses, forward A05 and reverse A07. Against LlamaIndex it
  gained forward A06 and lost the same four. LlamaIndex gained both
  A03 responses and lost forward A06 against LangChain.
- Eight drafts from unchanged native contained unapproved links back
  to the same table. LlamaIndex did so on forward A06. The guard
  stopped all nine drafts before planning. Other supported misses were refusals, six
  unchanged native, seven candidate, five LangChain and three LlamaIndex.
  All 150 executed reads returned one correct integer. No wrong numbers,
  wrong shapes or planner failures.
- No unsupported proposal reached planning. All 16 unsupported responses
  identified minutes of delay or drivers as missing. Four driver replies
  also treated location as missing, even though the author intended Depot
  for West. These were the candidate forward, LangChain reverse and both
  LlamaIndex replies. The refusal score measures identification of the
  missing fact. It does not check every explanation for accuracy.

## Why the remaining misses matter

The author meant East and West to be depot values. No sample values were
shown. Both native variants declined A02 twice and A07 on the reverse
pass. It is reasonable to ask what East means in a new catalog. The two
libraries used Depot and matched the references. Future tests should
vary explicit business definitions and ambiguous wording independently.

A05 names the latest late stop. Both candidate responses treated “that
day” as an unspecified date. A09 asks whether first and last stops
were on different dates. Every path refused in both passes. Comparing
the minimum and maximum dates per train suffices for the author's
meaning, even without ordering tied stops. Preserve those eight misses.
These are good controls for a future change that might overuse ranking.

## Time and cost

| Path | HTTP median / slowest ms | Input / output tokens | Estimated EUR | Trino reads | Read median / slowest ms |
|---|---:|---:|---:|---:|---:|
| Unchanged native | 1128 / 1952 | 11,222 / 1,636 | 0.042445 | 18 | 124 / 318 |
| Native with ranking instruction | 959 / 1228 | 12,926 / 1,358 | 0.043132 | 39 | 113 / 167 |
| LangChain Classic | 904 / 1281 | 8,462 / 1,103 | 0.030577 | 45 | 113 / 233 |
| LlamaIndex | 933 / 1387 | 8,246 / 1,164 | 0.030772 | 48 | 107 / 247 |

All 96 EU requests returned HTTP 200 without retries. The estimate
was EUR 0.146927 with zero cached tokens and the same documented
[meter rates](../meter-order/README.md#time-and-usage). The candidate
used more input and less output than unchanged native. Its median HTTP
time was lower on this run. HTTP excludes rendering and SQL. Read timing
includes internal planning of the SELECT and excludes both separate
EXPLAIN checks. Different queries reached execution. This short run
cannot determine production latency or overall market position.

## Verification

We used the same approved DataZoneStandard deployment of gpt-6-sol
2026-09-22, a single attempt and isolated SQL-only adapters. Four paths
shared the schema text, state dictionary, task and scalar instruction.
The two native paths used the same factory and opt-in scalar check.
Only the trial adapter added the paragraph. LangChain Classic 1.1.0 and
LlamaIndex Core 0.14.26 retained their [own drafting instructions and
output handling](../meter-order/README.md#controls-and-reproduction).
The order rotates and reverses. No reference, sample row or study ID
entered a provider request.

The [questions](questions.json) and [reference instructions](rules.json)
reconstruct the author's sealed 2,633 bytes. Python grouped individual
stops. Independent SQLite calculations used window partitions,
distinct dates and aggregates. Both agreed on all 30 answers. Inverting
date order changed all 18 ordered reference answers. Inverting just ID
order left A01 and A06 unchanged on seed 67211. Both changed on the
other two populations. This diagnostic leaves the scored rows untouched.

The isolated Trino 484 view held 422, 418 and 437 rows in turn, with
79 trains per population. We checked all six physical fields and every
value on each load. The [477 statement events](observed.jsonl) cover
27 setup and verification statements and 150 validation, distributed
plan and read sequences. Only the setup identity could install a view.
The query identity had read-only access. The temporary environment
had no published port, host mount or external network.

Run from `packages/engine` with the trial dependencies installed.

```text
python -m pytest -q tests/test_meter_order.py tests/test_station_order.py
python -m trial.station_score
python -m trial.station_order
```

The first two replay local evidence. The last requires the isolated
market comparison environment to reproduce the 96 [request hashes](events.jsonl).
No command above calls a provider. Original measurement archives are unchanged.
