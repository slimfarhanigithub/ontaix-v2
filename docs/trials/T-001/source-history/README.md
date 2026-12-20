# Does source history help prioritize tables?

**Keep native discovery unchanged.** On six new catalogs, adding owner,
producer and readership to the proposed native ranking gained 14 correct
placements and lost 13. Its total moved from 68 to 69 out of 72. Ascending
order got worse. The additional context also displaced an empty claims
table and introduced a false positive in the harbor catalog. None of the
three rankers met the [frozen conditions](protocol.md) for a further trial
of this metadata bundle.

20 December 2026. T-001, US-141. This tests review order on unfamiliar
tables. It leaves the [first six catalogs](../suggestions/README.md),
the binding scores and [ADR 0008](../../../adr/0008-engine-adapter-and-trial.md)
intact. No table is approved, hidden or removed based on rank.

## What was measured

Three independent authors each prepared a pair of domains with judgments
and rationales. They fixed SHA-256 digests before delivering their cases.
We separated the [catalogs](catalogs.json) and [simulated history](history.json)
from the [judgments](labels.json). The only pre-run checks of judgment
fields were automated integrity and format checks. We opened the judgments
for scoring after the run. The replay reconstructs all three original pairs
and checks their hashes. The labels reflect authored business purposes.
Real owners did not verify these synthetic histories, and the same authors
supplied the labels and metadata.

The 96 SQLite tables contained 40,833 generated rows. There were 48
relevant tables, including six of the 12 empty tables. Twenty-four tables
had no recorded history, 12 of them relevant. For each catalog and order,
native discovery read metadata and counted rows, populated values and
distinct values on the physical tables. Its unranked control is the first
six suggestions from the scoped nonempty inventory. It does not claim
to prioritize the most important tables.

