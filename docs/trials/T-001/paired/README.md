# Paired drafting study

19–20 December 2026, Paris. US-141. This is supplementary evidence for T-001.
The original discovery and drafting archives and the P1 decision remain separate.

The [comparison across 12 question sets](market.md) counts each question
once. It compares accuracy, unsupported guesses, speed and cost, including
what changed with verified fields and when three matching answers were wrong.

The [repair and inspection comparison](definitions.md) tests shared business
definitions and a single property description on 40 additional questions.
It includes rate denominators, missing values and line-break counterexamples.

The [fresh and frozen profile comparison](profiles.md) repeats those questions
with verified value examples, measures preparation and checks how often
identical native prompts lead to different answers.

The [equipment hire comparison](rentals.md) repeats 22 new questions on
the same records with and without six verified Boolean fields. It separates
unsupported SQL from correct refusals that missed the scoring format.

The [print-job comparison](press.md) tests three releases on a second
domain. It separates legitimate docket filters from unsupported account
substitutions and investigates the effect of a final line break.

The [packaging marks study](marks.md) tests whole-value and line matching
with a short instruction, verified conditions or both. It records when a
correct figure on a supported question coexists with an unsupported guess.

The [transit comparison](fares.md) tests that instruction in the native
system prompt. A separate set of fares shows why matching every original
population can still conceal a line-count error.

The [definition placement study](placement.md) rechecks the 12 native
false refusals and compares claims on a new release. It shows where
attaching a measure to a concept interfered with a direct sum.

The [single-aggregate comparison](scalar-scope.md) tests a change to
the handling of named measures and text on five sets. It separates
technical rejections from wrong answers and documents why the candidate
remains disabled despite higher accuracy on new depot questions.

## Protocol

We compared the Ontaix native path at 2ff694a with two open-source SQL drafting
paths, LangChain Classic 1.1.0 (Core 1.9.5) and LlamaIndex Core 0.14.26.
Each received the same question, synthetic catalog and common suffix in
[prompts.json](prompts.json). The framework outputs have an extra formatting
instruction so they can decline. No embeddings, source rows or answer keys
went to the provider. The two catalog fingerprints were b9c3c046d5060657
and e211e3aa94bd1f0b, using the first 16 hex digits of SHA-256 on the rendered text.

