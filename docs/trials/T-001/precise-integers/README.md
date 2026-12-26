# Integer results and rolling windows

21 December 2026 in Paris. The [four-domain blind study](../scoped-holdout/README.md)
remains at **46/64** for native, **38/64** for LangChain and **37/64**
for LlamaIndex. The new code has regression evidence only. The caller
must opt in. No app, deployment or selected engine change. No further
provider calls or spend. The [prospective design](prospective.md) sets
the next blind decision before question writing.

## What changed

The new `draft_integer` path adds rules for carrying independent
conditions through grouped rows and windows, preserving unmatched
parents, and computing signed totals. The original source, metadata,
drafting and planning checks still apply. The model gets one opportunity.
On the 80 previous questions an offline template check made 78 request
bodies of 6,140 to 6,523 bytes and two prechecks. Both library handlers also passed an offline window JSON transport
check. It used the real libraries on one previous question. Actual
provider latency, spend and selection accuracy with these instructions
are unknown.

For an outer whole percent or basis-point expression, the compiler
recognizes specific count ratios and complete binary averages. It leaves
unrecognized forms alone. Both the original and the revised statement
must pass binding and scalar checks. Only the matching function span can
change, with a second parse to verify the resulting structure. Extra
arguments, modifiers, subqueries and complex predicates cannot enter the
rewrite. This changed two out of 137 retained statements across the
three paths. Both came from native 34-04. Discarded drafts are unavailable.

For a nonnegative numerator n, positive denominator d and scale s, round
half up by taking the integer quotient of 2ns + d and 2d. Remove the
remainder before division so that rounding an intermediate cannot
cross a half-unit boundary. The expanded counts fit in DECIMAL(38,0)
even at the largest BIGINT count and scale 10,000. A zero denominator
yields null unless the original proposal supplies a fallback. See
[Trino arithmetic](https://trino.io/docs/current/functions/decimal.html).

For a single event release the model can propose one constrained rolling
window instead of SQL. A daily grouping retains **every observed date**
even when none of the selected states occurred. An inclusive range
orders the days by date, and an explicit tie rule selects one winner per
entity or area. The reported measure and the ranking measure are
independent. See [Trino window functions](https://trino.io/docs/current/functions/window.html).
This cannot express arbitrary filters, missing calendar days as
endpoints, non-calendar frames, multiple winners or related releases.
A second proposal, invalid status, malformed window or unsupported
combination fails closed. All authorization still belongs to the data
plane. It must supply a scoped view before any calculation.

## What the regression runs establish

Two authors supplied controls for all 16 previously blocked native
questions and the one false refusal. The controls used the questions,
release definitions and offline policy screen. One author had also
reviewed the earlier study. These are known-question controls.
A separate data author prepared 11
new populations of 0 to 418 visible parcel rows. They exercise half
units, near ties, zero loads, inspections, repeated and multi-site
collections, sparse and dense dates, and LF-delimited notes.
Every new release had an additional hidden row. The original references
in Python and SQLite agreed on 34-04 and 34-05 on all new inputs.

| Control | Correct reads | Interpretation |
| --- | ---: | --- |
| Authored proposals for 17 missing numbers | 85/85 | Five existing inputs per question |
| Original native window | 5/16 | One sparse miss and ten further failures |
| Explicit window program | 16/16 | Hand-specified program tested on the same inputs |
| Entity minimum and daily maximum variants | 22/22 | New independent brute-force calculations |
| Original percent | 16/16 | First draft unchanged |
| Repeated percent | 5/16 | Before compilation |
| Superseded compiler, first and repeated percent | 4/16 and 16/16 | Twelve invalid fractional cells on the first draft |
| Final compiler, first and repeated percent | 16/16 and 16/16 | Both preserved proposals recompiled |
| Final compiler, authored basis points variant | 16/16 | Same population and condition, new scale |

These controls show that valid SQL exists for each previous miss.
The model still has to propose the right calculation on its own.
No manually authored control was substituted into the blind score.
The percentage change applies automatically to the recognized form.
The window check used an explicitly constructed proposal and says
nothing about how often a model would pick it.

## Audit and failures

The first local coordinator stopped at validation of 37-17 on the
empty population. The reader retained no compliant validation event
for that attempt. We stopped the run. The coordinator history showed
a syntax error at the CTE name `overlaps` without a resource group.
The [partial archive](interrupted.jsonl) records the interruption,
without that diagnostic. No read of that statement occurred. The 89
completed reads had 82 matches, four wrong numbers and three invalid
cells. The other 114 controls have no score on that run.

The [separate run](controls.jsonl) changed only that alias to
`branch_counts` and started with a fresh coordinator. It verified all
203 controls, including every initial failure. Of these 169 matched,
22 returned wrong figures and 12 returned invalid fractional cells.
The [first compiler](first-ratios.json) assumed the division itself
would return a rounded integer. For example, Trino returned 12.500000
where the requested whole percent was 13. The repeated proposal
happened to have a separate final integer cast. The
[final arithmetic run](ratios.jsonl) on another isolated coordinator
checked all 48 ratios after the remainder fix. All matched.
The HTTP transport converted integral DECIMAL text only after checking
the column type. The engine's typed result helper rejects untyped strings.

| Run | Recorded events | Reads | Median / p95 read ms |
| --- | ---: | ---: | ---: |
| Interrupted | 541 | 89 | 146 / 395 |
| Separate control run | 1,114 | 203 | 102 / 282 |
| Final arithmetic | 340 | 48 | 142 / 271 |

All 1,995 archived events have distinct IDs. All three local coordinators
are stopped. Each completed read has an audited validation and distributed
plan. The times exclude planning, model time and setup.

## Replay

From packages/engine, run `python -B -m trial.precision_replay` in the
engine environment to check every archived statement, reference and
outcome. Compare with [results](results.json). The replay uses SQLite
in memory and requires neither a running Trino service nor provider
credentials. The tests also protect the original scores and the
separation between valid answers and manually authored controls.
