# Which tables should a person review first?

**Retain the current inventory.** In six new synthetic catalogs,
telling the experimental native ranker how rows arrive increased
relevant placements from 55 to 66 out of 72. It also put two new
technical tables in the first six and displaced four relevant
placements. All four alternatives failed the
[registered criteria](protocol.md). No table should be hidden,
approved or promoted automatically on these results.

20 December 2026 in Paris. Internal T-001 discovery study for US-141.
The original [ranking](../suggestions/README.md) and
[history](../source-history/README.md) studies remain separate.

## Review quality

Each catalog contains eight independent business objects or events
and eight other tables. A hit is one relevant table in the first six
in one order. Both orders repeat the same cases. There are 72 places
and 96 relevant opportunities. At least 24 misses are unavoidable.
All lists filled six places. The last columns rerun scoring with
four or eight places, using the same responses.

| Method | Hits /72 | Wrong | Missed | Ascending / descending hits | First 4 /48 | First 8 /96 |
|---|---:|---:|---:|---:|---:|---:|
| Inventory | 37 | 35 | 59 | 17 / 20 | 27 | 47 |
| Fixed order | 64 | 8 | 32 | 32 / 32 | 47 | 78 |
| Native candidate + schema | 55 | 17 | 41 | 28 / 27 | 34 | 70 |
| Native candidate + paths | 66 | 6 | 30 | 34 / 32 | 46 | 78 |
| LangChain + schema | 50 | 22 | 46 | 25 / 25 | 33 | 65 |
| LangChain + paths | 61 | 11 | 35 | 33 / 28 | 44 | 73 |
| LlamaIndex + schema | 53 | 19 | 43 | 28 / 25 | 36 | 67 |
| LlamaIndex + paths | 63 | 9 | 33 | 31 / 32 | 46 | 77 |

The inventory is the first six nonempty suggestions from current native
discovery. It does not rank business importance. Including empty tables
in the same input order would give 38/72. Fixed order sorts **all**
locations by the declared write path and keeps input order within each
tier. It uses no model. The six remaining rows compare an experimental
native prompt, LangChain Classic and LlamaIndex Core on the same
descriptions, first with schema alone, then with the write path added.
Request order alternated. The production implementation is unchanged.

### What changed

Compare each ranker with its own schema result. A new error is a wrong
table absent from that method's earlier first six for the same catalog
and order. A lost hit can be displaced by another correct table.

| Method | Hits gained | Hits lost | New errors | Errors removed |
|---|---:|---:|---:|---:|
| Fixed vs inventory | 37 | 10 | 3 | 30 |
| Native candidate | 15 | 4 | 2 | 13 |
| LangChain | 20 | 9 | 6 | 17 |
| LlamaIndex | 19 | 9 | 4 | 14 |

- The native candidate improved in both orders and lost no catalog on
  total hits. It wrongly promoted `bakery.delivery_orders` in descending
  order and `foundry.coupon_receipts` in ascending order. The first is a
  temporary route export. The second acknowledges messages for retry
  handling. Both had unknown write paths. Neither name revealed the
  technical purpose. The four displaced hits were `foundry.tool_register`
  ascending, `freight.pallet_balance` in both orders and
  `freight.tender_queue` descending.
- LangChain lost a hit in the orchestra catalog and on tables without
  evidence. LlamaIndex lost one hit in each of festival and orchestra.
  Both added new false positives. Even the best total here does not
  establish a general market lead.
- Fixed order had the highest count at four places and improved in
  every domain at six. Its distinct relevant coverage fell from 37
  to 35. Gains concentrated on repeated tables with strong evidence.
  It displaced tables with missing or contradictory evidence.

### Coverage and repeated results

Distinct counts a relevant table once across both orders. Repeated
counts relevant tables present in the first six in both orders.
Unknown and conflict are relevant placements within those groups.
There were six distinct relevant empty tables. Group counts overlap.

| Method | Distinct /48 | Repeated | Empty hits /12 | Distinct empty /6 | Unknown /16 | Conflict /22 |
|---|---:|---:|---:|---:|---:|---:|
| Inventory | 37 | 0 | 0 | 0 | 6 | 10 |
| Fixed order | 35 | 29 | 8 | 4 | 2 | 4 |
| Native candidate + schema | 33 | 22 | 5 | 4 | 12 | 12 |
| Native candidate + paths | 37 | 29 | 9 | 5 | 13 | 12 |
| LangChain + schema | 32 | 18 | 2 | 2 | 11 | 13 |
| LangChain + paths | 37 | 24 | 5 | 4 | 10 | 14 |
| LlamaIndex + schema | 34 | 19 | 4 | 3 | 11 | 12 |
| LlamaIndex + paths | 37 | 26 | 9 | 5 | 12 | 13 |

Each cell below gives hits out of six in ascending / descending order.

| Method | Bakery | Festival | Foundry | Freight | Marina | Orchestra |
|---|---:|---:|---:|---:|---:|---:|
| Inventory | 3/3 | 3/3 | 2/4 | 2/4 | 3/3 | 4/3 |
| Fixed order | 6/6 | 6/5 | 4/5 | 5/5 | 5/5 | 6/6 |
| Native candidate + schema | 4/4 | 6/6 | 5/4 | 5/5 | 4/4 | 4/4 |
| Native candidate + paths | 5/5 | 6/6 | 5/5 | 6/5 | 6/6 | 6/5 |
| LangChain + schema | 4/5 | 4/4 | 5/3 | 6/5 | 3/4 | 3/4 |
| LangChain + paths | 6/5 | 5/5 | 6/5 | 6/6 | 6/5 | 4/2 |
| LlamaIndex + schema | 4/4 | 6/5 | 5/3 | 6/5 | 3/4 | 4/4 |
| LlamaIndex + paths | 5/5 | 5/5 | 6/6 | 6/6 | 6/6 | 3/4 |

