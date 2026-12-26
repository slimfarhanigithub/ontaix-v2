# Selecting scans and interpreting business definitions

20 December 2026, Paris. T-001, US-141.

**The ranking instruction helped on a second independent domain.**
Across two passes it raised native from 19 to 24 exact responses out
of 24 on the plain catalog and from 14 to 24 with definitions.
No previously correct response was lost. On both catalogs it returned
more correct figures than either SQL library in this test. Both libraries
had lower median provider latency and token cost.

This was a small test of event selection on one table. There were only
12 distinct supported questions, including three pairs with equivalent
answers. The earlier [train comparison](../station-order/README.md)
had different results. Both libraries beat the candidate overall there.
Keep the candidate separate until a broader regression test covers
multiple tables, ordinary dates, text and rates. Do not combine passes,
paraphrases or populations into an estimate of market performance.

## What we compared

The [protocol](protocol.md) fixes the study before receipt of the
questions and reference instructions. A separate author supplied a
synthetic business glossary defining calendar order and two facilities.
Those descriptions changed together, so we cannot isolate their effects.
This tests an idea recommended in [Databricks' guidance on column descriptions](https://docs.databricks.com/aws/en/genie-agents/best-practices)
and [Snowflake's description of semantic views](https://docs.snowflake.com/en/user-guide/views-semantic/overview),
checked on 20 December. We did not run either managed product.

The four paths used the same release text and question within a condition.
All retained their [previous adapters and checks](../station-order/README.md#verification).
Only the native candidate received the unchanged [ranking paragraph](../station-order/protocol.md).
Both native paths used the opt-in scalar validator. There were no sample
rows, owner reference rules, examples of SQL, repair turns or embeddings.
The concept description grants no additional access. Each answer had to
return one exact integer across the three primary populations. The protocol anticipated
filtering the chosen row for A01 through A04. In the received questions
A01 and A02 sum the chosen rows without another filter. Only A03 and A04
test the chosen row's result. We kept all four in the ordered group. A05 and A06 restrict eligibility before selection.

## Results from the first attempts

| Path | Ordered /12 | Dates /4 | Facility /8 | Exact /24 | Missing fact /4 |
|---|---:|---:|---:|---:|---:|
| Native | 7 | 4 | 8 | 19 | 4 |
| Native with ranking | 12 | 4 | 8 | 24 | 4 |
| LangChain Classic | 11 | 4 | 8 | 23 | 4 |
| LlamaIndex | 11 | 4 | 8 | 23 | 4 |
| Native plus glossary | 2 | 4 | 8 | 14 | 4 |
| Native with ranking plus glossary | 12 | 4 | 8 | 24 | 4 |
| LangChain Classic plus glossary | 10 | 4 | 8 | 22 | 4 |
| LlamaIndex plus glossary | 11 | 4 | 8 | 23 | 4 |

The unchanged native path lost five of its plain-catalog answers when the
glossary was present. A02 changed on the forward pass and A03 and A04
on both. LangChain lost forward A03. Neither other path changed a
verdict. Every path already answered both location pairs and both date
phrasings correctly. There was no room to improve those results. The
glossary did not meet the criterion for gains. These new questions do
not revise the earlier eight refusals on train question A09.

The ranking instruction recovered every native miss in each condition.
Every supported miss across the four paths was a blocked draft with
an unapproved link back to the same table. Both libraries lost reverse
A03 in both conditions. LangChain also missed forward A03 with the
glossary. No incorrect numbers, incorrect shapes, false refusals or
planner failures were observed. No unsupported SQL was proposed, planned
or read. All 32 refusals identified the missing technician or elapsed
time. Review found no extra claim that a released fact was unavailable.
The guard knew which IDs to withhold, so zero unsupported reads cannot
establish production behavior.

## Provider and read times

| Path | HTTP median / maximum ms | Input / output tokens | Estimated EUR | Reads | Read median / maximum ms |
|---|---:|---:|---:|---:|---:|
| Native | 1074 / 1710 | 12,992 / 2,042 | 0.050759 | 57 | 94 / 219 |
| Native with ranking | 1004 / 1302 | 14,980 / 1,850 | 0.053008 | 72 | 98 / 215 |
| LangChain Classic | 834 / 1471 | 9,772 / 1,428 | 0.036998 | 69 | 102 / 263 |
| LlamaIndex | 833 / 1291 | 9,520 / 1,343 | 0.035517 | 69 | 99 / 257 |
| Native plus glossary | 1032 / 1403 | 14,308 / 2,273 | 0.056164 | 42 | 94 / 171 |
| Native with ranking plus glossary | 1043 / 1435 | 16,296 / 1,884 | 0.056259 | 72 | 105 / 228 |
| LangChain Classic plus glossary | 899 / 1408 | 11,088 / 1,510 | 0.040774 | 66 | 105 / 186 |
| LlamaIndex plus glossary | 840 / 1246 | 10,836 / 1,396 | 0.038976 | 69 | 109 / 211 |

The 224 EU calls used gpt-6-sol 2026-09-22 on DataZoneStandard and
all returned HTTP 200 without retries. The estimate is EUR 0.368454
using the [same token rates](../meter-order/README.md#time-and-usage).
No input tokens were cached. HTTP excludes template generation and SQL.
Read time includes the SELECT's internal planning and excludes both
separate EXPLAIN checks. Different queries reached execution.
The table covers primary populations only.

## Verification and extra checks

The [questions and glossary](questions.json) and [answer instructions](rules.json)
reconstruct the independent author's sealed packet. The primary Trino
484 populations had 558, 563 and 580 scans across 101 lockers each.
We verified all six fields and every row on each load. Two separate
reference calculations, Python selection and SQLite windows, agreed on
all 36 primary figures. Reversing the ID order changed all 18 ordered
results. Reversing date order changed 17. A03 on seed 18047 still
returned 27, so checking one population could have credited a mistake.

All three primary populations happen to have 84 lockers on multiple days.
After seeing that constant, we recorded a [separate diagnostic](diagnostic.md).
Two further populations of 37 and 286 scans had 4 and 43 such lockers.
Both references agreed on their 24 figures. All 172 admitted proposals
matched on both additional populations. The diagnostic used no more
model calls and leaves all primary scores untouched.

The isolated Trino coordinator used a single memory catalog, no host
mount, published port or external network. Setup validated and installed the
view. Metadata checks, row comparisons and proposed queries used a
read-only identity. The
[2,625 recorded events](observed.jsonl) cover 45 setup and verification
statements plus 860 validations, 860 distributed plans and 860 reads.
The preliminary fixture check was separate. The original archives
remain unchanged.

Run offline from `packages/engine` with the trial dependencies installed.

```text
python -m pytest -q tests/test_locker_trial.py
python -m trial.locker_score
python -m trial.locker_trial
```

The last command also requires the isolated market comparison environment.
It reproduces every [request digest](events.jsonl), including both orders,
using LangChain Classic 1.1.0 and LlamaIndex Core 0.14.26.
