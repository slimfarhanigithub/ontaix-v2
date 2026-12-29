# Blind questions on joined releases

20 December 2026 · T-001 · US-141 · Local Wave 0 trial

**The guided planner got 7 of 40 answerable questions right (17.5%).**
Each SQL library got 28 (70%) and native direct got 26 (65%). All four
identified all 12 missing facts. This changes the interpretation of the
[earlier comparison](../typed-analytics/README.md). The original typed
prompt reached 94.6% there. Guided reached 99% on a separate follow-up.
Both earlier sets used a known list of operations. The new questions
test a different mix. The guided planner cannot express most of them.
Keep the native engine default and the typed path experimental.

## What changed

We recorded a [protocol](protocol.md) before commissioning the question
sets. Two separate writers saw only business facts, without a list of the
engine's operations, its prompt, or any of the earlier questions. Each
authored 20 single-number questions and six gaps. They supplied Python
calculations for [collections](../../../../packages/engine/trial/blind_bins.py)
and [imaging](../../../../packages/engine/trial/blind_scans.py).
A third reader received the same facts and questions, without the Python
code, and supplied [SQLite calculations](references.json). Both references
agreed on all 120 expected figures and all 12 missing nouns. This is a
synthetic challenge with many compound questions. The proportions of
question types in customer use are unknown.

The source relations differ. Stops join to registered bins to obtain their
district. Imaging attempts join to registered manuscripts, then to charges
summed by attempt. Attempts without charges remain with zero cost. Multiple
charges must never duplicate an attempt. Orphans remain outside both views.
We verified the fields and every row of each view before the trial and
again before its scored reads.

| Source and seed | Registered | Events | Charge components | Released events |
|---|---:|---:|---:|---:|
| Bins 17681 | 64 | 325 | — | 294 |
| Bins 37633 | 107 | 500 | — | 451 |
| Bins 58631 | 171 | 926 | — | 809 |
| Manuscripts 17681 | 64 | 329 | 415 | 280 |
| Manuscripts 37633 | 107 | 547 | 693 | 481 |
| Manuscripts 58631 | 171 | 860 | 1,108 | 754 |

All paths saw the same [logical releases](releases.json). Each has the
nine fields of an event view. The authorized view performs the joins in
Trino. No path had to discover the joins or choose the correct cardinality.
The models received no table rows, expected answers or retrieved examples.

## Results

A correct answer had to return one integer matching both references on all
three populations. Every eligible question was included, even when the
system could not represent the operation. Refusals on available data,
blocked queries, wrong numbers and unusable replies all count against 40.

| Path | Exact /40 | Bins /20 | Imaging /20 | Wrong | Blocked | False refusals | Unusable |
|---|---:|---:|---:|---:|---:|---:|---:|
| Guided Ontaix | 7 | 5 | 2 | 1 | 0 | 30 | 2 |
| Native direct | 26 | 13 | 13 | 1 | 9 | 4 | 0 |
| LangChain | 28 | 15 | 13 | 2 | 10 | 0 | 0 |
| LlamaIndex | 28 | 15 | 13 | 2 | 9 | 1 | 0 |

All four paths returned the required missing noun on 12 of 12
unavailable requests. There were zero false acceptances. The evaluation
also used the known labels to withhold missing-fact proposals, even if a
path had accepted one. All 144 such observations across the three seeds
had no plans or reads. Production gap detection needs separate validation.

On the seven questions where every path returned a number, guided was
correct on six, all others on seven. Across the four paths only 31 of 40
questions had any exact answer. Choosing an existing correct reply with
the benefit of hindsight could reach at most 77.5% here. Achieving more
than 90% on 40 requires at least 37 exact answers. This rules out relying
on a selector alone for these recorded first attempts.

There were no planning, execution or result shape failures after admission.
Of the 28 blocks, 22 failed relationship validation and six failed the
one-aggregate check. The latter include three top-level maxima on 25-08.
No policy was relaxed. Valid SQL in a more permissive system could receive
a different score.

## What failed and what to build next

- **Separate missing facts from unavailable calculations.** The guided
  path described operations such as a prior event or an average by area
  as missing facts. Those facts are present. The calculation is outside
  its current language. A user should be told which limitation applies.
- **Preserve all requested predicates.** On 25-04 the guided plan counted
  every hold, giving 77, 126 and 208. The request was for accepted attempts
  with a hold. The correct counts were 29, 38 and 71. A single status or
  flag cannot represent their conjunction.
- **Make grouping and output units explicit.** On 25-16 both libraries
  counted matching combinations of manuscript, date and studio. The
  requested pairs were manuscript and date. One seed masked the difference.
  The other two returned 23 and 36 in place of 20 and 32.
