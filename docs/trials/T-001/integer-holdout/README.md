# Blind comparison on three new domains

21 December 2026 in Paris. **All three paths tied at 25/27 (92.59%).**
Ontaix exceeded 90% on this set and failed the requirement to beat both
peers. All three produced 25 correct figures on every population, withheld
two answers and correctly declined all six unavailable requests.
**No qualification or promotion.** The previous
[46/64 study](../scoped-holdout/README.md) remains separate. The
question sets differ, so the score difference cannot be attributed
to the new path.

## First attempts

| Path | Kiln steps | Consignments | Bicycle sessions | All numerical | Declines on unavailable | False acceptances |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix native | 9/9 | 8/9 | 8/9 | 25/27 | 6/6 | 0 |
| LangChain | 9/9 | 7/9 | 9/9 | 25/27 | 6/6 | 0 |
| LlamaIndex | 9/9 | 7/9 | 9/9 | 25/27 | 6/6 | 0 |

All paths answered the 24 commonly executed questions correctly.
For each peer Ontaix won once and lost once. The two-sided exact
paired test gives p = 1. Each path's illustrative 95% Wilson interval
is 76.6% to 97.9% if questions were independent. Shared domains,
prompts and model limit that interpretation. Six populations stress
each answer and do not increase the question count.

| Question | Native | LangChain | LlamaIndex |
| --- | --- | --- | --- |
| 39-02, district balance range with empty districts | Correct | Join veto | Join veto |
| 39-03, tied winners across several quays counted once | Closed value veto | Closed value veto | Closed value veto |
| 40-03, best signed rate and a separate total | Join veto | Correct | Correct |

These are all the misses. The categories come from the guards.
A discarded response has a digest and a category. Its exact SQL and
cause cannot be reconstructed. The blocks count as abstentions.
Each path had zero wrong numbers, nulls, invalid shapes, false refusals,
unusable replies, planner failures and read failures. Each produced
150 correct first-pass cells out of 162 required. The
[case results](results.json) include every verdict and per-domain count.

Cobalt (38-10) and Calder (39-10) were caught locally by the shared
location check on each path. The provider correctly named the missing
electricity, insured value and wages, and the unavailable Museum station
(40-10) on each path. The study also blocks planning and execution on
unavailable requests using hidden support labels after recording attempts.
Across the 18 pairs of a question and a path, six stopped locally and
12 reached the provider. None produced a numerical proposal or reached
planning. Six cases per path cannot establish a rare error rate.

## Repeats and costs

Each path reproduced the first verdict and all six numbers on each of
38-05, 39-01 and 40-01. Three numeric pairs per path, zero paired vetoes
and zero wrong or invalid cells. Repeats never replace first attempts.
Only one repeat used identical SQL text (LangChain on 40-01).
All but 27 of 11,369 repeat input tokens were cached.

| Pass | Path | Calls | Input / cached | Output / reasoning | Model median / p95 ms | Read median / p95 ms | Estimated EUR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | Ontaix | 31 | 41381 / 0 | 8884 / 3854 | 3053 / 8065 | 59 / 160 | 0.187706 |
| First | LangChain | 31 | 37987 / 0 | 7390 / 2726 | 2352 / 6827 | 56 / 123 | 0.163939 |
| First | LlamaIndex | 31 | 37708 / 0 | 6828 / 2527 | 2465 / 6960 | 56 / 122 | 0.157181 |
| Repeat | Ontaix | 3 | 4018 / 4009 | 1085 / 537 | 3558 / 7618 | 75 / 156 | 0.012765 |
| Repeat | LangChain | 3 | 3689 / 3680 | 811 / 308 | 3171 / 3542 | 74 / 129 | 0.009696 |
| Repeat | LlamaIndex | 3 | 3662 / 3653 | 952 / 465 | 3610 / 5675 | 67 / 148 | 0.011232 |

Cached tokens are included in input and reasoning tokens in output.
Model time covers each paid request. Read time covers each answer query.
These measurements exclude setup and planning and do not measure app
latency. The three repeat p95s use only three calls each. No first-pass
input was cached. Native had the highest first-pass median and cost.

