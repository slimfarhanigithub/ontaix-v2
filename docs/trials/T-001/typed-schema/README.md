# New questions with an output schema

[Registration](protocol.md) on 21 December 2026 in Paris. Each author
supplied a different 12-question set without seeing model replies.
All 36 normalized question strings including the earlier study were
distinct. The [first](first.json) and [second](second.json) sets
share an approved logical sales catalog. They measure new wording
on a familiar schema. Neither is a market benchmark.

**Both sets scored 0/12.** Eleven proposals compiled across the two
sets but none answered its question correctly. Reject the configuration.
One request for product category yielded a grouping by shop and region.
That false acceptance was never executed. No raw customer data was used.

| Measure | First | Second |
| --- | ---: | ---: |
| Correct / 12 | 0 | 0 |
| Invalid replies | 8 | 5 |
| Wrong selection | 3 | 7 |
| False acceptance | 1 | 0 |
| Checked XMLA structures | 4 | 7 |
| Live DAX executions | 0 | 0 |
| Synthetic SQL reads | 96 | 224 |
| Wrong result sets | 93 | 215 |
| Input / output tokens | 1,901 / 1,963 | 1,917 / 1,705 |
| Median generation time | 8.38 s | 7.20 s |
| Maximum generation time | 15.74 s | 11.51 s |

The client requested [JSON Schema output](https://github.com/ggml-org/llama.cpp/blob/b13565/tools/server/README.md)
from the same local runtime. The [schema](../../../../packages/engine/ontaix_engine/analytics/selection_schema.py)
is built only from the allowed logical catalog. The captures record
the requested schema hash and the validated fields. They cannot prove
that the inference runtime enforced every schema keyword. All calls
ended with a normal stop. No external provider charges were incurred.

Wrong selections often inserted a date range or a top limit absent
from the question. Other examples converted a filter to a grouping.
Never silently drop an invalid restriction. Refuse or clarify when the
system cannot justify a requested dimension, filter, date or ranking.
Keep native authorization and the live data-plane boundary independent.

The [first captures](first.jsonl), [second captures](second.jsonl) and
[results](results.json) preserve every outcome. The 320 reads used
the actual supplied selection against the same 32 synthetic populations.
An occasional matching cell cannot recover a wrong intent. The
[typed suite](../../../../packages/engine/tests/test_typed_schema_pilot.py)
audits the two schedules and results. The
[scorer](../../../../packages/engine/trial/typed_local.py) supports
recomputation with DuckDB 2.0.1 and the captured parameterized plans.
