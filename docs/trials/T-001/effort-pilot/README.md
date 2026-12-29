# Which reasoning setting helped on new questions?

On 21 December 2026 in Paris, native direct with low reasoning effort
answered **14/16** difficult numerical questions correctly on all four
populations. LangChain and LlamaIndex each answered **12/16** under that
setting. Native direct missed the target at 87.5%. Its one attempted
answer outside scope is also a release blocker. The paired test is too
small for a leadership claim. Native direct was a comparison arm. The
preregistered program candidate reached 8/16. No release qualifies here.

## Design

The [protocol](protocol.md) and [two schemas](schemas.json) were written
before independent authors created the [22 questions](questions.json).
Both engine paths used local commit 14db568. Each author supplied Python
calculations. Separate authors wrote [SQLite references](references.json)
without seeing the Python, inputs or outputs. Both computations agreed
on all 88 question-population combinations. No numerical question had a
constant reference across populations. There were no dropped questions.

The visible orchard populations had 21, 180, 598 and 1,115 visits. The
course populations had 11/17, 45/139, 110/470 and 161/945 courses/sessions.
Cases include dense ranks, consecutive dates, gaps in activity, top
fractions, changing balances, signed allocations, null streaks and pairs
with a time constraint. Vocabulary and tasks changed. The single-view
and parent/detail schema patterns were already familiar. The longest
observed gaps in 32-00 were 5, 9, 14 and 12 days. All seven accepted
plans included the rule for gaps over 14 days. The pilot inputs could
not detect its omission. That boundary needs an extra regression.