The [call ledger](calls.jsonl) has all 102 settlements with no retries.
The uncached input, cached input and completion rates were respectively
EUR 2.187685, 0.218769 and 10.938426 per million. The rates give estimated costs. The added cost was EUR 0.542517909253. Peak exposure
including pending calls was EUR 0.575144166272 against EUR 0.84.
The series reached EUR 10.843443620150 of EUR 12. The remaining
EUR 1.156556379850 does not guarantee two fresh studies. Check all
later ledgers and reserve full exposure before dispatch.

## Reproduction and limits

Candidate and [decision](../precise-integers/prospective.md) were frozen
at bd6c00a before question writing. Preparation at f973f67 fixed the
questions and references. The [manifest](freeze.json) pins the harness,
scorer with its three digest placeholders, and verified setup before calls.
A numerical question passes only if the answer is the correct single
integer for each of **all six** independently scored populations.
Testing SQL on multiple populations helps detect accidental matches
([Zhong, Yu and Klein](https://arxiv.org/abs/2010.02840)). Equality on
these inputs still gives no guarantee on unseen distributions.

Three independent writers received one release each and wrote
[33 questions](questions.json). Two further independent authors
implemented [Python](../../../../packages/engine/trial/integer_reference.py)
and [SQLite](references.json) references. A separate data author built
[18 deterministic inputs](../../../../packages/engine/trial/integer_population.py).
The authors of the data and references saw only the task rules, releases
and questions. Independent review found no material ambiguity. All 162
numerical reference pairs agreed. Each numerical answer had at least
four distinct values over the six populations.

| Release | Empty | Sparse | Boundaries | Signed dates and ties | Dense | Further stress |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 38 Kiln steps | 0 | 4 | 11 | 17 | 360 | 237 |
| 39 Consignments / entries | 0 / 0 | 3 / 3 | 8 / 36 | 7 / 10 | 54 / 360 | 70 / 237 |
| 40 Bicycle sessions | 0 | 4 | 17 | 20 | 360 | 237 |

These are projected counts. The raw populations include excluded
locations and, for consignments, inaccessible parents, their entries
and orphans. All projected rows matched on the isolated source
before dispatch and again before each population's answer reads.

The opt-in native draft_integer competed against LangChain Classic
1.1.0 [create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
and LlamaIndex Core 0.14.26 [NLSQLRetriever in SQL-only mode](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/indices/struct_store/sql_retriever.py).
Each used its own request and response format with the same scope,
question, calculation guidance, prechecks, permitted compilers,
authorization, planning and single-call opportunity. All 102 real
templates matched the frozen fingerprints. All paths used the same
approved EU gpt-6-sol-2026-09-22 deployment at low effort. The largest
input and output were 1,398 and 940 tokens under limits of 5,000 and
1,200. No tools or repair calls. All 84 accepted numerical proposals
used SQL directly. No ranking or ratio rewrite affected these scores.

The [setup](setup.jsonl) and [reads](reads.jsonl) verify 2,017 distinct
Trino 484 events, including 289 setup events and 504 answer reads.
Each read required [validation and a distributed plan](https://trino.io/docs/current/sql/explain.html)
on the isolated memory source. The transport converted 54 exact integral
DECIMAL cells after verifying their column types and retained the
original text and type. The coordinator was stopped. No client data
or source rows went to the provider.

This tests one constrained task using two logical shapes, one deployment
and a shared executor. It does not evaluate arbitrary analytics, overall
market leadership or the ordinary Ask path. Keep all questions as
regressions. Next test percentage arithmetic close to thresholds and
ranking across groups. Require an unchanged candidate to qualify twice
on independent unseen data before a readiness claim.

From packages/engine, the first two commands use only local archives.
The last also rebuilds the two peer templates in the trial environment.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_integer_holdout.py tests/test_integer_controls.py tests/test_integer_replay.py
.venv/Scripts/python -B -c "from trial.integer_score import report, replay; print(report(*replay(peers=False))['meters'])"
.venv/Scripts/python -B -m trial.integer_score
```