## Independent evidence and its limits

Two authors supplied three catalogs each, with separate
[producer descriptions](workflows.json) and [judgments](labels.json).
A blind [business reviewer](business.json) saw the descriptions and
physical definitions, without the authors' judgments. All 96 labels
agreed. This checks interpretation of the same fictional workflows.
It does not establish how actual owners would classify the tables.

Two other [readers](readers.json) separately inferred how rows arrive.
They agreed on 94 of 96 before the registered exclusions. Per catalog
four tables lost one or both declarations, and two received deliberately
contradictory declarations. One natural disagreement remained visible.
All disagreements and exclusions were retained in scoring.
Only the resulting category was shared with the three rankers.

| Visible write path | Relevant | Other |
|---|---:|---:|
| Entry | 27 | 0 |
| Feed | 2 | 2 |
| Replica | 0 | 10 |
| Transform | 0 | 11 |
| System | 0 | 7 |
| Unknown | 8 | 16 |
| Conflict | 11 | 2 |

This split favors some signals. All 27 agreed entries were relevant.
Eleven of 13 conflicts were relevant. A conflict says nothing by itself
about business value. Shared workflow descriptions can correlate errors
even when readers work independently. This is simulated evidence.
No source owner or operational logs were available to verify authority.

The [physical definitions](catalogs.json) produced 186,734 rows in 96
SQLite tables with 483 fields. Each catalog included two empty tables
and at least two pairs with identical field layouts. Native discovery
made 384 planned metadata and profile reads across both orders. A
separate arithmetic calculation checked row counts, field types, keys,
populated and distinct counts for every observation. No example rows,
workflow sentences, rationales or judgments were sent to the model.

### Supplemental check on missing and conflicting evidence

After scoring, we tested how much the fixed ordering depends on which
tables lack agreement. It gives unknown and conflict the same priority.
There are 8,008 ways to choose six affected tables among 16 per catalog.
We preserved the original two readings elsewhere and evaluated every
choice in both orders, with no new model calls.

Across 48,048 catalog cases, 47,332 beat inventory in both orders.
But 15,637 introduced at least one new false positive. Under equal
weight for each choice the mean across six catalogs was 65.29/72.
Summing the six separate minima gives 52 and summing the maxima gives
72. These are sensitivity bounds. The measured result remains 64/72.
This check does not change the registered outcome or predict the model
rankers' responses.

## Time, cost and completeness

Each row covers 12 calls. Times are HTTP milliseconds for ranking only.
Omissions count tables missing anywhere from returned lists across 192
possible positions per row. All 72 requests succeeded. None required
a fallback. No out-of-scope or duplicate ordinal was accepted.

| Method | Median ms | Maximum ms | Estimated EUR | Omissions |
|---|---:|---:|---:|---:|
| Native candidate + schema | 939.79 | 1099.51 | 0.025023 | 0 |
| Native candidate + paths | 936.71 | 1092.68 | 0.026703 | 0 |
| LangChain + schema | 1080.14 | 1152.92 | 0.028742 | 0 |
| LangChain + paths | 1049.59 | 1215.87 | 0.030422 | 0 |
| LlamaIndex + schema | 1157.72 | 1801.81 | 0.039247 | 58 |
| LlamaIndex + paths | 1192.21 | 1773.15 | 0.039122 | 73 |

LlamaIndex returned between 9 and 16 locations with schema alone and
8 to 12 with write paths. Its omissions matter for longer lists.
The 12 native inventory runs took a median 37.83 ms and at most
46.95 ms locally. This is a different task from HTTP ranking. The
fixed sort was not timed separately. Human work, evidence collection
and infrastructure are excluded from these costs and durations.

All three model rankers used the approved France Central DataZoneStandard deployment
of gpt-6-sol, version 2026-09-22, with the same question, catalog order
and output limit. The [adapter contracts](../../../../packages/engine/trial/suggestion_rankers.py)
differ by library. The [observations](events.jsonl) record 61,676 input
tokens, none cached, and 4,967 output tokens. Estimated inference cost
was EUR 0.189259 at the [trial rates](../meter-order/README.md#time-and-usage),
within the EUR 3 stop.

## Market context and replay

On 20 December we checked [Snowflake data lineage](https://docs.snowflake.com/en/user-guide/ui-snowsight-lineage),
which distinguishes data movement from object dependencies and
documents gaps across separate queries. [Databricks Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage)
also documents cases with incomplete job context or missing lineage.
These sources motivate testing absent evidence. Neither managed
product nor NVIDIA was run on these catalogs. The measured peers are
LangChain Classic 1.1.0 and LlamaIndex Core 0.14.26. These comparisons
do not assess their full platforms.

From `packages/engine` with the [comparison environment](../suggestions/README.md)
installed, run the following offline. The `history` flag marks the
write path condition in this study. The score output names the fixed
ordering `paths.native` and the inventory `schema.native`.

```console
python -m trial.write_path_score
python -m trial.write_path_stress
python -m pytest -q tests/test_write_paths.py
python -c "from trial.write_path_score import check_transports; check_transports()"
```

The [scorer](../../../../packages/engine/trial/write_path_score.py)
reconstructs the seven original inputs and verifies their digests.
It checks request identities, model usage and ordinals again. The
[additional enumeration](../../../../packages/engine/trial/write_path_stress.py)
uses only the sealed catalogs, labels and classifications.
