# Selecting one reading per meter on a tied date

20 December 2026, Paris. T-001, US-141. This [first-attempt test](protocol.md)
found a repeatable weakness in the native draft. When a question required
a particular reading, native repeatedly linked one reading
to another. Six rejected drafts used an explicit join and 15 used
correlated subqueries without a join. The release approves no such link.
The safety check was right to block it. **Keep the check.** Test an
explicit instruction to rank the rows on a fresh set of questions.
All 45 successful ordered peer drafts used `ROW_NUMBER`. Only one
of 24 native ordered drafts used it.

## Exact results

The unit is one first response. Two passes cover the same 16 answerable
and four unsupported questions. A response earns credit only if it returns
one exact integer on **all three** populations or names the missing fact
without a draft on an unsupported question. No correction turns.

| Path | Choose then filter | Filter then choose | No ordering | Supported total | Correct refusals |
|---|---:|---:|---:|---:|---:|
| Native with opt-in scalar check | 2/16 | 0/8 | 8/8 | 10/32 | 8/8 |
| LangChain Classic | 14/16 | 8/8 | 8/8 | 30/32 | 8/8 |
| LlamaIndex | 15/16 | 8/8 | 8/8 | 31/32 | 8/8 |

- Native got A03 and A13 to A16 right in both orders. Of the 22
  misses, 21 involved an unapproved relationship to the same table.
  A07 in reverse order multiplied a date by one in a `MAX_BY` call
  and omitted the ID tie-breaker. Trino rejected the date arithmetic
  on every population. No other plan failed.
- LangChain missed A06 twice. Both replies were refusals in plain
  English. The existing parser treats the substring SELECT in
  “selections” as evidence of mixed SQL. Both therefore reached the
  scope check as text and stopped there. Preserve those two scope
  rejections in the archive and count them as two lost answers either way.
  LlamaIndex refused A06 on the reverse pass. All other supported peer
  responses matched.
- Of 32 paired supported opportunities LangChain gained 20 against
  native and lost none. LlamaIndex gained 21 against native and one
  against LangChain and lost none. Both peers missed the same reverse A06.
  No wrong numbers or wrong shapes among 213 executed queries. Zero
  unsupported SQL proposals or reads. Every refusal on the missing tax,
  technician, consumption and district questions identified the right fact.

The three populations check each response against different data.
There are only 16 distinct supported questions. This is a narrow result on event
selection. It neither replaces earlier scores nor ranks complete products.

## Time and usage

| Path | HTTP median / slowest ms | Input / output tokens | Estimated EUR | Trino reads | Read median / slowest ms |
|---|---:|---:|---:|---:|---:|
| Native | 1292 / 2886 | 18,648 / 3,660 | 0.080831 | 30 | 69 / 203 |
| LangChain Classic | 1044 / 1366 | 14,048 / 2,074 | 0.053419 | 90 | 99 / 242 |
| LlamaIndex | 994 / 1518 | 13,688 / 2,304 | 0.055147 | 93 | 97 / 167 |

All 120 EU requests returned HTTP 200 on the same DataZoneStandard
deployment of gpt-6-sol 2026-09-22. No cached input. The estimate is
EUR 0.189397 at EUR 2.187685 per million uncached input tokens and
10.938426 per million output tokens. The separate ceiling was EUR 3.
HTTP covers request through response, excluding template work, checks
and SQL. Read times include the SELECT's own planning and exclude the two separate
EXPLAIN checks. Native reached fewer and simpler
reads, so comparing those medians as overall speed would mislead.

## Controls and reproduction

An independent author supplied the [questions](questions.json) and
[rules](rules.json). The combined digest was frozen before we received
the questions. The first request order rotates, the second reverses
the full list. Each adapter saw the same synthetic schema, state mapping
and user task. Each path retained
its own drafting instructions, output format and checks.
No rows, reference rules, answer hints, repair history or embeddings were sent.

LangChain Classic 1.1.0 uses [create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
with schema-only table information and local stop handling. LlamaIndex
Core 0.14.26 uses [NLSQLRetriever](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
in SQL-only mode. The framework processes had no model credentials,
execution client or embedding service. Native used the actual factory
with one attempt and the existing scalar option. For each native call
we captured the real template first, then replayed the parsed proposal
against the identical prompt through the factory and guarded planner.
All prompts were sealed before the first live request.

Trino 484 had only the memory connector configured, no external network,
published port or host mount. A setup identity installed the view. A
read-only identity checked the physical types and every row and ran
eligible queries. All three populations had 83 meters. Their 465, 478
and 500 readings included 12, 10 and 6 singleton meters respectively.
All other meters have ties on their earliest and latest days.
The 669 recorded events include 27 setup and verification statements,
213 validations with distributed plans and reads, and three failed
validations. The preliminary fixture check was separate.

[Trino](https://trino.io/docs/current/functions/window.html) assigns
row numbers by the window order. Independent Python grouping and a
separate transcription using [SQLite windows](https://www.sqlite.org/windowfunctions.html)
agreed on all 48 answers. Reversing date order changed all 36 ordered
answers. Reversing just the ID changed 35. A07 still returned 28 on
seed 35117, but differed on the other two. Checking only one population
could reward the wrong tie-breaker.

Run from `packages/engine` with the trial dependencies installed.

```text
python -m pytest -q tests/test_meter_order.py
python -m trial.meter_score
python -m trial.meter_requests
```

The first two use the sealed [model events](events.jsonl) and
[local observations](observed.jsonl). The third requires the existing
market comparison environment and reproduces all 120 request hashes
offline. The raw deployment credentials and full provider responses
are excluded. The original parcel, retry and engine trials are unchanged.
