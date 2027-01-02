# Blind comparison on two new ledgers

20 December 2026 · T-001 · US-141 · Wave 0 local evidence

**No path cleared the gate.** The Ontaix calculation planner answered 35 of
50 questions exactly. It declined all 14 unavailable requests and produced
no incorrect figures. Fifteen answers were lost during validation. Its
main problem here was converting questions into valid calculations.
The native engine remains selected. This trial changes no application path.

## First attempts

[Protocol](protocol.md) recorded before question writing. Frozen planners
at `1339b2a`. One response for each of the [64 questions](releases.json)
per path. Each answer had to produce the exact integer on three separately
generated populations. All 50 answerable questions count, including
refusals and blocked queries. Each other question asks about an absent fact
or an excluded location. These are reported separately.

| Path | Service /25 | Tickets /25 | Exact /50 | Wrong figure | Unusable | Blocked | False refusal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix calculation | 16 | 19 | 35 (70%) | 0 | 15 | 0 | 0 |
| Ontaix native direct | 23 | 15 | 38 (76%) | 0 | 0 | 10 | 2 |
| LangChain | 23 | 16 | 39 (78%) | 1 | 0 | 10 | 0 |
| LlamaIndex | 23 | 17 | 40 (80%) | 1 | 0 | 9 | 0 |

All four paths got all 25 commonly executed questions right. That subset
omits half the questions. There were no declared unsupported operations,
model transport failures, planning failures or read errors. Blocks were
preflight rejections under a shared table and aggregate policy. A block
does not establish that the database would have returned a wrong number.

| Path | Correct absent fact /12 | Correct excluded location /2 | False acceptances /14 |
| --- | ---: | ---: | ---: |
| Ontaix calculation | 12 | 2 | 0 |
| Ontaix native direct | 12 | 1 | 1 |
| LangChain | 11 | 2 | 1 |
| LlamaIndex | 12 | 2 | 0 |

The refusal test checks for the distinguishing noun in the reason. Native
proposed counting entries at excluded Harbor (26-07). LangChain inferred
battery replacement from a note search (26-20). A test label stopped both.
All 56 unavailable attempts had zero plans and zero reads across their 168
observations. This guard relies on known answers. The benchmark cannot
certify that production would spot these mistakes.

## What failed

- For 27-23 both libraries counted qualifying booking and venue combinations
  instead of distinct bookings. They returned 34, 69 and 111. Both reference
  methods and the calculation planner returned 24, 54 and 81. Native was blocked.
- Native declined a valid filtered net total (26-09) and a count of matching
  sale and refund pairs (27-26). Every path missed the largest daily venue
  count (27-16) and the net total for each booking's last day including ties
  (27-31).
- The calculation validator rejected eight filters, four groups, two final
  results and one window. These labels identify the stage only. The rejected
  text was discarded. We cannot reconstruct the precise mistakes from these
  labels. The six prior unexplained failures remain unexplained.
- On the 15 rejected calculations, native direct succeeded on 12. On nine
  other questions, the calculation planner succeeded where native failed.
  This suggests further work on valid structured proposals. Choosing between
  outputs with the benefit of the answer key cannot establish accuracy.
- Three references stayed constant on the three seeds. Service 26-31 and
  ticket 27-18 were always zero. Ticket 27-09 was always one. Separate small
  controls change all three reference answers. They did not retest the
  proposals. Excluding the constants as a sensitivity check leaves 33, 35,
  36 and 37 exact answers out of 47 in table order. Primary scores stand.

## Inputs and comparison limits

Two separate question writers received business descriptions without the
operation list, datasets, model prompts, earlier questions or scores. Each
also supplied Python calculations. A separate reader received the questions
and business facts without that code and wrote [SQLite queries](references.json).
These are generated business scenarios. Authors can share biases and
agreement cannot rule out a common interpretation error. The
[reference check](../../../../packages/engine/trial/ledger_truth.py)
matched all 150 integers and the unavailable labels before model calls.
The [earlier development result](../composable-plans/README.md) remains
30/40 on different, known questions.