- **Specify temporal direction.** On 24-17 all three SQL paths found an
  emptied stop followed by a blocked stop. The question required a blocked
  stop followed by an emptied stop. They gave 20, 40 and 63 in place of
  22, 42 and 82. The typed path refused. An explicit previous-event
  relation with a date and ID ordering would distinguish these cases.
  [Trino's window documentation](https://trino.io/docs/current/functions/window.html)
  describes the required ordering for lag and lead.

A separate reader assessed expressibility without seeing any replies.
Only six questions have an exact single selection across the full declared
field ranges. One more, 24-05, worked on the generated nonnegative data.
The selection used fee below one cent for a fee of exactly zero. The
released integer has no lower bound. A negative fee would also qualify.
We retain its numerical pass and disclose the dependency.

Two correct references, 24-06 and 25-24, were zero on every scored seed.
Removing both leaves guided at 7/38, native at 24/38 and both libraries at
27/38. The generated bin histories also span at most six days. Separate
[unscored checks](../../../../packages/engine/tests/test_blind_releases.py)
supply positive examples for both constant answers and test signed fees,
seven versus eight days, order on ties, two matching studios and the
status-plus-hold conjunction. They exercise the references only.

### Coverage of the current selection language

The reader grouped the remaining 33 answerable requests by the main
operation needed. Each request appears once. These are engineering
priorities drawn from this set. They do not predict the accuracy of
any proposed extension.

| Capability | Count | Question IDs |
|---|---:|---|
| Group conditions, exclusions and comparison of counts | 9 | 24-08, 24-16, 25-01, 25-05, 25-07, 25-15, 25-16, 25-23, 25-24 |
| Ordered events, intervals and runs | 8 | 24-17, 24-20, 24-21, 24-24, 24-25, 25-09, 25-20, 25-25 |
| Different grouping keys and nested summaries | 6 | 24-06, 24-10, 24-12, 24-14, 25-08, 25-11 |
| Combined filters, note checks and calendar extraction | 5 | 24-04, 25-03, 25-04, 25-12, 25-21 |
| Difference between conditional sums | 2 | 24-09, 25-13 |
| Compare an amount with the exact area average | 2 | 24-22, 25-19 |
| Distinct unordered pairs by day | 1 | 24-18 |

No path answered 24-18, 24-24, 24-25, 25-08, 25-19, 25-20 or 25-25
with a number. For 24-17 and 25-16 the only returned numbers were wrong.
Preserve all nine as regression cases. Use different questions for any
future comparison after changing the implementation.

## Timing, cost and verification

One first attempt per path and question used the same EU deployment
of `gpt-6-sol-2026-09-22`, with reasoning set to none and a 1,200-token
completion limit. We used the frozen guided planner from f4531fb and the
same [library integrations](../../../../packages/engine/trial/meter_peers.py).
These use [LangChain Classic](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
1.1.0 to generate a SQL statement and
[LlamaIndex Core](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
0.14.26 in SQL-only mode. This comparison concerns these integrations
under the same read policy. It cannot rank every possible configuration.

Times are median / p95 milliseconds. Provider time excludes planning and
execution. SELECT time covers admitted reads only. The mix of queries
differs substantially. Costs use the same estimated rates as the earlier
comparison and exclude infrastructure.

| Path | HTTP ms | Reads | SELECT ms | Tokens in / out | EUR |
|---|---:|---:|---:|---:|---:|
| Guided Ontaix | 794 / 977 | 24 | 92 / 164 | 36,124 / 972 | 0.0897 |
| Native direct | 1,031 / 1,316 | 81 | 101 / 202 | 30,560 / 3,476 | 0.1049 |
| LangChain | 924 / 1,348 | 90 | 105 / 184 | 24,580 / 2,922 | 0.0857 |
| LlamaIndex | 906 / 1,222 | 90 | 100 / 182 | 24,112 / 2,626 | 0.0815 |

The 208 calls cost an estimated EUR 0.3617 with no retries or cached
input tokens. The isolated Trino 484 instance was removed. Its 1,009
distinct events include 285 scored reads. The runner verified isolation,
provider region and concurrency separately. Stored events by themselves
cannot prove those conditions.

From `packages/engine` with both trial environments installed, run
`.venv/Scripts/python.exe -B -m trial.blind_score` to reproduce the
[per-question results](results.json) offline. It verifies hashes, generates
all four paths' requests, recomputes references, checks plans and receipts
and matches executed statement hashes. Replay never executes a saved
model proposal. No previous trial or production default changed.
