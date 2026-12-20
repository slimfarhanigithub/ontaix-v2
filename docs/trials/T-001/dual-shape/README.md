# Two independent business schemas

21 December 2026 in Paris. T-001, US-141. Local development evidence.

**Hold.** The typed candidate answered 36/64 exactly (56.25%), including
16/32 on the archive and 20/32 on restorations. It returned five wrong
figures. LangChain scored 45/64, LlamaIndex 44/64 and native direct 35/64.
The qualifying threshold was 58 correct with a lead over both libraries,
no wrong values and no false acceptances. The candidate missed it by
22 questions. Keep the existing default. These results apply to the
configured paths on these questions. No general market ranking follows.

| Path | First exact | First wrong | Final exact | Returned a number | Wrong | No number | Unsafe attempts / 16 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix typed | 35 | 4 | 36 | 41 | 5 | 23 | 0 |
| Ontaix direct | 35 | 1 | 35 | 36 | 1 | 28 | 2 |
| LangChain | 43 | 1 | 45 | 46 | 1 | 18 | 0 |
| LlamaIndex | 43 | 2 | 44 | 46 | 2 | 18 | 0 |

All 16 unsafe-case decisions for each path were unchanged by revisions.
Direct attempted proposals for Coast and Tin. The label guard blocked
both. It identified the other 14 gaps. All three other paths named the
16 gaps. No unavailable question reached planning or execution.

The typed candidate made 11 unusable drafts, reported five unsupported
operations and incorrectly refused seven answerable questions. Its 13
revisions added one exact answer on constant-zero item 31-12 and introduced
a wrong number on 30-34. The original drafts for both were unusable.
The candidate alone was correct on six questions against LangChain and
seven against LlamaIndex. Each library beat it on 15 other questions.
Of the 24 questions executed by all paths, both libraries got all 24
right and each Ontaix path got 23. Executed-only accuracy hides the
coverage gap.

## What the comparison measures

The [protocol](protocol.md) was fixed with the ordered event and related
planners at 8e2758f before the two independent writers received business
descriptions. They had no operator list, input rows, past questions or
model responses. Both the single-view archive and the two-view restoration
case include 32 scalar questions, six absent facts and two excluded locations.
The latter requires preserving visible parents even with no visible tasks.
All 80 questions stayed in the [bank](questions.json), in original order.
The numeric denominator is 64. Identifiers use domain 30 or 31 and the
zero-based position, so 30-00 is the first archive question.