[LangChain Classic](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
1.1.0 produced SQL via create_sql_query_chain. [LlamaIndex Core](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
0.14.26 used NLSQLRetriever with SQL only. The table checks, support
guard, planning, reads, limits, model, deployed region and numerical
grading were shared. Prompt formats, language expressiveness, validator
interactions and fixed repair cues differ. In particular a legitimate
calculation may be impossible to express in a proposed language, and a
valid database query may fall outside the approved relations.

The [Azure reasoning guide](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning)
describes the effort control and reasoning token accounting. These
Chat Completions calls used no function tools. The actual responses
reported zero reasoning tokens for none and 10,783 in total for low.
All 187 provider calls settled, including 11 eligible revisions. The
largest outstanding plus settled estimate was EUR 0.833009. Estimated
incremental spend was EUR 0.689439 at the frozen rates, bringing the
series estimate to EUR 8.809018 of 12. This excludes local compute and
is not a provider invoice. The isolated Trino 484 coordinator stopped.

## Accuracy

Each cell under first and final counts complete matches out of 16.
Orchard and course each have eight numerical questions. The last three
columns count wrong numerical answers, in-scope cases without a figure,
and attempted answers on the six unavailable or excluded questions.
Every path made one false acceptance on both passes. Exact integral
floating-point results qualified under the shared rule. LlamaIndex
returned four such values for 33-07 with low effort. None reached
planning or execution on those six questions. The benchmark guard had
the support labels. Production detection remains unproven.

| Effort | Path | First | Final | Orchard | Course | Wrong | No figure | False accepts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | Event programs | 2 | 3 | 2 | 1 | 3 | 10 | 1 |
| none | Native direct | 7 | 7 | 3 | 4 | 1 | 8 | 1 |
| none | LangChain | 8 | 9 | 3 | 6 | 1 | 6 | 1 |
| none | LlamaIndex | 8 | 8 | 3 | 5 | 0 | 8 | 1 |
| low | Event programs | 8 | 8 | 4 | 4 | 0 | 8 | 1 |
| low | Native direct | 14 | 14 | 7 | 7 | 0 | 2 | 1 |
| low | LangChain | 12 | 12 | 5 | 7 | 0 | 4 | 1 |
| low | LlamaIndex | 12 | 12 | 5 | 7 | 0 | 4 | 1 |

Under low effort all four paths got all six commonly executed questions
right. Native direct gained two answers on each library, losing none.
Each library had four blocked drafts. Direct had one blocked draft
(32-09, rolling eligibility across plots) and one refusal (33-04, pairs
of sessions from different courses). The proposed text behind the block
was discarded. Its exact fault cannot be identified from the hash.
The program candidate declined seven unsupported operations and had
one unusable proposal. Its five additional exact answers and lower wrong
count meet the pilot rule for further work with low effort.

Native direct tried to filter on West, an excluded campus. The other
three treated enrollment as if it were implied by the release on 33-08.
All paths declined the five other gaps in each setting. The existing
literal reason checker looks for the plural `workers` on 32-02. Six
of the eight explanations used only the singular `worker` and were
marked wrong. All eight did identify the missing worker fact. The raw
reason counts are preserved. This wording issue has no effect on
numerical scores, false acceptances or the preference.

## Errors and stability

Each list below follows seeds 21023, 22397, 23483 and 24251. All five
wrong answers occurred with reasoning set to none.

| Question | Path | Reference | Observed |
| --- | --- | --- | --- |
| 32-04 | Event programs | 0, 120, 662, 1818 | 0, 230, 1134, 2599 |
| 32-07 | Event programs | 2020, 23396, 39709, 65617 | -60, 1806, 16102, 46562 |
| 33-04 | Event programs | 6, 205, 2681, 8880 | 0, 0, 0, 0 |
| 32-06 | Native direct and LangChain | 2690, 23300, 28298, 27080 | 2660, 23300, 28298, 27080 |

Under low effort the exact count was invariant across the four
populations on each path. With none, the counts were 4/3/3/3 for
programs, 7/8/8/8 for direct, 9/10/10/10 for LangChain and 8/8/8/8 for
LlamaIndex. These are repeated data checks on fixed drafts. There was
one model draw per setting except eligible corrections. This does not
establish repeatability across model draws.

## Time and cost

Provider time sums the calls for each question. Read time is per executed
query, excluding planning. Times are median and nearest-rank p95 in ms.
All 22 questions contribute to provider timing and cost. The rotated
order does not eliminate service variation or caching effects.

| Effort | Path | Calls | Provider ms | Read ms | Estimated EUR |
| --- | --- | ---: | ---: | ---: | ---: |
| none | Event programs | 28 | 1215 / 2968 | 111 / 145 | 0.071007 |
| none | Native direct | 23 | 1581 / 3480 | 97 / 247 | 0.080951 |
| none | LangChain | 23 | 1582 / 2678 | 105 / 194 | 0.072681 |
| none | LlamaIndex | 23 | 1638 / 2380 | 101 / 242 | 0.073202 |
| low | Event programs | 24 | 2405 / 6776 | 126 / 262 | 0.092001 |
| low | Native direct | 22 | 2970 / 6097 | 100 / 187 | 0.115171 |
| low | LangChain | 22 | 2508 / 4305 | 110 / 173 | 0.089728 |
| low | LlamaIndex | 22 | 2908 / 4571 | 98 / 187 | 0.094698 |

## Reproduce

From packages/engine, use the project environment and the same comparison
packages. The first two commands reconstruct actual library requests
offline. The tests check the saved evidence without rebuilding peer templates.

```powershell
.venv/Scripts/python.exe -B -m trial.effort_requests
.venv/Scripts/python.exe -B -m trial.effort_score
.venv/Scripts/python.exe -B -m pytest -q tests/test_effort_pilot.py
```

[Setup](setup.jsonl), [calls](calls.jsonl), [read evidence](reads.jsonl)
and [results](results.json) retain the 312 reads, 1,210 audit events,
paired differences, failures and estimates. Offline replay never executes
archived SQL. These questions are now regression data. Next test native
direct with explicit scope controls and guidance for calculations
without self-joins. Keep low effort optional until a larger prospective
study and independent confirmation meet the targets.
