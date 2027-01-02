# One offline comparison path for SQL and structured plans

21 December 2026 in Paris. This is a development check of installed
framework handlers and preserved answers. **No fresh questions reached
a model.** The [blind comparison](../integer-holdout/README.md) remains
a tie at 25/27. The default engine and ordinary Ask path are unchanged.

## Comparison conditions

The new [adapter](../../../../packages/engine/trial/candidate_adapter.py)
accepts a completed response from the existing three-domain protocol.
Native JSON and the output of each installed framework parser must agree
with the underlying response format. The adapter checks for a complete
envelope, conflicting fields and hidden answers in refusals. A numeric
refusal counts as an attempt in this bank. Reasons here never need
digits. A refusal with a legitimate numeric identifier could be rejected
by this rule in a different bank.

After format validation the same proposal passes through the opt-in
native compiler on all paths. The shared path includes
[rate arithmetic](../weighted-rates/README.md), [ranking](../group-ranking/README.md),
rolling windows and [label checks](../scoped-labels/README.md).
The guard records the SQL in memory. It grants no source access.
Accepted answers retain the normalized proposal and final SQL separately.
Rejected content leaves a classification, an attempt flag and a digest.
These checks do not prove a query answers the intended question.

The offline exercise used LangChain Classic 1.1.0
[create_sql_query_chain](https://reference.langchain.com/python/langchain-classic/chains/sql_database/query/create_sql_query_chain)
and LlamaIndex Core 0.14.26
[NLSQLRetriever with SQL only](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/).
Both used their installed request and reply handlers. The common inputs
included the question, scoped catalog, glossary, calculation rules
and optional plans. Framework-specific instructions and formatting
remain. LangChain's [stop handling](https://raw.githubusercontent.com/langchain-ai/langchain/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
can remove a trailing answer. The untrimmed text also has to pass.
We generated all 102 request bodies and verified repeat stability.
The largest was 8,157 bytes. The local responder supplied fixed strings.
No tools, embeddings, provider credentials or model calls were used.

### Results by transport

Each transport received 106 scripted replies with the same intended
meaning. They included SQL aliases, both ranking operations, arithmetic,
rolling windows, omissions, invalid values, duplicate fields, conflicting
answers and truncated JSON. All matched on outcome, refusal and final
SQL. This is a format test. Some replies deliberately have no connection
to the question used to obtain the template.

| Handler | SQL | Clean refusal | Blocked | Invalid |
| --- | ---: | ---: | ---: | ---: |
| Native | 48 | 3 | 34 | 21 |
| LangChain | 48 | 3 | 34 | 21 |
| LlamaIndex | 48 | 3 | 34 | 21 |

We also reconstructed 96 retained responses from the previous comparison.
These are normalized proposals and refusals. The original wire content
cannot be reconstructed. Six discarded responses were left discarded.
Six prechecks in that bank made no provider call. The [measured summary](preflight.json)
covers all 318 scripted messages plus 96 retained messages.

| Handler | Unchanged SQL | Rate changes | Refusals |
| --- | ---: | ---: | ---: |
| Native | 24 | 4 | 4 |
| LangChain | 23 | 5 | 4 |
| LlamaIndex | 23 | 5 | 4 |

For all 84 retained numerical statements, the adapter's output agreed
exactly with applying the rate corrections to the prior final SQL.
The counts include the nine stability repeats across the three paths.

## Transfer across populations

We kept every originally eligible question in the denominator, including
the two abstentions per path. There was no second chance to draft.
First attempts, repeated opportunities and earlier versions of changed
SQL were recorded separately. An answer must be correct across all six
populations of the domain. No missing draft was replaced by a scripted plan.

The [new synthetic inputs](../../../../packages/engine/trial/candidate_inputs.py)
were authored without consulting questions or references. The 18
populations span empty and sparse views, signed adjustments, ties, date
gaps, leap days, dense or skewed activity, Unicode and multiline notes,
hidden rows and parent relationships. Visible detail counts range from
zero to 397. Python and SQLite agreed on all 162 numerical reference
cells. The other 18 populations reuse the earlier ranking controls.
For question 03 in each domain we required both exact
ranking references because the earlier SQLite comparison overflowed
on two previously documented inputs. All other references had to agree.
The [input digest](../../../../packages/engine/trial/candidate_study.py)
binds both sets of rows, installation commands, SQL and exact answers.

The new inputs produced **504 correct reads in 504 attempts** for
the compiled statements. The previous ranking inputs produced the
same count. These totals include repeats. The earlier versions of
14 changed statements gave another 168 correct paired reads across
the two banks. No newly corrected mistakes on these inputs. The
[previous threshold controls](../weighted-rates/README.md) remain
the evidence for 17 measured rate errors.

| Inputs | Handler | All six correct / eligible | No retained SQL | Median / p95 read time |
| --- | --- | ---: | --- | ---: |
| Fresh | Native | 25/27 | 39-03, 40-03 | 71 / 170 ms |
| Fresh | LangChain | 25/27 | 39-02, 39-03 | 65 / 175 ms |
| Fresh | LlamaIndex | 25/27 | 39-02, 39-03 | 66 / 161 ms |
| Ranking | Native | 25/27 | 39-03, 40-03 | 49 / 103 ms |
| Ranking | LangChain | 25/27 | 39-02, 39-03 | 44 / 92 ms |
| Ranking | LlamaIndex | 25/27 | 39-02, 39-03 | 44 / 109 ms |

The table shows 150 first-attempt reads per row. Times exclude setup,
model calls and planning. Each path also had three retained repeats
per bank. All 108 repeated cells matched the first results. These are
the same question and draft pairs on additional rows. The question
count has not increased. There was no new opportunity to measure
false acceptance on unavailable questions. The earlier comparison
had zero across all three paths.

All 1,176 reads had validation and distributed planning before execution,
with zero incorrect figures, nulls, invalid cells, planner or read errors.
Median read time was 58 ms and p95 was 154 ms. We audited 4,105 unique
events on isolated Trino 484, checked authorized metadata and rows on
every installation, and stopped that coordinator. See the
[archive](controls.jsonl) and [full per-cell results](transfer.json).
Latency comparisons describe these queries and this run only.

## Cost and readiness

The [cost replay](../../../../packages/engine/trial/candidate_budget.py)
uses archived token counts and the fixed trial rates. The estimates do not
authorize new spending. The series estimate remains
EUR 10.843443620150 of EUR 12. Preserving EUR 0.85 for confirmation
leaves EUR 0.306556379850. No new spend was incurred.

The earlier 93 first calls cost an estimated EUR 0.508824926512.
With repeats, the full estimate was EUR 0.542517909253. Peak exposure
including pending requests was EUR 0.575144166272. Replaying those
costs one at a time would stop before call 55 of 102. Even charging
every input token at the cached rate with the same token counts would
cost EUR 0.311951938905. Future output length and caching can change.
These observations do not support starting another matched run within
the current unreserved balance.

A future comparison still needs an independently authored blind bank,
a prospectively frozen candidate and thresholds, and fresh confirmation
if it qualifies. Reconcile all ledgers and reserve pending exposure before
any paid work. This offline path does not implement dispatch.

Run from packages/engine. The last command requires the installed
comparison libraries. All use local evidence only.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_candidate_adapter.py tests/test_candidate_budget.py tests/test_candidate_inputs.py tests/test_candidate_study.py tests/test_candidate_replay.py
.venv/Scripts/python -B -m trial.candidate_budget
.venv/Scripts/python -B -m trial.candidate_replay
.venv/Scripts/python -B -m trial.candidate_preflight
```
