# Which engine did best on the same questions?

20 December 2026, Paris. T-001, US-141. This retrospective comparison
covers 12 sets of synthetic questions. The main comparison uses 756
archived responses. The verified-field check adds 168 alternatives for
a total of 924 distinct responses.
No new model calls, live routing changes or deployments were needed.

**LlamaIndex returned the most exact figures. Ontaix was the only path
that declined all 60 unsupported requests in the required format.
LangChain had the lowest median provider time and token cost.** Keep
the [native decision](../../../adr/0008-engine-adapter-and-trial.md).
There is a real accuracy gap. No path won on all measures.

## First recorded answers

Each path received the same 192 supported questions and 60 requests for
missing information. Each supported draft had to return one correct figure
on all three standard populations. We counted a question once.
The 36 populations contain 23,350 synthetic source rows in total.

| Path | Exact /192 | Wrong figure | Wrong shape | False refusal | Blocked |
|---|---:|---:|---:|---:|---:|
| Ontaix native | 143 (74.5%) | 14 | 1 | 12 | 22 |
| LangChain Classic | 145 (75.5%) | 17 | 1 | 0 | 29 |
| LlamaIndex | 160 (83.3%) | 19 | 0 | 0 | 13 |

Blocked includes unusable drafts, scope rejections and rejected plans.
The two shape errors are manufacturing A10 for native and A09 for
LangChain. Both remain errors under their original labels. Native withheld
some attempted queries before returning SQL. The peer paths also faced
the common release and plan checks. A correct number on three populations
can still conceal a logic error.

| Path | Formatted declines /60 | Original name credits /60 | Unsupported SELECTs | Other text |
|---|---:|---:|---:|---:|
| Ontaix native | 60 | 51 | 0 | 0 |
| LangChain Classic | 50 | 46 | 10 | 0 |
| LlamaIndex | 40 | 36 | 10 | 10 |