Each ranker received the same 16 measured descriptions per catalog,
including empty tables. In these tables, schema means table and column
names, generated SQL types, declared key information and measured row
counts. The history condition appended the owner team,
producing system and count of distinct readers in 30 days, or three
explicit unknowns. No sample values, reviewer judgments or rationales
were sent. We retained the [earlier templates and framework versions](../suggestions/README.md#what-the-comparison-covers).
Each template included the common question and each description exactly
once in the supplied order. We rotated the three rankers, alternated
which condition ran first and reversed the full schedule for the second
order. We made one call per combination. The two orders repeat cases.
They do not give independent samples or separate model variation from
ordering effects.

## Relevance and errors

A placement is one table in one order's first six positions. Each path
has 72 slots. A miss is a relevant table outside that list, counted again
in the second order. There are 96 relevant opportunities and only 72
positions, so even a perfect prioritization would miss 24.

| Path | Hits | Wrong | Misses | Ascending | Descending | Top 4 of 48 | Top 8 of 96 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Unranked native | 36 | 36 | 60 | 21 | 15 | 23 | 48 |
| Native candidate / schema | 68 | 4 | 28 | 35 | 33 | 47 | 84 |
| Native candidate / history | 69 | 3 | 27 | 34 | 35 | 46 | 87 |
| LangChain / schema | 64 | 8 | 32 | 33 | 31 | 44 | 76 |
| LangChain / history | 65 | 7 | 31 | 34 | 31 | 44 | 82 |
| LlamaIndex / schema | 69 | 3 | 27 | 35 | 34 | 46 | 84 |
| LlamaIndex / history | 68 | 4 | 28 | 33 | 35 | 44 | 83 |

Each row below counts distinct relevant tables at least once across both
orders. Overlap counts tables of either class in the first six in both
orders. The last column counts relevant placements with no history,
including both orders.

| Path | Distinct of 48 | Empty of 6 | Unknown of 12 | Overlap of 36 | Unknown hits of 24 |
|---|---:|---:|---:|---:|---:|
| Unranked native | 36 | 0 | 9 | 0 | 9 |
| Native candidate / schema | 39 | 4 | 10 | 30 | 18 |
| Native candidate / history | 40 | 5 | 9 | 30 | 16 |
| LangChain / schema | 37 | 4 | 9 | 28 | 16 |
| LangChain / history | 37 | 5 | 10 | 29 | 17 |
| LlamaIndex / schema | 40 | 5 | 11 | 30 | 19 |
| LlamaIndex / history | 38 | 6 | 10 | 31 | 18 |

Each cell gives hits in ascending and descending order out of six apiece.
The first two columns identify the catalog and number of relevant tables.

| Domain | Relevant | Native | Candidate schema | Candidate history | LangChain schema | LangChain history | LlamaIndex schema | LlamaIndex history |
|---|---:|---|---|---|---|---|---|---|
| ferry passage | 8 | 4 / 2 | 6 / 6 | 6 / 6 | 6 / 6 | 5 / 5 | 6 / 6 | 6 / 6 |
| grain storage | 7 | 2 / 4 | 6 / 4 | 6 / 6 | 6 / 6 | 6 / 5 | 6 / 6 | 6 / 6 |
| harbor services | 8 | 3 / 2 | 6 / 6 | 5 / 6 | 6 / 3 | 6 / 6 | 6 / 6 | 6 / 6 |
| horticulture | 9 | 4 / 2 | 6 / 6 | 6 / 6 | 4 / 6 | 6 / 5 | 6 / 6 | 5 / 6 |
| radio station | 8 | 3 / 4 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 5 | 5 / 4 | 5 / 5 |
| theatre production | 8 | 5 / 1 | 6 / 6 | 6 / 6 | 6 / 5 | 6 / 5 | 6 / 6 | 5 / 6 |

## What changed when history was supplied

Count gains and losses by matching the exact domain, table and order.
A new wrong placement still counts even when a different mistake was
removed. Preserving empty coverage means keeping each previously reached
relevant empty table in at least one order.

| Ranker | Gained hits | Lost hits | Added wrong | Removed wrong | Domains with fewer hits |
|---|---:|---:|---:|---:|---|
| Native candidate | 14 | 13 | 1 | 2 | Harbor services |
| LangChain | 18 | 17 | 4 | 5 | Ferry passage and grain storage |
| LlamaIndex | 10 | 11 | 2 | 1 | Horticulture and theatre production |

The native candidate gained two grain storage hits and lost one harbor
hit. It selected `harbor_services.tide_station`, an unused vendor sample
directory. Both it and LangChain lost `ferry_passage.claims_in`, an empty
passenger compensation table with no history. New empty hits elsewhere
mask this loss in the totals. A less strict check based on net errors and
net empty counts would still reject the bundle because no ranker improved
in both orders or preserved every domain.

All three repeatedly selected `radio_station.requests` in both conditions
and orders. The request ID, caller alias, title and reception date were
visible in both conditions. Only history included the audience team,
website connector and five readers. These details could describe an
operational record. We collected no model rationales. The author identifies
it as a temporary queue for website submissions. Neither condition states
whether the source is authoritative or the rows are deleted after import.
All three missed `radio_station.cart`, the catalog of playable audio
items and their reuse deadlines, in both orders and conditions. With
schema alone all also missed `radio_station.rotation`,
`radio_station.windows` and `horticulture.bays` in both orders. With
history the additional shared misses were `radio_station.continuity`
and `grain_storage.movements`.

In a future study, obtain an independently maintained system-of-record
or retention declaration, include missing and conflicting declarations,
and evaluate new domains. Do not copy these rationales into a prompt.

## Timing, cost and failures

| Path | Median ms | Maximum ms | Input tokens | Output tokens | Estimated EUR |
|---|---:|---:|---:|---:|---:|
| Unranked native | 7.75 | 10.05 | 0 | 0 | 0.000000 |
| Native candidate / schema | 1023.45 | 1576.56 | 8274 | 528 | 0.023876 |
| Native candidate / history | 994.57 | 1265.32 | 11430 | 528 | 0.030781 |
| LangChain / schema | 1154.78 | 1240.16 | 9882 | 540 | 0.027525 |
| LangChain / history | 1114.68 | 1257.36 | 13038 | 540 | 0.034430 |
| LlamaIndex / schema | 1201.05 | 2401.03 | 9894 | 1443 | 0.037429 |
| LlamaIndex / history | 1249.31 | 1356.83 | 13050 | 1322 | 0.043010 |

The 12 native measurements cover local discovery, 32 reads per scope,
each planned before execution. The other timings are 12 additional HTTP
round trips per row. They exclude preparation and parsing. Nearest-rank
p95 for 12 observations is the maximum. Durations use a monotonic timer.
Three durations exceeded the interval between consecutive wall-clock starts
by up to 2.92 ms. The driver issued requests sequentially.

All 72 first attempts returned HTTP 200 and passed parsing. Zero retries,
failed lists or vacant positions through eight. The candidate and LangChain
returned all 16 IDs. LlamaIndex returned 9 to 13 IDs without history and
8 to 11 with it. Its omissions matter for longer lists.

The verified France Central deployment reported DataZoneStandard and
`gpt-6-sol-2026-09-22`. Reasoning effort was none, with an 800-token limit.
The longest full compact request was 4,946 bytes. The batch reserved
EUR 2.521 rounded up, within EUR 3.00. The [trial rates](../../../../packages/engine/trial/model_proxy.py)
were EUR 2.187685 per million input tokens and EUR 10.938426 per million
output tokens. No cached input was reported. Total estimated inference
cost was EUR 0.197051 before hosting and taxes. The individual rows are
rounded separately.

## Market context and verification

On 20 December we checked [Databricks Catalog Explorer](https://docs.databricks.com/aws/en/discover/table-insights),
which surfaces 30-day usage and frequent users, and
[Snowflake Semantic View Autopilot](https://docs.snowflake.com/en/user-guide/views-semantic/autopilot),
which can use authorized query history for relationship and query
suggestions. A count of distinct readers cannot reproduce either product's
full context. Neither managed service ran here. We have no compiled NVIDIA
output for these catalogs. The measured comparison concerns two framework
rankers and an Ontaix candidate. It establishes no general market winner.

From `packages/engine` with its test environment, run the following
offline checks. The final command also requires the isolated comparator
environment from the [original experiment](../suggestions/README.md).

```console
python -m trial.history_study
python -m pytest -q tests/test_history_study.py tests/test_suggestion_study.py
python -c "from trial.history_study import check_transports; check_transports()"
```

The [sealed observations](calls.json) include native ordinals and timings,
request digests, model version, usage and returned positions. The tests
also calculate outcomes directly from file order and the authored labels.
These checks can replay recorded results offline. A new live model run
may differ.