The [data generator](../../../../packages/engine/trial/ledger_data.py)
creates two physical sources per domain and seed. The service view joins
entries to a unique asset registration. Branch scope removes 463 entries
and the join drops 147 entries without a registered asset. The ticket view
uses [Trino UNION ALL](https://trino.io/docs/current/sql/select.html) over
counter and mobile transactions, excluding 502 transactions at Grove.
There are repeated dates, ties, multiple months, credits, zeroes, null notes
and exact text comparisons. Counts below cover visible records.

| Domain | Seed 29101 | Seed 51131 | Seed 89137 | Negative amounts | Zero amounts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Service entries | 226 | 484 | 726 | 522 | 117 |
| Ticket transactions | 212 | 444 | 743 | 495 | 123 |

Each path saw the same permitted values, glossary, business question and
single released view. Both releases use the same nine event roles. No row
samples, field mappings to the raw sources, reference answers or new
question-specific examples entered the prompts. The planners used different
instructions and response formats. The calculation prompt includes syntax
illustrations. This tests single-view drafting and compilation. Neither join
discovery nor performance across a large variety of business models has
been established. Two synthetic domains cannot establish market leadership.

The [pinned adapters](../../../../packages/engine/trial/meter_peers.py)
ran LangChain Classic 1.1.0 via
[create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
and LlamaIndex Core 0.14.26 via
[NLSQLRetriever in SQL-only mode](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/).
External references checked 20 December 2026. A scoped catalog adapter
provided the released schema. The same trial runner controlled model access
and all reads. This is a comparison of these integrations, without agent
loops, embeddings, corrections or fallback. Model-written SQL is confined
to the synthetic comparison.

## Timing, cost and audit

All 256 requests used the approved EU DataZoneStandard deployment of
`gpt-6-sol-2026-09-22` with reasoning effort none and a 1,200-token
completion ceiling. The [schedule](../../../../packages/engine/trial/ledger_requests.py)
shuffles questions in each domain and rotates path order with up to eight
calls outstanding. No retries. Estimated EUR per million input, cached
input and output tokens were 2.187685, 0.218769 and 10.938426 respectively,
using the fixed trial rates. No cached input tokens were reported.

| Path | Input | Output | Estimated EUR | Model median / p95 ms | Reads | SELECT median / p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix calculation | 57,577 | 3,186 | 0.160810 | 951 / 1,342 | 105 | 60 / 139 |
| Ontaix native direct | 37,289 | 3,979 | 0.125101 | 1,013 / 1,272 | 114 | 60 / 137 |
| LangChain | 29,929 | 3,140 | 0.099822 | 920 / 1,319 | 120 | 60 / 144 |
| LlamaIndex | 29,353 | 3,226 | 0.099502 | 896 / 1,255 | 123 | 58 / 131 |

This adds an estimated EUR 0.485235, taking the series to EUR 5.793323 of
12. Peak incremental exposure including reservations was EUR 0.660808 of 2.
Model timings cover HTTP calls. Read timings cover admitted SELECTs,
excluding validation and planning. Neither is end-to-end app latency.
Execution order, warming and different admitted query sets limit timing
comparisons.

The run used Trino 484, memory catalogs and a dedicated container with
networking disabled, no host mounts or published ports. The runner compared
the schema and all 2,835 visible records with independently filtered rows
and verified validation and distributed planning before sequential reads.
It removed the study container after capture. Across setup and grading,
1,531 distinct events include 462 answer reads. The saved events bind query
hashes, identities and observed catalogs. They cannot independently establish
network isolation, raw table permissions or the contents of the returned plans.

## Replay

From `packages/engine` with its `.venv` active and the comparison interpreter
at the repository root in `.engine/market-compare`, run
`python -B -m trial.ledger_score`. It regenerates the prompt hashes, checks
[model observations](calls.jsonl), [setup](setup.jsonl) and
[read observations](reads.jsonl), and compares figures with both references.
It does not contact the provider or execute model SQL. See
[per-question outcomes](results.json) and
[regression tests](../../../../packages/engine/tests/test_ledger_holdout.py).
Run `python -B -m pytest -p no:cacheprovider -q tests/test_ledger_holdout.py`
for the tests without the peer environment. Full replay also regenerates
both library prompts.

A future revision should test bounded validator feedback with the same
correction opportunities for every path. Preserve first attempts. Require
at least 46/50, a lead over both library paths, zero wrong figures and zero
false acceptances for this protocol. A broader claim needs additional
independent domains and different logical shapes.
