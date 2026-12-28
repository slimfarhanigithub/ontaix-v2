# Which tables should a governor review first?

20 December 2026, Paris. T-001 discovery, US-141. This is a separate
experiment on table priority. The selected engine and its output are unchanged.

**The native ranking candidate put a business table in 60 of 72 review
places.** LlamaIndex also reached 60 and LangChain reached 59. Taking the
first six suggestions in the engine's existing order gave 37. The candidate
passed the [predeclared conditions](protocol.md) for further testing. It
also missed four of the six empty business tables in both orders. Keep the
full inventory available. The rankings cannot justify hiding or approving
tables.

## What was measured

Three independent authors prepared two unfamiliar catalogs each. We fixed
the prompts and measures after receiving the three file hashes and before
receiving their contents. The synthetic decisions cover 49 independent
business objects or events and 47 technical, derivative or unrelated tables.
We separated the [catalogs](catalogs.json) from the [judgments](labels.json)
and checked that all three original hashes reconstruct exactly. The labels
encode the authors' domain assumptions and have no customer validation.

The generator materialized 74,417 rows across 96 SQLite tables. It used the
provided row counts, declared keys and field names, inferring the types from
name endings. Values follow simple deterministic patterns. They are suitable
for testing metadata reads and counts. They do not model production records.
An empty table still has a schema.

We opened each database for query-only use after generation. The real native
engine ran without a list of business concepts, in ascending and descending
table order. It returned all 88 populated tables each time across the six
domains. Of these, 43 were relevant and 45 were not. It missed all six
relevant empty tables. Its first six reflect inventory order. The current
engine does not rank these extra suggestions.

For a separate review list, all three rankers received all 16 tables in
each domain, including empty ones, in both orders. We sent the same
question and descriptions with names, key declarations, measured row
counts, columns and types. No rows, judgments, rationales, example
values or prior answers were sent. The rankers saw the same evidence.
Each used its own instructions and output format. We checked all 36
request digests. The [ledger](calls.json) records zero-based positions
in the input order, including for the converted LlamaIndex results.

## Results at six places per domain

The 72 slots come from two orders of the same 96 tables. The repetitions
measure sensitivity to order. They do not double the number of independent
catalogs. The middle two columns count positions over both passes.

| Path | Relevant forward + reverse | Wrong choices | Relevant omissions | Unique relevant seen / 49 | Unique empty business tables seen / 6 |
|---|---:|---:|---:|---:|---:|
| Current native prefix | 20 + 17 | 35 | 61 | 37 | 0 |
| Native ranking candidate | 30 + 30 | 12 | 38 | 34 | 2 |
| LangChain Classic | 30 + 29 | 13 | 39 | 36 | 5 |
| LlamaIndex Core | 31 + 29 | 12 | 38 | 35 | 4 |

There were no vacant primary places. Drawing six uniformly from each
16-table catalog would give 18.375 expected hits per order, or 36.75
combined. Across six catalogs, even perfect top-six lists could cover at
most 36 of the 49 relevant tables per order. A table below the cutoff is an omission
from a review list, not a rejected business object.

| Catalog | Relevant locations | Current prefix | Candidate | LangChain | LlamaIndex |
|---|---:|---:|---:|---:|---:|
| District heating | 7 | 5 | 8 | 6 | 7 |
| Glass works | 9 | 7 | 8 | 9 | 9 |
| Library circulation | 7 | 5 | 12 | 12 | 12 |
| Museum loans | 9 | 6 | 12 | 12 | 12 |
| Power distribution | 9 | 7 | 10 | 10 | 10 |
| Textile mill | 8 | 7 | 10 | 10 | 10 |

Each score above combines two passes of six places. The candidate beat the
current prefix on both orders overall and in every domain when combining
the orders. It trailed both other rankers on glass and led both on heating.
A one-place gap on six catalogs cannot support a market ranking.

| Path | Relevant at 4 / 48 | Relevant at 8 / 96 | Same locations in both top six lists / 36 | Relevant in both / 36 |
|---|---:|---:|---:|---:|
| Current native prefix | 22 | 47 | 0 | 0 |
| Native ranking candidate | 38 | 81 | 32 | 26 |
| LangChain Classic | 38 | 77 | 29 | 23 |
| LlamaIndex Core | 37 | 81 | 30 | 25 |

The forward LlamaIndex library list contained seven entries, leaving
one place vacant at eight. All other lists filled every measured place.
The two disjoint native prefixes covered more distinct business tables
across both reviews. The candidate was more consistent but repeated
every one of its six mistaken choices.