All calls used the same Azure EU deployment, reported model gpt-6-sol-2026-09-22,
reasoning effort none, 1,200 completion tokens at most and one request per draft.
We measured the HTTP round trip, excluding data retrieval, safety checks and execution.
We rotated starts by question in groups of up to three concurrent requests. Native
used JSON mode and the production factory with one attempt. The framework adapters
ran in a separate environment. We passed a read-only schema facade with Trino
dialect and a single release context to
[create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
and [NLSQLRetriever](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
in SQL-only mode. Both used their standard prompt templates. LangChain stop markers
were applied locally. We stripped formatting and only credited a framework refusal
with the REFUSE prefix and no SELECT or SQLResult in the response.

The first candidate added literal handling and entity grouping to the original draft
prompt. A shorter second revision was frozen before the confirmation questions
were opened. Development and validation contain 24 questions apiece and were
available for tuning. Each contains five arms. Candidate and revised calls on
earlier sets were run separately, so earlier timing is exploratory.
Confirmation and library each contain 18 new answerable questions and six
required refusals. The four paths each ran once in the forward pass and once
more in reverse question and arm order with the same model settings.
That gives 96 unique questions and 624 responses. Repeats measure consistency.
Only 48 questions were fresh to the second revision.

Each eligible draft faced the same release validator, a physical table allowlist
and Trino 484 plan validation before platform execution on three generated
populations. Native also checks the draft before returning it and hides rejected
SQL. That is why a native rejection is recorded as unavailable and some framework
rejections as out_of_scope. Both count as failures. A blocked query can include
an otherwise legitimate cross-table date filter. No reader permission was relaxed.
The comparison covers Ontaix-compatible drafting and excludes autonomous execution,
discovery, user authorization, production latency and complete managed products.

An answer must yield exactly one integer cell equal to the independent Python
reference on all three seeds. Correct declines require no SQL or failed response.
The original wording score also required every target term as a whole word with
an optional plural s. That test split mixed-case targets incorrectly in library
R01 and R02. We preserve every raw verdict and report a case-corrected measure
alongside it. Both wording scores miss synonyms and may accept extra false claims.
For example validation R03 can name the city on the wrong concept. A real decline
alone does not establish a correct explanation.

## Reproduction

From packages/engine with the project development environment active, run
`python -m trial.paired_benchmark` and `python -m pytest tests/test_paired_benchmark.py`.
This recomputes labels from recorded observations, checks source scope and regenerates
the reference counts. It makes no model or database calls. A content digest detects
changes to the archived observations. The verifier cannot authenticate a provider
or prove that a stored SQL response produced a stored value.

For an independent execution replay, load the two synthetic tables from each module's
`rows(seed)` in column order using its catalog JSON. The booking generator is shared
by market_fixture, market_holdout and market_confirm. The fourth module is
market_library. Use the seeds defined in trial/paired_benchmark.py. Use a disposable
Trino 484 instance, SQLGlot 30.41.0 and Trino Python client 0.341.0. Restrict the
reader to those two tables. Check every SQL statement against the release and the
[Trino plan](https://trino.io/docs/current/sql/explain.html) before a read. Only
replay entries with observations. Never execute arbitrary archive contents directly.
The stress file holds a separate replay on three populations with reordered events,
repeat scans and lookalike keys. Identical SQL shares an execution within one
population. This check is outside the original score. Across 867 stress values
only the original development A14 missed (166, 165, 165 against 33, 27, 35).

## Results

| Path | Fresh answers /36 | Repeat /36 | Required declines /24 | Case-corrected terms /24 | Original score /96 | Case corrected /96 | Median HTTP | Estimated token cost (EUR / 96 requests) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native revised | 32 | 32 | 24 | 19 | 79 | 83 | 1,000 ms | 0.1783 |
| LangChain | 31 | 31 | 24 | 20 | 78 | 82 | 859 ms | 0.1450 |
| LlamaIndex | 29 | 32 | 24 | 19 | 76 | 80 | 875 ms | 0.1420 |
| Native original | 28 | 29 | 24 | 21 | 74 | 78 | 1,000 ms | 0.1926 |

The revised prompt matched every scalar the original got right on both fresh
passes and recovered seven across them. On the first pass its four gains over
native, one over LangChain and three over LlamaIndex give two-sided exact
paired p values of 0.125, 1 and 0.25 respectively. Questions share schemas
and patterns. The samples do not establish superiority. Repeats are correlated.
The revised prompt named fewer required terms than the original. The benchmarks
measure two small synthetic domains. An in-app proof on production-like releases,
fresh discovery and authorization tests remain open. No P1 or P2 promotion.

Opening examples include the original A14 population-wide HAVING, which counted
198, 185 and 198 bookings against 41, 36 and 48 expected. The revised path
returned all three targets. In the first library pass LlamaIndex counted unmatched
member numbers on A15. In the repeat LangChain did so. On both passes revised
native failed booking A12 and A16 and library A12 and A17. Cross-table calendar
equality needs separate policy and data-plane review. Keep ambiguous comparisons
blocked. For validation R03 check that the missing city refers to the scan.

We paid attention to the cost of the same workload. The estimate across all
624 requests is EUR 1.103 for 323,135 input and 36,204 output tokens. Rates
in EUR per million tokens from T-001 were 2.187685 uncached input, 0.218769
cached input and 10.938426 output. This excludes hosting, readiness and retries
outside this study. Verify charges against the invoice. The local Trino reader
was restarted after memory pressure. The unfinished repeat and stress executions
were rerun in full from the frozen drafts without additional model calls.

## Follow-up native checks

The [separate follow-up](follow-up.json) keeps all three later runs on the same
96 questions. Every accepted answer had to be exact on three populations. These
are regression checks after the blind comparison. No framework results changed.

| Prompt and limit | Exact answers /72 | Declined /24 | Case-corrected terms /24 | Calls | Estimated EUR |
|---|---:|---:|---:|---:|---:|
| Compact from the original study, one request | 68 | 24 | 19 | 96 | 0.1789 |
| Safety clarification, one request | 66 | 24 | 19 | 96 | 0.1858 |
| Selected wording, one request | 67 | 24 | 21 | 96 | 0.1860 |
| Selected wording, factory default of up to three requests | 69 | 24 | 21 | 104 | 0.2051 |

The first clarification lost validation A14 and confirmation A13. Their nested
correlated subqueries passed TYPE VALIDATE and failed in Trino with NOT_SUPPORTED.
An EXPLAIN with a distributed JSON plan caught both without running them.
The trial adapter now requests that plan for statements with multiple SELECT
tokens. A replay of 226 proposals with 119 distinct such statements rejected
exactly those two. Only the known unsupported-correlation error can trigger
a correction from this second check. An unavailable or malformed response
stops the trial draft. This does not change the application's data plane.

The selected prompt (SHA-256 prefix df7d096ab26b536e) limits casts to mixed
integer and text joins, requires explicit event evidence and permits extrema
only when they answer the question. It recovered both unsupported shapes with
conditional aggregation. It lost validation A13 on the single pass. We chose the
explicit ambiguity and key rules and the more accurate explanations despite one
fewer exact answer than the compact version in the one-attempt regression.
The answerability-only prompt, approved bindings and retry cap did not change.

The default run used newly generated responses. Validation A13 passed on the first
try. Only confirmation A16 recovered on a correction, grouping by reference and
calendar month on its third attempt. Confirmation A12 and library A12 and A17
remained unavailable after three attempts. Median summed HTTP time was 1,063 ms.
All 207 scalar observations in this run were correct. These measurements do not
establish the full application latency or the cause of each rejected native draft.

## Blind manufacturing comparison

On 20 December the selected draft instructions stayed fixed while an independent
generator produced 24 new questions, 784 machines and 3,045 inspections over three
populations. The [archive](manufacturing.json) stores the catalog, seeds and all 96
observations. The prompt fingerprint is df7d096ab26b536e and the synthetic release
fingerprint is d8ee64e6716d3bcf. The original prompt is the control. Each path
made one request per question with the same deployment, templates and budgets as
the first study. The reader used the stronger distributed plan check for all four
paths. Compare within this set. These are different questions from the prior study.

| Path | Exact /18 | Without A18 /17 | Required declines /6 | Median HTTP | Estimated EUR /24 |
|---|---:|---:|---:|---:|---:|
| Selected native | 16 | 15 | 6 | 1,140.5 ms | 0.05166 |
| LlamaIndex | 16 | 15 | 6 | 977.0 ms | 0.04177 |
| Original native | 15 | 15 | 6 | 1,094.5 ms | 0.05373 |
| LangChain | 14 | 14 | 6 | 953.0 ms | 0.04161 |

The reference for A18 excludes machines with a deferred inspection in 2025.
The words “but none in 2025” can also mean no inspections at all that year,
the interpretation chosen by original native and LangChain. The official result
retains the original key. The sensitivity column removes the question for every
arm. Fewer than twenty answerable questions cannot establish market leadership.

Selected native A10 and LangChain A09 grouped without an outer scalar. In the
record the null markers denote a result that failed the single-integer requirement.
LlamaIndex A16 counted machine-date pairs and overcounted distinct machines. Selected
native A11 had no usable draft for failures on the latest inspection date.
No path solved A11. These failures remain open. No tuning used the manufacturing results.
Run `python -m pytest tests/test_manufacturing.py` from packages/engine
to verify the archive against the independent counting functions.

## One aggregate per question

On 20 December 2026 the native T-001 runner began asking for a single aggregate
explicitly. Normal Ask retains its tabular contract. Each attempt goes through the
release validator. The trial then inspects the resolved outer query before planning.
A grouped outer result, extra output columns, or an unsupported formula triggers
fixed feedback within the existing attempt cap. It never grants access or establishes
a missing business fact. Per-entity groups and event comparisons remain available
inside subqueries. Trino documents the difference between
[aggregation](https://trino.io/docs/current/functions/aggregate.html)
and [window results](https://trino.io/docs/current/functions/window.html)
(accessed 20 December 2026). Only execution can verify a finite numeric cell.
A single cell can still count the wrong thing.

The offline check replayed 710 SQL proposals from the main comparison, the native
follow-ups and manufacturing. Release checks blocked 24. The new check retained
all 675 previously correct statements and caught three of eight wrong-value
statements. One earlier rejected plan and both execution failures also passed the
shape check. The new check makes no claim about those other stages.
There were no observed false rejections among these 675 correct statements.
Queries outside the supported aggregate grammar can still be valid SQL.

For the known manufacturing A10 failure, we replayed the exact original SQL and
requested one live correction. It took 1,266 ms of additional model time. The
correction summed once per machine and matched each expected value on the three
original populations and three new ones. The old failure remains in its archive.
This targeted repair is separate from the fresh comparison.

### Unseen aggregate questions

An independent set added 16 one-number questions and four missing-data requests.
The three populations contained 739 machines and 2,878 inspections. The model
and catalog fingerprints, single-attempt limit, release checks, planning and
timing conventions match the manufacturing comparison. The first-pass experiment
reused the selected native prompt without adding hints from the answer key.
The trial screened the resulting drafts separately. No eligible draft in the new
set triggered a shape correction. No fresh improvement can be inferred.

| Path | Exact /16 | Required declines /4 | Median model time | Estimated token cost for 20 requests |
|---|---:|---:|---:|---:|
| LangChain | 14 | 4 | 984.5 ms | EUR 0.03654 |
| LlamaIndex | 13 | 4 | 1,000 ms | EUR 0.03536 |
| Selected native | 12 | 4 | 1,133 ms | EUR 0.04312 |

Native returned no usable draft for A03, A04 or A09. These require explicit ordering
or tied latest dates. LangChain and LlamaIndex failed release checks on A02 and
planning on A09. Native and LlamaIndex counted qualifying machine-date pairs on
A10 (28, 44, 40), where the requested distinct-machine counts were 27, 42, 36.
LangChain answered that question correctly. This small, targeted experiment favors
LangChain. It does not measure discovery, user permissions or end-to-end app speed.

The [separate observations](aggregates.json) include 60 proposals and the earlier
A10 repair. From packages/engine, run
`python -m pytest tests/test_single_aggregate.py tests/test_aggregate_replay.py`.
The tests regenerate reference numbers, replay the release and shape decisions,
and verify the recorded outcomes without making new service calls.

## Counting entities across dates

20 December 2026, Paris. **Keep the selected native prompt.** The event guidance
recovered two answers on the new visit questions but lost a previously correct sum.
It added 164 input tokens to every request. On visits its estimated cost rose 17%
across both passes. Three disagreements on 16 answerable questions give little
evidence of a general advantage. Both competing frameworks were cheaper and
had lower median model times here. Neither was consistently more accurate across
this and the [preceding experiment](#unseen-aggregate-questions).

### What changed

We compared the native scalar trial at 2cd68bb (`final`) with an experimental
prompt (`events`). It distinguishes counting entities from counting dates,
selecting a single event from keeping all ties, and adding a value once per
entity from adding distinct amounts. The instructions draw on Trino's
[aggregate functions and filters](https://trino.io/docs/current/functions/aggregate.html)
and [window ordering](https://trino.io/docs/current/functions/window.html).
The [Databricks Genie evaluation guidance](https://docs.databricks.com/aws/en/genie-agents/concepts)
also separates benchmark questions from instructions. Sources checked 20 December
2026. We did not run Genie. No application defaults or original scores changed.

We used the [protocol above](#protocol) with one attempt. The model, release
text, question, scalar requirement and three test populations were common to
all paths within a comparison. Native used the opt-in aggregate check before
planning. Framework drafts went through the release and planner checks with
result shape checked at execution. Each path needed one integer matching
independent Python calculations on **all three** populations. All 200 calls
returned HTTP 200. No data rows or reference answers were sent to the model.

We reran both native variants on 20 known machine questions. A second author
prepared 20 new site and visit questions. The first visit pass used all four
paths. The repeat reversed question order and the list of paths before rotating
the starting position. It used the same questions and records again. This gives
40 unique questions, including 20 new ones. The repeat tests stability and
cannot increase the number of independent questions.

### What the engines returned

Each row covers 16 answerable questions and four missing facts. Every path
declined all four and named each missing fact. None explicitly refused an
answerable question. A rejected or unavailable draft still earned zero.
Wrong includes an executed result with the wrong shape. Unavailable includes
native rejections and proposals blocked by the release. Times are median HTTP
round trips over 20 calls, excluding checking and execution.

| Questions | Path | Exact /16 | Wrong | Unavailable | Median ms | Estimated EUR /20 |
|---|---|---:|---:|---:|---:|---:|
| Known machines | Selected native | 12 | 1 | 3 | 1,172 | 0.04351 |
| Known machines | Event guidance | 15 | 0 | 1 | 1,203 | 0.04989 |
| New visits | Selected native | 13 | 0 | 3 | 1,172 | 0.04177 |
| New visits | Event guidance | 14 | 0 | 2 | 1,163.5 | 0.04918 |
| New visits | LangChain | 12 | 2 | 2 | 1,046.5 | 0.03310 |
| New visits | LlamaIndex | 10 | 3 | 3 | 1,000 | 0.03308 |
| Repeat visits | Selected native | 13 | 0 | 3 | 1,188 | 0.04194 |
| Repeat visits | Event guidance | 14 | 0 | 2 | 1,234.5 | 0.04897 |
| Repeat visits | LangChain | 10 | 3 | 3 | 945.5 | 0.03327 |
| Repeat visits | LlamaIndex | 10 | 4 | 2 | 1,109 | 0.03376 |

At the token rates above, 112,454 uncached input tokens and 14,852 output
tokens cost an estimated EUR 0.40847. This excludes infrastructure and describes
the tested configurations only. The comparison measures SQL drafting. Discovery,
governance, certified metrics and deployed commercial products need separate tests.

### Where answers differed

- On machines the guidance recovered both ID tie-breakers (A03 and A04). It
  counted 27, 42 and 36 machines at A10, where the control counted 28, 44 and
  40 machine-date pairs. Both missed A09, the sum for machines whose inspections
  on the latest date all passed.
- The visit populations contained 701 sites and 2,718 visits, including 234
  unmatched visits. A site must have a parent record. A09 counts all visit
  records in the date range regardless of outcome, one interpretation of
  “took place”. Both native paths and both frameworks passed A09 on both runs.
- The guidance recovered A11 (only Missed on the latest date) and A15 (a
  completion on every visit date). It failed A08 (sum rent once per qualifying
  site) on both passes. No path answered A06 correctly. That question counts
  distinct sites with multiple visits on one day.
- Both frameworks ordered A13 by date and ID correctly but included unmatched
  references as sites. The repeated LlamaIndex A11 returned groups instead of
  a single count. Its three null entries mark that shape error.

### An answer that matched by coincidence

The first LangChain A11 query omitted the site check. Each original unmatched
reference had a mix of outcomes on one date, so none met the condition. We
added one Missed visit for an absent site to each population. The correct
answers stayed at 41, 23 and 30. The same SQL now returned 42, 24 and 31.

We tested all 19 numeric proposals for A11, A13 and A14 on the changed data in
Trino 484. Twelve originally matched. Only that A11 changed from right to wrong.
Four already wrong A13 answers increased by one. An independent SQLite check
reproduced all 57 values. The first-pass score above retains the original credit.

[Recorded prompts, releases, questions, observations and stress results](events.json)
are separate from the primary trial. In `packages/engine`, run
`python -m trial.event_comparison` and
`python -m pytest tests/test_event_comparison.py`. They regenerate the expected
counts, check the frozen records and recompute scores without sending requests
or executing archived SQL. These checks cannot reproduce live service timings.

## Rounded rates and one correction

20 December 2026, Paris. **LangChain led on this set**, answering all 20 numeric
questions on the first attempt. LlamaIndex answered 18 and selected native 16.
Giving native one ordinary correction raised its count to 18. The experimental
correction reached 19 but supplied a wrong fee total where the ordinary path
withheld the answer. Keep the existing correction instructions.

### Changes and controls

The opt-in scalar check now accepts one-argument `FLOOR`, `CEIL` and `CEILING`
around supported numeric aggregates. The previous check rejected all 15 valid
test cases before planning. The revised check retained all 15. Trino 484 also
returned 18 expected values including negative inputs. Precision and date-unit
arguments remain unsupported. The release checker and planner still apply.
The change follows [Trino's mathematical functions](https://trino.io/docs/current/functions/math.html)
(checked 20 December 2026). Ordinary grouped requests are unchanged.

The independent parcel challenge covers 597 parcels, 2,968 scans, 261 unmatched
scans and 155 missing promises across three populations. It includes ordinary
counts, fees, rates and opposing directions for date and ID ordering. We checked
all 60 numeric references against independent SQLite calculations. All three native
rate drafts used `FLOOR` and matched all populations. This shows that the new check
retains these valid proposals. We did not measure what the previous check would
have recovered on subsequent attempts.

The [frozen protocol and records](parcels.json) use the [same model and framework
versions](#protocol) and scalar requirement as the visit comparison. The common
release fingerprint was `532e477f9d4ff8c1`. A single finite, mathematically integral
number had to equal the reference exactly on all three seeds. Every first-pass
path declined the four unsupported requests and named all four gaps. None
declined an answerable question. Rejections count as unavailable.

**Recording failure.** The first A13 batch of three requests could not be saved
because a decimal confidence value failed JSON serialization. We retained the
previous 36 records, fixed the recorder and repeated that batch for all three
paths. The first A13 responses cannot be audited. Of 83 calls attempted, 80
were recorded, including 72 first responses and eight corrections. Their
41,065 input tokens and 6,462 output tokens cost an estimated EUR 0.16052.
The cost and timing figures exclude the three lost responses.

### First attempt on the same questions

| Path | Exact /20 | Wrong | Unavailable | Median model time | Estimated EUR /24 |
|---|---:|---:|---:|---:|---:|
| LangChain | 20 | 0 | 0 | 1,038.5 ms | 0.04234 |
| LlamaIndex | 18 | 1 | 1 | 953 ms | 0.04105 |
| Selected native | 16 | 0 | 4 | 1,070.5 ms | 0.05160 |

LlamaIndex A14 failed the release check. Its A16 grouped by parcel and scan date,
then took one group, returning one on each seed against 70, 53 and 85.
Native stopped A13
for grouping at the outer level, A14 at planning, and A15 and A18 at release
validation. These four decisions alone triggered the follow-up.

### Native correction on the same four rejected drafts

Each variant reused the original response and identical feedback. We alternated
which variant ran first. The experimental variant changed only the system prompt
of the second attempt to the event guidance above. No variant saw reference
answers or retried an accepted but incorrect proposal. Cost and time below
include both calls on the four affected questions. Other questions use their
original calls. Times sum model HTTP round trips per question, excluding
planning and execution. The paths share the first pass, so their costs cannot
be added.

| Correction | Exact /20 | Wrong | Unavailable | Median over 24 | Median on four corrected questions | Estimated EUR /24 |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 18 | 0 | 2 | 1,070.5 ms | 2,610.5 ms | 0.06438 |
| Event guidance | 19 | 1 | 0 | 1,070.5 ms | 2,492.5 ms | 0.06435 |

Both recovered A13 and A14. Standard produced no usable A15 or A18.
Event guidance recovered A18, which needs the highest scan ID on the earliest
date. It used the same ordering for A15, which needs the lowest ID on the latest
date. The wrong totals were 43,025, 37,850 and 41,900 cents. The correct totals
were 46,450, 34,975 and 61,425 cents. There was no matching two-attempt trial
of either framework.

### Rate precision on separate populations

An independent check selected three additional seeds where rounding to one
decimal place before rounding down could inflate a rate by one. For example,
97 of 182 gives 532.967… per thousand. Trino returned 532. The expression
`1000.0 * CAST(97 AS BIGINT) / CAST(182 AS BIGINT)` had type `DECIMAL(38,15)`
on this server. All nine original rate drafts matched on all three new
populations (27/27). Replacing just `1000.0 *` with `1000 *` in a
separate diagnostic also matched 27/27. No archived SQL was changed. This does not establish
precision for other types or server configurations.

From `packages/engine`, run `python -m trial.parcel_comparison` and
`python -m pytest tests/test_rate_rounding.py tests/test_parcel_comparison.py`.
The tests check the trigger for each retry, the user prompt digest, cumulative
usage and preserved results. The offline A14 check supplies the recorded planner
decision. No archived SQL runs during these checks.