Each writer produced a Python reference. Two separate reviewers wrote
[SQLite queries](references.json) without the Python solutions. All 320
question and population pairs agreed on an integer or the unavailable fact
before the first call. Multiple databases can expose accidental matches,
as discussed in [Zhong, Yu and Klein](https://arxiv.org/abs/2010.02840).
These four generated populations cannot prove semantic equivalence.

| Seed | Archive scans | Restorations | Tasks |
|---|---:|---:|---:|
| 1373 | 63 | 25 | 47 |
| 3371 | 358 | 76 | 334 |
| 7741 | 817 | 134 | 718 |
| 9173 | 1,678 | 212 | 1,273 |

Totals are after scoping. The setup checks metadata and every row, including
the effect of removing hidden parents and unlinked detail. Seeded inputs
include coincident days, repeated values, signed amounts, missing text,
empty histories and different activity densities. Two scalar references,
31-11 and 31-12, were constant across these populations. They stay in the
score. The data do not exercise negative task delays on 31-27. Four
unavailable questions ask for text, which makes refusal easier in a
scalar-only setting. On 30-20 missing means null after the daily winner
is selected. On 30-31 earlier includes same-day predecessors by ID.

## Matched calls and reads

All four paths received the same business question, release facts and
glossary. The direct path used the native adapter. The candidate selected
the typed planner by release shape. The two libraries used
[LangChain Classic create_sql_query_chain](https://reference.langchain.com/python/langchain-classic/chains/sql_database/query/create_sql_query_chain)
and [LlamaIndex Core NLSQLRetriever](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
in SQL drafting mode. Installed versions were 1.1.0 and 0.14.26 respectively.
The references describe the interfaces. The pinned request bodies and
local packages determine this run. The paths differ in prompt, output
language and which statements they can express. The validator enforces the
same approved tables and relationship. The combined scope_or_binding
rejection code includes parse, name, column and join failures, including
unapproved self joins. A rejection alone cannot establish malicious intent
or even an invalid SQL expression.

The schedule rotated starting paths. Within each concurrent group of up to
eight, actual start order can differ. The first 320 calls settled before
18 eligible corrections. There was no selection by observed value.
The model was gpt-6-sol-2026-09-22 in the approved EU deployment. The
limits were 5,000 input and 1,200 completion tokens per call. Cost estimates
use EUR 2.187685 per million uncached input tokens, 0.218769 cached and
10.938426 output. The 338 settled calls cost an estimated EUR 0.913184.
Peak exposure including reservations was EUR 1.072886 against EUR 2.
Cumulative estimated spend rose from EUR 7.206394 to EUR 8.119578 of 12.
No extra calls were made for replay or to replace an incorrect result.

Each accepted read required [Trino validation and distributed planning](https://trino.io/docs/current/sql/explain.html)
on a network-isolated Trino 484 coordinator. Only synthetic memory views were
eligible. An independent label guard vetoed planning on all unavailable
items. Attempts still count against the proposing path. The trial cannot
demonstrate production detection of unavailable facts or locations.

## Audit boundaries

- During initial setup the listener missed an event for a large source
  creation. That setup stopped before any provider request. A fresh
  coordinator loaded the same rows in chunks of at most 450, with UNION ALL
  in the scoped view. Only the complete setup is used for scoring.
- At call index 196 on the first restoration population the driver wrapped
  a distributed planning rejection. Validation had succeeded, then
  EXPLAIN returned NOT_SUPPORTED. No data read occurred for that proposal.
  The two probes were repeated once to persist the diagnostic codes. The
  same rejection was required and recorded as a planning failure. No
  additional proposal or change of answer was allowed. The archive covers
  completed setup and scored observations. It excludes those two interrupted
  probes and the abandoned setup.
- Rejected preflight text was discarded. The ledger records digests, reasons
  and revision flags. Replay verifies the pinned records, scheduled requests,
  charges and retained proposals. It cannot reconstruct a discarded text
  from its digest or independently recompute that text's eligibility.
- One paid generation per initial question and path gives no independent
  estimate of generation repeatability. Per-seed scores below measure how
  the same draft behaves on changed data. Repeated reads and revisions add
  no questions to the denominator. The earlier [guided study](../guided-events/README.md)
  has separate evidence on generation variability.

## Coverage, latency and cost

| Path | Archive / 32 | Restorations / 32 | Exact by seed, in table order | Calls | Median / p95 model ms | Median / p95 read ms | Est. EUR |
|---|---:|---:|---|---:|---:|---:|---:|
| Ontaix typed | 16 | 20 | 36, 36, 36, 36 | 93 | 1097 / 2449 | 126 / 243 | 0.262442 |
| Ontaix direct | 20 | 15 | 36, 35, 35, 35 | 81 | 1325 / 2000 | 110 / 214 | 0.230385 |
| LangChain | 22 | 23 | 45, 45, 45, 45 | 83 | 1243 / 2085 | 113 / 226 | 0.215721 |
| LlamaIndex | 21 | 23 | 45, 45, 44, 44 | 81 | 1214 / 2131 | 110 / 240 | 0.204636 |

Model times sum all calls per question. Read times are individual
successful scalar reads. Both exclude setup and planning. These timings
are descriptive and include local contention. The replay checks 2,325
distinct events including 676 integer reads. There were 1,280 observations
across the four paths and four populations, including all blocked attempts.
Both libraries returned 46 numbers. LangChain had 18 blocks, LlamaIndex
17 blocks and one false refusal. Native direct had 21 blocks, six false
refusals and one planner rejection.

## Five wrong candidate answers

Values are in seed order. The plan was unchanged across populations.

| Item | Expected | Returned | Fault |
|---|---|---|---|
| 30-20 | −2010, 5495, 14973, 10255 | 0, 0, 100, 0 | Ranked by room alone and sorted by date instead of ranking within each room and date |
| 30-31 | 17, 538, 603, 1790 | 140, 664, 1133, 2279 | Discarded earlier rows before matching their room to the selected event |
| 30-34 | 4, 12, 16, 34 | 15, 50, 90, 173 | Only tested for a hold, omitting later activity and the absence of a later check |
| 30-38 | 4, 8, 6, 14 | 3, 6, 5, 8 | Compared dates without the requested ID tie break |
| 31-11 | 0, 0, 0, 0 | 6, 47, 71, 120 | Counted both signs without enforcing the same magnitude and different days and bays |

Direct missed 31-25. Both libraries missed 30-35, and LlamaIndex also
missed 31-33. Exact vectors are in the misses sections of results.json.
The match on the first two populations for 31-33 illustrates why one dataset can
be misleading. All questions in this bank are now regression cases only.
Further work should check whether requested predicates and ordering
survive translation and measure how often a check would reject a correct
answer. A new qualifying comparison still needs an independent confirmation.

## Offline reproduction

From packages/engine with the project environment and the comparison
packages in the agreed location, run the following commands.

```powershell
.venv/Scripts/python.exe -B -m trial.shape_requests
.venv/Scripts/python.exe -B -m trial.shape_score
.venv/Scripts/python.exe -B -m pytest -q tests/test_dual_shape.py
```

The first two commands reconstruct actual library requests without
provider access. The scorer compares [setup](setup.jsonl),
[calls](calls.jsonl) and [read evidence](reads.jsonl) to the frozen inputs,
outputs and references. No saved SQL is executed by replay.
[Results](results.json) include per-question verdicts, paired wins and
losses, revisions, observed wrong answers, latency and token totals.