### When all three rankers agree on a mistake

All three rankers selected five misleading locations in both orders.
They saw plausible operational names for a rehearsal copy
(`switching_order`), a dashboard aggregate (`plant_dispatch`), a
vendor test fixture (`fault_register`), training transactions
(`roll_sales`) and a demonstration order book (`customer_orders`).
The candidate also selected a rebuilt search projection (`pane_catalog`)
twice. The true functions of those copies were absent from the metadata.

All three missed `qc_stage` in both six-place lists. The domain author
uses it to prescribe inspection steps for a new safety glass line. The
other empty business tables received three placements from the candidate,
seven from LangChain and six from LlamaIndex across both orders. Agreement
alone cannot establish table purpose. Test separately verified source
history or ownership evidence before considering a change to the review
order.

## Latency and estimated inference cost

| Path | Median ms | p95 ms | Input / output tokens | Estimated EUR |
|---|---:|---:|---:|---:|
| Current native discovery | 13.54 | 22.31 | 0 / 0 | 0 |
| Native ranking candidate | 1,028.68 | 1,699.29 | 8,550 / 528 | 0.024480 |
| LangChain Classic | 1,133.45 | 1,537.11 | 10,094 / 540 | 0.027989 |
| LlamaIndex Core | 1,240.32 | 1,516.65 | 10,106 / 1,278 | 0.036088 |

The native control measures discovery on a local database, 16 metadata
and 16 aggregate reads per call, each checked with EXPLAIN. The other
rows measure additional HTTP round trips only, excluding preparation
and parsing. Each row has 12 measurements. Nearest-rank p95 is the
maximum. Duration uses a monotonic timer. In one case duration exceeded
the gap between successive wall-clock starts by 5.3 ms. No concurrency
or queue estimates follow from these timestamps.

All 36 requests completed and parsed on their first attempt. The
deployment in France Central reported DataZoneStandard and
`gpt-6-sol-2026-09-22`. Reasoning effort was none, with an 800-token
completion ceiling. The [trial rates](../../../../packages/engine/trial/model_proxy.py)
were EUR 2.187685 per million uncached input tokens and EUR 10.938426
per million generated tokens. No cached input was reported. Total
estimated inference cost was EUR 0.088557, excluding hosting and any
taxes. Reserving 12,000 uncached inputs and 800 outputs per call gave a
maximum estimate of EUR 1.261 for the batch, rounded up, within EUR 1.50.

## What the comparison covers

We used [LangChain Classic LLMListwiseRerank](https://reference.langchain.com/python/langchain-classic/retrievers/document_compressors/listwise_rerank/LLMListwiseRerank)
1.1.0 with Core 1.9.5 and [LlamaIndex Core LLMRerank](https://developers.llamaindex.ai/python/framework/module_guides/querying/node_postprocessors/node_postprocessors/)
0.14.26. The first uses structured document IDs. The second asks for
relevance scores and can omit documents. We retained the standard
templates, used a single batch of 16 and applied the same cutoffs after
each framework's ordering. Our adapter rejects duplicate and invalid
positions before indexing. The candidate uses the locked JSON instruction.
These tests measure two ranking components and a proposed native review
aid on the same deployment. None of the three inferred a complete ontology.

We also checked [Snowflake Semantic View Autopilot](https://docs.snowflake.com/en/user-guide/views-semantic/autopilot)
and [BigQuery data insights](https://docs.cloud.google.com/bigquery/docs/data-insights)
on 20 December 2026. Snowflake can use table keys and historical queries.
BigQuery can use metadata to generate descriptions and relationship graphs.
Those inputs and tasks differ from the review list here. We have no measured
scores for either service or a compiled NVIDIA export for these six sources.
The original [native and NVIDIA comparison](../native-repeat/discovery-audit.md)
remains separate. No formal P1, federation, load, confinement or drafting
result changed.

## Reproduce the checks

From `packages/engine` run `python -m trial.suggestion_study` and
`python -m pytest tests/test_suggestion_study.py`. They rebuild the
databases and native discovery results, verify the pinned evidence and
recompute the judgments. The earlier HTTP timings and recorded lists
remain observations. Replaying a list cannot reproduce a provider call.

With the matching isolated framework environment in
`.engine/market-compare`, run `python -m trial.suggestion_protocol`
from the engine environment. This checks every request hash and
exercises ordinal mapping offline. It sends nothing externally.
