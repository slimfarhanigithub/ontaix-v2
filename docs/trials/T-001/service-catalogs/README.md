# Selecting visits across two catalogs

20 December 2026 in Paris. T-001, US-141.

**The ranking instruction brought native level with both libraries on
these questions.** The current native prompt gave 14 correct answers in
28 attempts. Adding the same paragraph as in the
[train](../station-order/README.md) and [locker](../locker-definitions/README.md)
studies raised this to 28. LangChain Classic and LlamaIndex also reached
28 at lower median provider times and estimated costs. There were 14
distinct supported questions. We repeated them in reverse order.

## First attempts

| Path | Ordered /16 | Other /12 | Exact /28 | Blocked | False refusal | Missing fact /4 |
|---|---:|---:|---:|---:|---:|---:|
| Native control | 2 | 12 | 14 | 12 | 2 | 4 |
| Native with ranking | 16 | 12 | 28 | 0 | 0 | 4 |
| LangChain Classic | 16 | 12 | 28 | 0 | 0 | 4 |
| LlamaIndex | 16 | 12 | 28 | 0 | 0 | 4 |

In each pass the candidate gained seven ordered answers and lost none.
The control answered A07 on the first pass and A04 on the return pass.
In twelve other attempts it used correlated subqueries to link visits
to other visits without an approved relationship.
The release check blocked those before planning. It declined A03 twice,
citing insufficient ordering information despite the explicit service day
and visit ID tie-break. All 50 admitted ordered attempts used
[ROW_NUMBER](https://trino.io/docs/current/functions/window.html) to assign
positions by the requested order within a unit.

All paths answered the distinct-day, ordinary aggregate and absent-visit
questions correctly in both passes. No executed statement yielded a wrong
shape or figure. No plan failed. All 16 unsupported replies identified
the absent technician or duration without claiming another released fact
was missing. None proposed SQL. The harness also knew which requests to
withhold, so zero unauthorized reads here cannot establish production
behavior.

The paragraph met the [frozen rule](protocol.md) for further evaluation.
It remains experimental. It should face independent text and rate
questions and the normal multi-attempt drafting loop before any default
change. The [wider comparison](../paired/market.md) retains the original
scores. A tie on this narrow release does not establish market leadership.

## What was measured

An independent author supplied sixteen questions and rules as a sealed
3,512-byte packet. The protocol records its hash before disclosure. The
[questions](questions.json) and [rules](rules.json) reconstruct that
packet. A separate author saw the questions alone and transcribed them
into SQLite. That calculation uses windows over a left join from units.
The Python calculation groups visits by registered unit and applies the
author's instructions. They agreed on all 42 reference figures.

| Seed | Registered units | No visits | Visits | Visits to unregistered units | Linked visits |
|---|---:|---:|---:|---:|---:|
| 21089 | 61 | 8 | 300 | 39 | 261 |
| 36217 | 108 | 14 | 574 | 85 | 489 |
| 67343 | 149 | 18 | 778 | 84 | 694 |

We checked every source column and row after installation and again before
the scored reads. A correct answer had to return one integer with the
expected value on all three populations. For example, A01 and A02 both
count Coast units with a latest Failed visit. Choosing the lowest visit ID
on the last day gave 8, 14 and 22. Choosing the highest gave 11, 19 and 26.

Inverting ID order changed all 24 ordered reference values. Inverting day
order changed 23. A03 on seed 21089 stayed at eight. Removing the region
filter changed all 42 figures. In a separate check we treated every
unregistered unit ID with visits as registered in the requested region.
Five figures were unchanged. A01 on seed 21089 and A14 on seed 36217
coincided. All three A13 figures necessarily stayed the same because each
newly included unit already had a visit. These checks measure test
sensitivity and leave the primary scores intact.

## Time and cost

| Path | HTTP median / max ms | Input / output tokens | Estimated EUR | Reads | SELECT median / max ms |
|---|---:|---:|---:|---:|---:|
| Native control | 1037 / 1553 | 17,036 / 2,928 | 0.069297 | 42 | 68 / 210 |
| Native with ranking | 1111 / 1478 | 19,308 / 2,863 | 0.073557 | 84 | 70 / 276 |
| LangChain Classic | 1048 / 2939 | 13,356 / 2,617 | 0.057845 | 84 | 75 / 449 |
| LlamaIndex | 1092 / 1436 | 13,068 / 2,598 | 0.057007 | 84 | 74 / 335 |

All 128 requests returned HTTP 200 without retries. The estimate was
EUR 0.257705 before rounding individual rows, at the
[meter rates](../meter-order/README.md#time-and-usage). No input tokens
were cached. Provider time excludes template preparation, planning and
reads. SELECT time includes internal planning and excludes both separate
EXPLAIN checks. Different queries reached execution. This short serial
run cannot determine end-to-end production latency.

## Controls and reproduction

Trino supports [many catalogs with the same connector](https://trino.io/docs/current/overview/concepts.html).
We used Trino 484, two [memory catalogs](https://trino.io/docs/current/connector/memory.html)
on one isolated coordinator, no external network, no published port
and no host mount. This tests query federation across catalogs.
Independent database services, connector pushdown and production source
limits require separate measurements. [Looker's documentation](https://docs.cloud.google.com/looker/docs/conversational-analytics-overview)
also distinguishes a single Explore from a data agent using several
Explores. That is a product capability, not a measured result here.
Sources checked on 20 December 2026.

The existing EU deployment was checked in France Central with
DataZoneStandard and gpt-6-sol 2026-09-22. No row, scoring rule or
example answer entered a model request. The four paths shared the
catalog, relationship, question and scalar instruction. Both native
paths used the opt-in aggregate check. Only the candidate received the
unchanged ranking paragraph. LangChain Classic 1.1.0 and LlamaIndex Core
0.14.26 used the [same isolated adapters](../meter-order/README.md#controls-and-reproduction).
The [recorded attempts](events.jsonl) include request hashes and parsed
proposals. Those records alone cannot verify provider routing.

Only setup installed the generated tables and views. The native read-only
identity verified the contents and submitted the admitted proposals.
The [101 installation events](setup.jsonl) include three independent
join counts. The [936 later events](observed.jsonl) include 54 setup and
data checks and 294 sequences of validation, distributed planning and
execution. All 294 scored reads recorded both assets and memory as inputs.
No event ID repeated.

From `packages/engine` run the following in the locked development
environment. The final command also needs the separate market environment.
It reproduces all 128 request digests. None of these commands contacts a
model or executes saved SQL against a source.

```text
python -m pytest -q tests/test_service_catalogs.py
python -m trial.service_score
python -m trial.service_catalogs
```