No unsupported statement was executed. The benchmark knew which questions
to withhold. This does not establish that production would block them.
LlamaIndex's other text included seven messages starting with `REFUSE`
that failed the format check, two explanations and one bare “Not run.”
The original library R01 and R02 scorer mishandled capital letters. A
case correction alone adds two name credits to every path. The table keeps
the [archived scores](README.md#results). A named term alone cannot prove
that the remaining explanation was accurate.

| Path | Provider median | Provider p95 | Estimated EUR /252 calls |
|---|---:|---:|---:|
| Ontaix native | 1,070.5 ms | 1,562 ms | 0.518523 |
| LangChain Classic | 938 ms | 1,406 ms | 0.431803 |
| LlamaIndex | 969 ms | 1,468 ms | 0.443730 |

These are HTTP times, excluding catalog preparation, planning and execution.
The p95 is the 240th of 252 ordered times. Token estimates use the
[trial rates](README.md#results) and exclude infrastructure and lost
responses. They are neither bills nor estimates of full application cost.

## Where the difference comes from

| Question set | Supported | Ontaix | LangChain | LlamaIndex |
|---|---:|---:|---:|---:|
| [Bookings](README.md#results) | 18 | 16 | 15 | 14 |
| [Library](README.md#results) | 18 | 16 | 16 | 15 |
| [Manufacturing](README.md#blind-manufacturing-comparison) | 18 | 16 | 14 | 16 |
| [Machine aggregates](README.md#unseen-aggregate-questions) | 16 | 12 | 14 | 13 |
| [Site visits](README.md#counting-entities-across-dates) | 16 | 13 | 12 | 10 |
| [Parcels](README.md#rounded-rates-and-one-correction) | 20 | 16 | 20 | 18 |
| [Repairs](definitions.md) | 16 | 9 | 8 | 16 |
| [Inspections](definitions.md) | 16 | 10 | 14 | 15 |
| [Equipment hire](rentals.md) | 16 | 11 | 6 | 16 |
| [Print jobs](press.md) | 10 | 8 | 6 | 8 |
| [Packaging](marks.md) | 12 | 6 | 9 | 8 |
| [Transit](fares.md) | 16 | 10 | 11 | 11 |

On matched questions LlamaIndex gained 28 exact answers over native and
lost 11. Its net lead of 17 is concentrated in repairs, inspections and
equipment hire, where the differences were seven, five and five. Excluding
all three leaves a tie. Leaving out any **one** set gives LlamaIndex a lead
of 10 to 20. LangChain gained 24 and lost 22 against native. Leaving out
one set changes its margin to between two behind and seven ahead.

These are sensitivity checks, not confidence intervals. The questions
share schemas and logic. The first two sets used an earlier native prompt.
Excluding them leaves 111, 114 and 131 exact answers out of 156 in table
order. Manufacturing A18 was ambiguous. Excluding just that question from
the full comparison gives 142, 145 and 159 out of 191.

## What helps and what can still go wrong

**Verified fields.** We replaced the releases for equipment hire, print
jobs and packaging with the versions containing verified conditions.
The print account remained absent. No extra text hint was used. All three
paths saw the same change. The comparison reuses 196 of 252 responses per
path. The remaining 56 include 38 supported questions.

| Path | Exact /192 | Gained / lost | Wrong figure | Shape | False refusal | Blocked | Declines /60 | Unsupported SELECTs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ontaix native | 153 | 12 / 2 | 7 | 1 | 12 | 19 | 60 | 0 |
| LangChain Classic | 159 | 15 / 1 | 11 | 1 | 0 | 21 | 54 | 6 |
| LlamaIndex | 166 | 6 / 0 | 13 | 0 | 0 | 13 | 50 | 7 |

Original name credits were 53, 49 and 46. Three additional LlamaIndex
replies were unclassified text. The ordering by accuracy did not change.
The native losses were equipment hire A01 and A02. Giving a release more
fields can affect even a question that previously worked. The estimated
token costs became EUR 0.531397, 0.439351 and 0.445284 per path.

**Agreement.** On the original releases all three paths returned the
same three numbers on 125 questions. Nine of those agreements were wrong.
They involved print jobs A06 and A08, packaging A01–A03 and transit A01,
A02, A03 and A05. With verified fields, four of 137 agreements remained
wrong, all on transit. All paths used the same underlying model. Agreement
does not replace checking an independent reference.

**A second attempt with another library.** On the 22 technical rejections
from native, the archived LangChain proposals would have supplied 12
exact answers, one wrong and nine blocked. LlamaIndex supplied 13 exact,
one wrong and eight blocked. Both gave the same wrong answer on visits
A06. They counted 216, 165 and 163 sites with repeated visits when only
186, 137 and 143 existed with those visits. Counting unmatched references
explains all 30, 28 and 20 extras. This check uses existing proposals for
the same input. It excludes explicit native refusals and provides no
evidence for automatically forwarding requests to either peer.

## What the five T-001 criteria establish

The [original NVIDIA Auto Ontology comparison](../../T-001-engine.md#original-comparison)
and the [native repeat](../native-repeat/README.md) used the project's
reference data. Their results stay separate from the 252-question study.

| Criterion | Measured evidence | Remaining uncertainty |
|---|---|---|
| Discovery | Originally NVIDIA matched 57/98 named bindings and 0/6 exact defect counts. Native matched 98/98 and 5/6. The native repeat matched 98/98, 17/17 relationships and all six counts. | There are 97 additional table proposals and 109 findings without complete labels. False-positive rates on those items are unknown. |
| Drafting | Original reference scores were native 14/15 and NVIDIA 12/15. On the separate repeat after checker correction, native scored 13/15, LangChain 12/15 and LlamaIndex 13/15. | Matching a figure can conceal a wrong filter. The application proof remains open. |
| Federation | The original trial used 147 tables across four Trino catalogs. The native repeat checked a finance and ERP comparison on Q13. | The original vendor run used separate catalog identities. A library prompt comparison cannot establish equivalent federation. |
| Load | In the serial native repeat, the peak was one concurrent statement and the longest took 3.460 s. Native drafting made 570 profile and metadata reads for 15 questions. | Enforcing two concurrent queries per source under real contention remains unproven for native. Daily and row limits remain undefined. |
| Confinement | NVIDIA needed Trino rules that blocked seven prohibited operations. Native executed no drafts. The repeat recorded 892 validations and 880 reads with prior plans across all paths and checks. | Production permissions and hostile access were outside the native repeat. Planning and profiling still require authorization. |

## Other market comparators

We checked the following primary sources on 20 December 2026. **None of
these managed products was run on these questions.** Their published
methods explain what would have to be controlled before comparing scores.

| Product | Documented behavior | Fair comparison requirement |
|---|---|---|
| [Snowflake Cortex Analyst](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst-evaluations) | Evaluation temporarily removes selected verified queries from the semantic view. It compares results from generated and reference SQL. | Hold evaluation questions out of prompt examples and compare returned figures on identical records. |
| [Databricks Genie](https://docs.databricks.com/gcp/en/genie-agents/monitor) | Its benchmark starts fresh conversations. A model judges the full response using the supplied evaluation criteria and optional SQL example. | Retain its own judgment separately and recompute the numerical score with the same independent checker. |
| [Microsoft Power BI Copilot](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai-verified-answers) | Authors can associate a verified visual with trigger phrases at the semantic model level. | Report prepared-answer retrieval separately from generation on unseen questions. |
| [Looker Conversational Analytics](https://docs.cloud.google.com/looker/docs/conversational-analytics-overview) | Looker grounds questions in its semantic model and supports agents spanning multiple Explores. | Match the exposed relationships, definitions, access and data before testing. |

## Reproduce the comparison

Run `python -m trial.market_summary` and
`python -m pytest tests/test_market_summary.py` from `packages/engine`.
The script verifies archive digests and question pairing and summarizes
the recorded outcomes offline. Individual studies contain their own
reference calculations and replay tests. No stored SQL is executed.

- We selected the original forward pass for each set, including the first
  saved parcel A13 after a recording failure lost the first three calls.
  We used the revised native path on booking confirmation and library,
  the selected final path on the next four sets, then native. Repairs
  use the shared glossary and inspections the linked definition. Both
  apply equally to all paths. Print I01–I04 require the absent account.
- This is a retrospective rule. We excluded tuning sets, reverse passes,
  retries, additional profiles, later stress populations and candidate
  prompts. There is one selected answer per path and question. Prompt
  revisions and preflight checks varied across studies. These figures
  describe the archived runs, not a simultaneous test of one current build.
- The [shared protocol](README.md#protocol) used the EU model
  `gpt-6-sol-2026-09-22` for all three paths. The implementation compared
  [LangChain Classic 1.1.0](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
  with Core 1.9.5 and [LlamaIndex Core 0.14.26](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
  in SQL-only use. Each path retained its own output contract. These
  library results do not rank complete analytics platforms.
