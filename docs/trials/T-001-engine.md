# Trial T-001: The Engine Behind Our Interface

Question (trial T-001, story US-141, architecture section 7, ADR 0008): does NVIDIA Auto Ontology meet the five criteria of architecture section 7 on the reference data? If all hold it is kept; if one fails, the owner decides between keep and fix, discovery only, or the native implementation (D-186).

Every figure below was measured by the runs named with it (D-093). The records under `docs/trials/T-001/` include JSON results, event logs and study notes. The notes identify the dates and code baselines for studies that span several files. No figure here is an estimate unless it says so.

## Summary
The [grounded five-way study](T-001/grounded-five/results.md)
found Ontaix 0/15, LangChain 2/15, LlamaIndex 4/15, Haystack
and Pydantic AI 3/15 each. All 90 replies parsed, but each path
attempted all three unavailable facts. Native returned wrong figures
on five questions. Reject this candidate.

A [local constrained generation check](T-001/bound-operations.md)
parsed 9/9 replies and answered 3/9 correctly. It exposed 14 wrong
figures on 36 reads. This is a separate development check. The
five-way result below stands.

The [portable live study](T-001/portable-five/results.md) rejected
the prompt-only typed candidate. Ontaix scored 0/15, LangChain
3/15 and LlamaIndex, Haystack and Pydantic AI each scored 4/15.
The [131 correct authored results](T-001/portable-five/README.md)
did not translate into a single executable native proposal.

The [third live five-way comparison](T-001/group-five/README.md)
scored Ontaix and LangChain 3/15 and the others 2/15. Ontaix
delivered two numerical answers and one accepted refusal. The
group menu never opened. Every system overflowed on an additional
large sum. The previous figures stand. No candidate qualifies.


The [conditional group compiler](T-001/group-controls/README.md)
matched an independent calculation on 156 authorized reads. It covers
two-stage comparisons, repeated entities across days and empty parents.
It is an optional Trino compiler. The third trial did not route any question to it.

The [group ranking controls](T-001/group-ranking/README.md) verified
330 figures from authored plans on 66 populations. The optional
operations express both native abstentions from the integer study.
Two earlier SQLite expressions produced incorrect winners on new
stress inputs. Independent exact comparisons and Trino agreed.
There was no new provider run or change to the blind score.

The [scoped label checks](T-001/scoped-labels/README.md) traced projected
names through bound SQL. Of 56 authored templates, 14 legitimate collisions
were recovered and 22 previously accepted invalid predicates were blocked.
All 616 executed counts matched independent references. The 84 accepted
statements from the integer study were unchanged by this check.

The [shared comparison adapter](T-001/candidate-adapter/README.md)
matched all three installed handlers on 106 scripted cases per path.
The 96 preserved replies also passed the new checks. Across 18 new
populations and 18 earlier ranking inputs all 1,176 transfer reads were
correct, including 168 paired controls. The original two abstentions
per path remain misses. No provider calls or fresh blind evidence.

The [minimum contributor controls](T-001/contributors/README.md)
verified 228 results across seven releases. An authored plan matched
all five independent answers for the earlier meter case 36-11.
The optional operation has no new blind score.

The [shorter guide](T-001/concise-guidance/README.md) reduced
serialized size by 15.93% across the same 102 request templates,
with the largest at 7,382 bytes. We verified 522 offline messages
and 258 additional templates. No model cost or accuracy improvement
can be inferred from these checks.

The [entity ranking controls](T-001/entity-ranking/README.md)
verified 531 Trino figures across 59 populations. Authored plans
matched the ten archived reference values for 34-17 and 36-05.
All three handlers agreed on the scripted cases. No model selected
these plans. This is an opt-in compiler change only.

The [four-domain transfer](T-001/four-domain-transfer/README.md)
kept all 264 opportunities and tested 137 archived SQL drafts on
12 additional populations. First-pass counts stayed at 46/64, 38/64
and 37/64 for native, LangChain and LlamaIndex. One native repeat
was corrected. The window and decimal-average misses remain visible.

The [empty-set percentage checks](T-001/empty-percentages/README.md)
recovered 20 wrong figures on the retained LangChain repeat and 23
on a separate basis-point variant. Across 31 populations the other
retained percentage drafts still had five incorrect cells. The typed
window control matched all 31 targets. No blind score changed.

The [projected percentage study](T-001/projected-percentages/README.md)
corrected all five remaining percentage errors and four further
misses from eight additional populations. Six retained proposals
gave 234 correct figures for one known question. One additional
basis-point control improved. No new blind comparison was run.

The [filtered window study](T-001/filtered-windows/README.md)
recovered the LangChain draft on 34-00 across 47 populations.
The MAX_BY proposal on 36-10 still failed all 16 plans. The
audit retained every failure and missing response. All 535 reads
matched, including 378 additional controls. No blind score changed.

The [active-week study](T-001/active-weeks/README.md) verified 648
authored figures across 108 populations on seven releases. On 36-14
the original native refusal remains a miss. New rows exposed two
wrong figures in the first LangChain proposal. The largest of the
recent offline templates used 8,402 bytes. No new blind score.

The [exact mean comparisons](T-001/exact-mean-comparisons/README.md)
corrected seven wrong figures in the first LangChain proposal on
36-14, including five exposed by additional populations. All 405
further controls matched. The native first refusal is unchanged.
There was no new model score.

The [calendar transfer](T-001/calendar-transfer/README.md) preserved
all 264 archived opportunities on 76 additional populations. The
candidate answered 47/64 for native, 40/64 for LangChain and 36/64
for LlamaIndex. Two retained LlamaIndex statements overflowed on
four inputs. No new blind comparison or model spend.

The [integer products study](T-001/integer-products/README.md)
corrected twelve execution errors on two retained LlamaIndex
statements. The native veto on 36-11 remains. The optional
compiler preserved all other observed figures. No new blind score.

The [rate-spread regression](T-001/rate-spread/README.md)
exposed 14 wrong figures, an invalid cell and an overflow in the
three previously retained proposals. All matched on 27 previous
inputs. All missed at least two of the 16 additional inputs.
A separate exact control matched 43/43 and receives no model credit.

The [opt-in spread correction](T-001/exact-rate-spreads/README.md)
recovered all 16 misses in the three archived proposals for 36-19.
Each now matches on all 43 inputs. The 240 authored controls
included 22 failed final BIGINT casts, all outside its range.
No new blind score or model calls.

The [integer transfer](T-001/integer-transfer/README.md)
exposed four failures per path on wide signed inputs. Every
path passed 21/27 on the full stress set and 25/27 on the
common subset. All 75 physical read failures were overflows.
The exact answer fit BIGINT in 51 of them.

The [bounded supplement](T-001/integer-supplement/README.md)
varied all 27 numerical targets across 36 additional populations.
All three paths passed 25/27 with two original vetoes each.
All 1,176 reads matched the references. Both studies use known
questions. No new blind evidence or model cost.

The [wide sum regression](T-001/wide-sums/README.md)
recovered 60 failed observations in the previous opt-in path and
retained 1,060 correct figures on changed SQL. All three paths
now score 25/27 on the stress set. No improvement on either
original ranking veto for native. No new blind evidence.

The [four-domain regression](T-001/wide-transfer/README.md)
preserved every prior result across 264 opportunities. Seven
wrong figures and 27 planning failures remain visible. On the
[separate sum boundaries](T-001/sum-boundaries/README.md)
the optional compiler recovered 34 of 57 overflows, retained
87 correct figures and left 23 overflows in five statements.
No new blind evidence.

The [wide ranking controls](T-001/wide-rankings/README.md)
recovered 129 failed reads and retained all 656 correct figures.
Median read time rose from 57 to 79 ms. This checks only authored
area-rate plans. It changes no model veto or blind score.

The [derived sums regression](T-001/derived-sums/README.md)
recovered 23 overflows and preserved all 172 correct paired
observations across 117 scoped populations. Median read time
rose from 109 to 121 ms. No correction to the seven wrong
figures on 34-05. No new model score.

The [rolling eligibility controls](T-001/calendar-eligibility/README.md)
reproduced all 81 earlier hub figures under the chosen filters,
including all seven wrong answers. The explicit policies passed
513 authored controls. The model's interpretation remains untested.

The [execution controls](T-001/calendar-engines/README.md)
reproduced all 513 authorized calendar results in both DuckDB
and PostgreSQL, including fresh reverse-order repeats.
These are data-plane tests. Keep language frameworks separate.

The [five language frameworks](T-001/five-frameworks/README.md) agreed
on all 382 fixed responses with no invalid admissions on the tested
controls. New framework paths are Haystack and Pydantic AI. This
checks admission and compilation with preselected proposals only.

The opt-in [cross-language planner](T-001/query-targets/README.md)
supports SQL and DAX templates. All 360 prepared Trino and 7,680
DuckDB checks matched. Only XMLA structure and parameter handling
were tested for Power BI. No live semantic model was queried.

The [small local model](T-001/local-frameworks/README.md) scored
zero of nine per path. Preserve the capture failure, every blocked
or invalid draft and every length stop. No SQL was admitted. Do not
adopt this configuration. The hosted study remains separate.

The [first local typed test](T-001/typed-local/README.md) scored
0/12. Preserve the twelve invalid decisions separately from
the authored compiler tests.

The [scoped schema pilot](T-001/typed-schema/README.md) scored
zero on both fresh twelve-question sets. Of eleven compiled
proposals, ten selected the wrong intent and one was a false
acceptance. Keep the candidate disabled.

The [explicit query check](T-001/explicit-query-checks/README.md)
verified 16 supported requests and refused 12 others. All 512
DuckDB reads and another 32 on one million rows matched. It
rejected 11 earlier bad drafts but could
confirm none of the 18 answerable free-form requests even with
correct proposals. Use it only to review explicit choices.

The [natural wording regression](T-001/question-grounding/README.md)
recovered 14 of the 27 known answerable selections with a trusted
catalog. It left 13 unanswered and could only ask for clarification
on the nine missing facts. This optional review step cannot replace
a full five-way result.

The [full five-way study](T-001/end-to-end-five/README.md)
closed at 5/15 for native, 6/15 for LangChain and 7/15 each for
LlamaIndex, Haystack and Pydantic AI. The 90 calls yielded 198
audited reads including repeats and 64 extra checks. All five
proposed an answer when a requested identifier was missing. No
candidate qualified. This result is separate from the hosted study.

The opt-in [entity measures](T-001/entity-measures/README.md) gave
350/350 correct authorized Trino results. These include two previously
failed operations on ten populations each. This is compiler evidence.
Ordinary Ask and the five-way score are unchanged.

The [second full comparison](T-001/combined-five/README.md) closed
with 3/15 each and identical success sets. General drafting handled
all native questions. The separate operation diagnostic matched 1/8
numerical questions. No qualification. No hosted cost.

The [CPU calibration](T-001/model-calibration/README.md)
found two correct numerical answers out of three for each local model.
Retain 4B for local trials. The 9B candidate had no numerical advantage
and took longer.

The [English selector transfer](T-001/term-study/README.md)
answered 2/8 numerical requests on all eleven populations. It
identified one of two missing facts and withheld both unsupported
requests. The selector remains opt-in.
See the [paired comparison](#comparing-the-same-questions) for the
remaining gaps against all four frameworks.

The [additional percentage controls](T-001/weighted-rates/README.md)
exposed 17 incorrect results in 120 reads of twelve accepted drafts.
An optional compiler corrected all 17. It preserved the other 103
correct figures and the 72 results on the original populations. These
development checks leave the blind scores and default path unchanged.

The [integer comparison](T-001/integer-holdout/README.md) tied
at 25/27 (92.59%) for native, LangChain and LlamaIndex. Each path
declined all six unavailable cases correctly, had two numerical
proposals blocked and returned no incorrect figures across six
populations. All nine repeats matched. Each peer won once and lost
once against native. The strict lead failed. The opt-in candidate
remains unqualified.

The [integer and window controls](T-001/precise-integers/README.md)
verified 48 corrected ratios, 38 window results and 85 reads of authored
examples. A first run stopped at a failed validation. A separate run
found 12 fractional cells in the original ratio compiler. All failures
remain recorded. The comparison above evaluated the candidate.

The [four-domain blind study](T-001/scoped-holdout/README.md)
measured native at 46/64 (71.88%), LangChain at 38/64 and LlamaIndex
at 37/64. Each returned one wrong figure and refused all 16 unavailable
questions correctly, including two shared prechecks. Each was correct
on 30 of 31 commonly executed questions. Native also missed a repeated
percentage. Qualification failed. No default change.

[Additional regression data](T-001/scoped-drafting/README.md) exposed
a null result for an empty sum. Requiring all eight populations left
13/16 for native direct at low effort and 12/16 for each library.
The four-domain comparison above tests the scoped path separately.

The [reasoning pilot](T-001/effort-pilot/README.md) measured native
direct at 14/16 with low reasoning effort and both libraries at 12/16.
The program candidate had 8/16. All four paths attempted one answer
on an unavailable case. This small pilot cannot qualify a release.

[Event programs](T-001/event-programs/README.md) passed 446 local
checks, including authored plans for all 28 prior numerical misses.
The blind score remains 36/64. A fresh comparison is still required.

**21 December 2026 calculation review.** On the same two-schema
drafts the [optional check](T-001/coverage-controls/README.md)
flagged all five wrong answers and retained 36 correct answers. Five
authored replacements and six further plans matched both references in 88 reads.
This is a regression result. The blind score remains 36/64.

**21 December 2026 two-schema comparison.** On
[64 new questions and 16 unavailable cases](T-001/dual-shape/README.md),
the typed candidate answered 36/64 exactly and returned five wrong figures.
LangChain answered 45, LlamaIndex 44 and native direct 35. Native direct
attempted two excluded locations. Both were blocked before planning.
The candidate missed the 58/64 threshold. No default change.

**21 December 2026 parent and detail controls.** All 70 reads
from [ten authored calculations](T-001/related-controls/README.md)
across seven populations matched the Python reference. This verifies a second logical
shape in development. Planner accuracy was still unmeasured at this stage.

**20 December 2026 ordering controls.** The
[ordered calculation compiler](T-001/ordered-controls/README.md)
returned the reference values on 96 reads for eight known misses.
These are authored controls on 12 populations per domain. Three more
calculations passed 30 checks including a 100,000-row source. The planner
score remains 52/60. No new blind comparison or default change.

**20 December 2026 matched event study.** The
[guided calculation planner](T-001/guided-events/README.md) scored
52/60 (86.7%) in the prespecified replication with up to one correction.
LlamaIndex scored 49, LangChain 47 and native direct 46. The planner
returned two wrong figures. In the first one-call sample it scored 48/60,
one behind each library. Neither sample clears the target. Native remains
selected. No app change.

**20 December 2026 development check.** One extra structural proposal
[recovered ten of 15 validation failures](T-001/calculation-feedback/README.md).
Combining those with 35 earlier exact answers gives 45/50 (90%) on known
questions. The goal requires at least 46. First results are unchanged.
The libraries did not get second attempts here. A fresh comparison with
equal budgets is needed.

**20 December 2026 fresh ledger comparison.** On
[two new synthetic ledgers](T-001/ledger-holdout/README.md), the Ontaix
calculation planner got 35/50 exact, native direct 38/50, LangChain 39/50
and LlamaIndex 40/50. Fifteen calculation proposals failed validation.
Both libraries overcounted bookings on one question. Native and LangChain
each proposed one unavailable read. The trial blocked both. No path cleared
the target. The engine selection and app remain unchanged.

**20 December 2026 development diagnostic.** The
[composable planner](T-001/composable-plans/README.md) recovered 24 answers
and lost one on the now-known business questions. That improved 7/40 to
30/40 with three wrong figures, one false refusal and six unusable replies.
All 30 correct plans held on additional synthetic records. All 12 absent
facts were declined. No peers were rerun. Fresh blind validation is needed.

**20 December 2026 blind comparison.** On [questions written without the
operation list](T-001/blind-releases/README.md), the guided compiler got 7/40
right. Native direct got 26/40, LangChain and LlamaIndex each got 28/40.
All four declined all 12 missing facts. The underlying data combined two or
three tables per view. Every integration received the same approved views.
Most questions required calculations outside the planner's vocabulary.
Use the earlier percentages only for their measured operation families.

**20 December 2026 event analytics trial.** On 500 new supported questions
with a shared single-table shape, the [opt-in compiler](T-001/typed-analytics/README.md)
returned 473 exact answers. Both library SQL paths returned 372. Coverage
drove the lead. On the 307 questions all four paths answered, the compiler
got 296 right, LangChain 301 and LlamaIndex 303. Two unsupported compiler proposals
were blocked using the evaluation labels. A separate guided run achieved
99/100 and declined all 60 unsupported questions on four new domains.
Only Ontaix took part in that follow-up. App defaults are unchanged.

**20 December 2026 follow-up.** A [fresh native run](T-001/native-repeat/README.md)
met all four numerical P1 thresholds on the named scope, including all six
exact defect counts. Additional suggestions remain ungraded. The same study
found a checker conversion error and a receipt query that matched the total for
the wrong reason. It preserves the first observations and the separate replay.
The table below records the original comparison.

The [comparison across 12 question sets](T-001/paired/market.md) separates
192 supported questions from 60 unsupported requests. LlamaIndex returned the most
exact figures. Only native declined every unsupported request in the required
format. LangChain had the lowest median provider time and estimated token cost.
The report also distinguishes measured results from documented features of
four managed products.

Two separate first-attempt trials targeted selection of one event per
entity. On [meter readings](T-001/meter-order/README.md), native
answered 10 of 32 supported requests correctly, LangChain 30 and
LlamaIndex 31. The release guard blocked 21 native drafts that linked
the same readings table to itself. On [unseen train stops](T-001/station-order/README.md)
an extra ranking instruction improved native from 6 to 13 of 20 with
no lost answers. LangChain scored 15 and LlamaIndex 16. The candidate
remains experimental. Both studies include a second pass in reverse
order and are separate from the 12-set comparison above.

On [locker scans](T-001/locker-definitions/README.md), the same
experimental ranking instruction reached 24 of 24 supported responses
on each catalog. On the plain catalog, native reached 19, LangChain 23
and LlamaIndex 23. With the glossary they reached 14, 22 and 23.
This test had 12 distinct supported questions. The two libraries were
faster at the HTTP median and cheaper. Keep broader comparisons separate.

On [service visits across two catalogs](T-001/service-catalogs/README.md),
the ranking paragraph raised native from 14 to 28 correct responses in
28 attempts. Both libraries also reached 28 with lower median provider
times and token costs than the candidate. All 294 scored reads used both
catalogs. The release contained 14 distinct supported questions.

On [56 previously blocked drafts](T-001/visit-corrections/README.md),
ordinary native correction recovered 28. Adding the same ranking
paragraph only to the correction recovered 56. These known failures
covered 28 distinct questions. Both results held on eight extra
populations. This comparison concerns second attempts only.

The [kiln holdout](T-001/kiln-holdout/README.md) found a lost answer
when ranking advice appeared on every first attempt. Ordinary native
answered 11/28, the candidate 23/28 and each library 22/28. On the 17
matched native rejections, advice on the second attempt recovered 15
answers against 9 with ordinary correction. Both refused the same
two answerable requests about qualifying kilns. Keep the default
unchanged. The library comparison follows on a separate release.

On [synthetic print lines](T-001/print-corrections/README.md), each
adapter received the same feedback and at most one retry after a
blocked self-join. Guided feedback improved native from 16 to 25 exact
answers in 32 supported attempts, LangChain from 23 to 30 and LlamaIndex
from 24 to 28. All 24 unsupported attempts were refused. Native missed
the literal gap check twice with `PaperColor`. All 24 separate rate
checks passed on admitted drafts. Four blocked rate drafts remain
unverified. Keep the candidate experimental.

On [synthetic service desk profiles](T-001/profile-transfer/README.md),
keeping numeric counts at the source and grouping text together reduced
measured database traffic by 34.3% on the larger eight-field cases.
Grouping all eight was faster, saving 17.2% of bytes. Both qualified for
further tests under both memory measures. Six text fields qualified only
when validation and planning peaks were included. The default is unchanged.

[Type warnings on named relationships](../../packages/engine/README.md#type-warnings-on-named-relationships)
now treat FLOAT as numeric and BOOL as Boolean. On 81 SQLite checks
this removed 18 false alarms and preserved all 30 expected warnings.
The 18 archived relationships retained their classifications. Release
checks are unchanged.

The [profile example checks](T-001/profile-examples/README.md)
stop malformed evidence reaching native prompts. Indexing the fields
of each observation reduced median collection time on wide profiles.
Four fields took slightly longer. These are in-memory measurements.

[Source failure tests](T-001/source-failures.md) reproduced missing
tables and access denials in SQLite. All nine failed metadata or profile
reads stopped before the model or planner. Six recovery checks passed.

On [12 synthetic Trino views](T-001/freshness-clock/README.md),
both versions flagged five old tables. The previous clock chose three
wrong tables and missed three. Native now keeps offsets and fractional
seconds in its comparison. Each of three checks identified all five
expected tables. Business meaning still requires a separate check.

**Follow-up on 20 December.** In an [isolated contention test](T-001/admission/README.md)
the original native identity reached six concurrent queries on one catalog.
A shared trial group reduced the peak to two, including mixed readers.
The historical Load verdict below describes its observed workload only.
The original archive remains unchanged. These measurements are
not comparable to TPC results, internal use only (L-012).

The [discovery audit](T-001/native-repeat/discovery-audit.md) checks all additional suggestions and the 109 alerts beyond the six planted defects.

In a [separate PostgreSQL trial](T-001/postgres-load/README.md), two
active Trino queries produced as many as eight simultaneous source
queries. A grouped alternative preserved the measured values with
fewer source executions. The test did not establish a general cap.

In an [undelayed two-source comparison](T-001/typed-profile/README.md)
grouping sets reduced tagged source statements from 408 to 120.
It increased Trino processed bytes in 24 of 30 cases and had a
slower median client read time in 16 of 30 cases. The current reader remains the default.

A [separate fixed-width comparison](T-001/profile-width/README.md)
found that combining just the eligible text probes saved 26.52% of
execution traffic for short text and 4.25% for long text. Combining
all eligible fields won 141 of 144 timed pairs, yet increased traffic
in 16 of 24 conditions. All 474 reads matched their independent
references. Neither query passed both memory and traffic checks across
every required combination. The current reader remains in use.

On [six new catalogs](T-001/suggestions/README.md), a proposed native
ranking made 60 relevant placements in 72 review slots. LlamaIndex reached
60 and LangChain 59. All three repeatedly selected the same five misleading
tables. Neither candidate is enabled in the product.

On [six further catalogs](T-001/source-history/README.md), owner,
producer and readership metadata changed the native candidate from 68
to 69 relevant placements out of 72. It gained 14 and lost 13,
including an empty compensation table. LangChain changed from 64 to
65 and LlamaIndex from 69 to 68. No ranker improved in both orders.

On [six catalogs with independent write path assessments](T-001/write-paths/README.md),
the native ranking candidate improved from 55 to 66 relevant placements
out of 72. LangChain rose from 50 to 61 and LlamaIndex from 53 to 63.
A fixed ordering reached 64, but covered fewer distinct relevant tables
than the current inventory. All four introduced new false positives.
The production inventory and approval process remain unchanged.

### Original comparison

**Two of the five criteria fail: discovery (criterion 1) and drafting (criterion 2).** The other three hold: the engine runs against Trino, its load stays within the limits the trial could measure, and it can be confined even though it cannot return SQL without running it. After receiving the three options and recommendation, the owner delegated the choice under D-186. [ADR 0008](../adr/0008-engine-adapter-and-trial.md) selects **native** for discovery, drafting and answerability. Neither primary run met P1. The dated measurements below retain their original verdicts and the decision status at the time of each check.

| Criterion | Threshold | NVIDIA Auto Ontology | Native implementation | Verdict |
|---|---|---|---|---|
| 1. Discovery | P1 requires at least 90% of concept bindings, 85% of property bindings and 85% precision on the proposed bindings, plus every defect with its exact count | concepts 15 of 21 (71.4%), properties 42 of 77 (54.5%), precision 57 of 98 (58.2%), joins 12 of 17 (70.6%), defects 0 of 6 | concepts 21 of 21, properties 77 of 77, precision 98 of 98 (100.0%), joins 17 of 17, defects 5 of 6 | **Fails** for both engines |
| 2. Drafting | its drafted SQL beats the native implementation on the question set | 12 of 15 correct; 0 drafts outside the release catalog; 0 of 2 refusals | 14 of 15 correct; 0 drafts outside the release catalog; 2 of 2 refusals | **Fails** |
| 3. Federation | it runs against Trino | ingestion, compilation and answering ran on 4 Trino catalogs, 147 tables | (reads through Trino by design) | **Holds**, with the limits named below |
| 4. Load | stays within the query limits | discovery: 1,027 queries on erp, at most 2 at once, none ended by the 20 s statement timeout, at most 1,000 rows returned; drafting: 27 queries for 15 questions, longest 1.0 s | discovery: 269 queries, at most 1 at once, longest 9.5 s | **Holds** for the limits that have a value (timeout, concurrency) |
| 5. Confinement | returns SQL without running it, or its execution can be confined | cannot return SQL without running it; with Trino access rules each of its identities reads its own catalog only and every write, cross-catalog read and pass-through attempt (7 of 7) is refused, and it still answers | validated plans with `EXPLAIN (TYPE VALIDATE)` and executed none of its 12 SQL drafts | **Holds** by confinement only |

Model spend of the whole trial: **EUR 5.57** measured (budget about EUR 60), of which the engine's compilation of the 147 tables and its grounding cost EUR 5.00, its drafting EUR 0.37, and the native engine EUR 0.18 (discovery EUR 0.08, drafting EUR 0.11). The original scored runs used no TPC-H figures. The separate local plan and admission checks are not comparable to TPC results, internal use only.

## Comparing the same questions

In the [first study](T-001/end-to-end-five/README.md) each pair
answered the same 15 questions. The following counts match
`domain` and `index` in [results](T-001/end-to-end-five/results.json),
exclude repeats and use only `correct` and `correct_gap` as successes.

| Peer | Ontaix alone correct | Peer alone correct | Both correct | Both missed |
|---|---:|---:|---:|---:|
| LangChain | 2 | 3 | 3 | 7 |
| LlamaIndex | 1 | 3 | 4 | 7 |
| Haystack | 0 | 2 | 5 | 8 |
| Pydantic AI | 0 | 2 | 5 | 8 |

Haystack and Pydantic AI each gained the same two refusals over
Ontaix. The [first study](T-001/end-to-end-five/README.md#first-attempts)
describes the wording effects. No grade has changed.

In the [second study](T-001/combined-five/results.json), every pair
had three shared successes, twelve shared failures and no unique
wins. All three successes were filtered totals. Reviewing the
[questions](T-001/combined-five/questions.json) after scoring shows
where the numerical failures concentrate.

| Multi-step request | Domain and question index | Ontaix correct |
|---|---|---:|
| Group membership or comparison | 38/1, 38/2, 40/1, 40/2 | 0/4 |
| Parent and child aggregation | 39/1, 39/2 | 0/2 |
| Order, first dates and adjacent records | 38/3, 39/3, 40/3 | 0/3 |

Eight of these nine stopped before planning. One failed planning.
All three missing-fact questions also failed. Even perfect refusals
alone could only bring that run to 6/15. Prioritize a verified
grouped calculation and explicit units before the next comparison.
The categories describe past failures and cannot stand in for a
fresh test. Keep both sets separate because the native version and
questions changed. The [scope corrections](T-001/term-study/README.md#scope-regressions)
have no new end-to-end score.

In the [third study](T-001/group-five/README.md), Ontaix and LangChain
each had one exclusive success, two shared successes and eleven
shared misses. Against each other peer, Ontaix had one exclusive
success, the peer had none, and both missed twelve questions.
The kiln comparison that earned LangChain an exclusive point failed
on three additional populations. Keep the registered result intact.

## Setup

| Part | Version and source | Licence |
|---|---|---|
| NVIDIA Auto Ontology | commit `a8bc7ccff4cf03ab056126cd8ff90d9781a3b659` (version 1.5.0, 2026-12-17), downloaded as an archive from https://github.com/NVIDIA/auto-ontology into `.engine/src` (git-ignored); image `ontaix-t001-auto-ontology:a8bc7cc` built from its `Dockerfile` (base `nvcr.io/nvidia/base/ubuntu:jammy-20250619`) | Apache-2.0 (`LICENSE` of the repository, GitHub API `license.spdx_id`, read 2026-12-17) |
| Its store | `pgvector/pgvector:pg17` | PostgreSQL Licence (pgvector, https://github.com/pgvector/pgvector/blob/master/LICENSE, read 2026-12-17) |
| Services run | backend (3001), ingestion service (3002), the one-shot migration; not its web application, pgAdmin or MCP server, which V2 does not use | |
| Reasoning and non-reasoning models | `gpt-6-sol` (model version `gpt-6-sol-2026-09-22` as the endpoint reports it), Azure OpenAI resource `ais-ontaix-dev-frc-02a13`, France Central, Data Zone Standard (EU), v1 API, Entra ID through the signed-in Azure CLI | Azure terms of the subscription |
| Model proxy | `packages/engine/trial/model_proxy.py` on `python:3.12.12-slim-bookworm`: adds the Entra token (read from a git-ignored file written by `refresh_token.sh`, never printed), maps the engine's NVIDIA-style requests to the Azure endpoint and the local models, logs tokens and cost of every call, stops at EUR 55 | PSF Licence (image) |
| Embedding | `BAAI/bge-base-en-v1.5`, revision `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`, 768 dimensions, served by `ghcr.io/huggingface/text-embeddings-inference:cpu-1.10.1` | MIT (https://huggingface.co/BAAI/bge-base-en-v1.5, read 2026-12-17); Apache-2.0 (https://github.com/huggingface/text-embeddings-inference, GitHub API, read 2026-12-17) |
| Re-ranking | `BAAI/bge-reranker-base`, revision `2cfc18c9415c912f9d8155881c133215df768a70`, same server image | MIT (https://huggingface.co/BAAI/bge-reranker-base, read 2026-12-17) |
| Federation | a Trino of the trial, `trinodb/trino:484`, with the catalogs and resource groups of trial T-002 (each source read as `ontaix_reader`; the source ends a statement after 20 s; at most two queries of one source at once) and an HTTP event listener that logs every completed query | Apache-2.0 |
| Reference data | The initial copy used seed 20261125 and generator 1.0.0. The trial used the running `ontaix-refdata-pg-1`, `-mysql-1`, `-mssql-1` and the volume `ontaix_refdata-files`. All four discovery and drafting results were rescored against the volume’s truth file with `data_sha256` `65b02ca7cfd52fda7e090f3ceddd421ae30b9622f83d43778e9a43a71438c9d8`. | see `tests/reference-data/README.md` |
| Our package | `packages/engine` (`ontaix-engine` 0.1.0): pydantic 2.14.4 (MIT), httpx 0.29.0 (BSD-3-Clause), sqlglot 30.41.0 (MIT), PyYAML 6.0.5 (MIT); trial only: trino 0.341.0 (Apache-2.0) | |

The setup below describes the original measurement. The current trial
compose file mounts the [shared group](T-001/admission/README.md).
The [earlier selectors](T-001/admission/original-groups.json) applied
to the historical runs.

The original trial ran with `docker compose -f packages/engine/trial/compose.yaml --env-file deploy/compose/.env --env-file .engine/engine.env up -d --wait`, project `ontaix-t001`, ports on 127.0.0.1 only. `.engine/engine.env` is written by `packages/engine/trial/make_env.sh` with random passwords. The four sources are connected to the engine through its connection API, one Trino catalog each, with the schema allowlist of the reference data (erp: masterdata, purchasing, logistics; fin: dbo; wms: wms; contracts: files) and the Trino user `ds-<source>`, which puts every query of the engine in the resource group of its source. The engine's settings are its defaults, with semantic compilation on and four model calls in flight at most.

The engine was not given the truth file, the reference model or any hint. The native engine was given the names of the 21 concepts, their 77 properties and the 17 relationships of the reference model (the scope of `discover`, as architecture section 6.2 defines it), and nothing else.

```mermaid
flowchart LR
  subgraph t001["Trial stack (ontaix-t001)"]
    be["Engine backend"] --> pg[("pgvector store")]
    ing["Engine ingestion"] --> pg
    be --> px["Model proxy"]
    ing --> px
    px --> tei["TEI embed and rerank"]
    ing --> tr["Trino of the trial"]
    be --> tr
    tr -- "query log" --> px
  end
  px -- "Entra token" --> aoai["gpt-6-sol, EU Data Zone"]
  tr --> src[("erp, fin, wms, contracts")]
  ad["packages/engine adapter and native engine"] --> be
  ad --> tr
  ad --> px
```

## Runs

All runs on 2026-12-17 and 2026-12-18 (UTC), on base commit `3b76aef` with the uncommitted work of branch `backend-ask-apps/t-001-engine`, from `packages/engine` with `uv run`. The truth file is the one stored in the stack's volume `ontaix_refdata-files` (`data_sha256` `65b02ca7…`, the data the stack holds). A first copy, generated from an older checkout (`28ed66a7…`), gave a wrong expected figure for rule R07; every result was scored again against the right file with `python -m trial.rescore` (the engines were not run again; only the expected side changed).

| Run | Command | Result file |
|---|---|---|
| Engine compilation and grounding | `python -m trial.run_discovery nvidia` (asks for a pass and waits; the pass took 3,607.7 s for 138 tables after a pilot of 9), then `python -m trial.run_discovery nvidia --no-compile` | `T-001/discovery-nvidia.json` |
| What the engine's model covers | `python -m trial.nvidia_coverage` | `T-001/discovery-nvidia-coverage.json` |
| Native discovery | `python -m trial.run_discovery native` (974.5 s) | `T-001/discovery-native.json` |
| Drafting | `python -m trial.run_drafting nvidia`, `python -m trial.run_drafting native` | `T-001/drafting-nvidia.json`, `T-001/drafting-native.json` |
| Load | `python -m trial.load_report` | Original `T-001/load.json`. New local summaries go to `.engine/partial/load.json`. |
| Confinement | `python -m trial.confinement open`, then with `compose.rules.yaml`, `python -m trial.confinement rules` | `T-001/confinement-open.json`, `T-001/confinement-rules.json` |
| Spend | `python -m trial.spend_report` | `T-001/spend.json` |

## Criteria

### 1. Discovery: Fails

Proof P1 in section 4 of the test plan requires at least 90% of planted concept bindings and 85% of planted property bindings, at least 85% correct proposals and every planted defect reported with its exact count. The trial measured 21 concepts, 77 properties, 17 relationships and 6 defects.

Precision combines the proposed table bindings for the named concepts and the proposed column bindings for their properties. NVIDIA got 57 of 98 correct (58.2%) and native got 98 of 98 correct (100%). The trial measured join coverage separately. It did not measure precision for joins, newly suggested concepts or additional defect findings.

Neither engine met P1. NVIDIA fell short on all four checks. Native missed one defect, the mismatched join types.

The engine drafts its own ontology: it is not told our concepts. A binding counts as found when the engine itself links our concept to the true table, as discovery must do (architecture section 6.2): the adapter asks the engine's own retrieval (`question-entity-coverage`, the step behind its `check_answerable`) for the concept's name, and for "<property> of <concept>", and takes the term and the attribute it ranks first. A join counts when the engine stored a semantic foreign key between the two true columns.

| | Planted | NVIDIA, grounded by its retrieval | NVIDIA, held anywhere in its model | Native |
|---|---|---|---|---|
| Concept bindings | 21 | 15 (71.4%) | 21 (100%) | 21 (100%) |
| Property bindings | 77 | 42 (54.5%) | 77 (100%) | 77 (100%) |
| Relationship bindings | 17 | 12 (70.6%) | 12 (70.6%) | 17 (100%) |
| Relationships within one source | 14 | 12 (85.7%) | 12 (85.7%) | 14 (100%) |
| Defects reported with their exact count | 6 | 0 | 0 | 5 |

- **Grounding.** The six concepts the engine linked to the wrong table: Supplier to `fin.dbo.supplier_account`, Purchase order to `erp.purchasing.po_x01`, Purchase order line to `erp.purchasing.ctr_log`, Buyer to `erp.masterdata.usr_buyer`, Outbound delivery to `erp.logistics.inbound_delivery`, Price list entry to `contracts.files.price_lists_raw`. The last one is the raw CSV table behind the typed view of the same file; counting it as right gives 16 of 21 (76.2%), still below 90%.
- **Its model.** The engine made one term for each of the 147 tables (its names include Vendor, Purchasing Group, Goods Issue for the planted Supplier, Buyer, Outbound delivery) and one attribute for nearly every column (2,008 attributes). The "held anywhere" column is therefore full by construction for concepts and properties; what discovery has to do is say which of them is our Supplier, and that is the grounded column.
- **Joins.** It found 28 semantic foreign keys, all confirmed against the data. Three planted joins cross two sources (wms to erp, contracts to erp, fin to erp); each Trino catalog is a separate database for the engine, so it cannot find a join between two catalogs. It missed two joins within one source: Buyer places Purchase order (`po_header.pgrp_cd`) and Goods receipt has Goods receipt line (`wareneingang_position.we_id`).
- **Defects.** The engine has no defect report. Its profiles come from samples of 1,000 rows: it stores `vat_no` of the vendors and `we_nr` of the goods receipts as unique, which hides the 22 duplicate supplier rows and the 17 repeated receipt numbers.
- **Native.** It was given the names of the concepts, properties and relationships (the scope of `discover`), the columns of the 147 tables and their profiles (counts, distinct counts, frequent values, latest dates, all from aggregate queries). Its own checks reported the planted defects with the exact counts of the truth file: 1,446 missing promised dates, 22 extra supplier rows (`vat_no`), 317 orphan invoice lines, `mat_price_hist` 1,253 days stale, 17 repeated `we_nr`. It did not report the mismatched join types of `logistics.goods_receipt.po_ref`, a join outside the reference model that it never checked. It also reported 109 other findings (mostly empty values in optional columns); their precision was not measured. Its thresholds (a column 98% unique, a table 365 days older than the scope) are the trial's choice.

### 2. Drafting: Fails

Measure. The sixty questions of the reference data are planned for wave 3 (`planned` of the truth file). The trial asks 15 questions written from the truth file's states, rules, metrics and gaps (`packages/engine/trial/questions.py`): 13 that the data can answer, single-source and one across fin and erp, and 2 that must be refused (no payment, no penalty claim in any source). Each expected figure is read from the truth file by code, never typed. Each draft is checked against the release catalog (the true bindings) with `validate_drafted_sql`, then run by the trial itself through Trino to read its figure. Counts must be exact, amounts to the cent, rates to the tenth of a percent.

| | NVIDIA | Native |
|---|---|---|
| Correct | **12 of 15** | **14 of 15** |
| Answerable questions answered right | 12 of 13 | 12 of 13 |
| Must-refuse questions refused | 0 of 2 | 2 of 2 |
| Drafts outside the release catalog | 0 | 0 |
| Queries run on the sources to answer | 27 | 0 (plans only) |
| Time for the 15 questions | 178.6 s | 473.8 s |

- NVIDIA missed three questions. Q13 asked about invoices more than 2% above their purchase order across fin and erp. The draft compared each invoice with its own lines. Q14 asked about late payments. Its draft returned a constant 0 with `WHERE 1 = 0` even though no payment data was available. Q15 returned no figure. The draft tried to sum credit notes using an invented reason code `PENALTY`. The trial recorded a run error. Both Q14 and Q15 required refusals under S6.
- Native missed Q10, receipts posted without a delivery note. It read "posted" as a status missing from the catalog and refused the question.
- Fairness. The native engine drafts from the release catalog with the stored values of state properties; the engine drafts from its own model and sample values, as it would in the product. The endpoint refuses function tools with reasoning on `/v1/chat/completions` ("set reasoning_effort to 'none'"), so the proxy sends the engine's answering agent with `reasoning_effort` `none`; the native engine runs with the default reasoning. A first NVIDIA run with reasoning failed on every question for that reason and is not scored (kept in `.engine/logs`). With 15 questions, one question is 6.7 points: the result is a direction, not a precise ranking, and the trial should be run again on the sixty questions in wave 3.

### 3. Federation: Holds

The engine ingested, compiled and answered on four Trino catalogs (erp 132 tables, fin 6, wms 6, contracts 3), through its own Trino connector, one connection per catalog with a schema allowlist and the user `ds-<source>`. Three limits come with it, measured in its connector code at the pinned commit (`auto_ontology/connectors/trino.py`):

- it reads no primary key, no declared foreign key and no query history through Trino (`get_pks`, `get_fks` and `get_queries` return empty frames), so the two planted definitions of late delivery in the query history of erp can never reach it this way;
- a connection binds one catalog, so a join across two data sources is never found and never drafted (criterion 1, Q13);
- the connection form of its API does not carry Trino's client `source`; the trial put each identity in its data source's resource group by user name.

### 4. Load: Holds for the Limits That Have a Value

Every query of the trial's Trino is logged by its event listener (`.engine/logs/trino_queries.jsonl`). The limits are those of trial T-002 on the same catalogs: the source ends a statement after 20 s, and at most two queries of one data source run at once. The product has no default row limit or daily query budget yet (`DataSourceLimits` in `contracts/openapi.yaml` has no default), so those two are reported, not judged.

| Run | Identity | Queries | Failed | At most at once | Longest run | Rows read | Most rows returned |
|---|---|---|---|---|---|---|---|
| Engine ingestion and compilation | `ds-erp` | 1,027 | 35 (type mismatch of its own join probes, retried with casts) | 2 | 25.7 s | 2,873,220 | 1,000 |
| | `ds-fin` | 38 | 2 (type mismatch) | 1 | 0.6 s | 532,145 | 1,000 |
| | `ds-wms`, `ds-contracts` (pilot of 9 tables) | 55 | 1 | 1 | 2.3 s | 1,465,357 | 1,000 |
| Engine drafting, 15 questions | `ds-erp`, `ds-fin`, `ds-wms` | 27 | 1 | 1 | 1.0 s | 384,568 | 6 |
| Native discovery | `native` | 269 | 0 | 1 | 9.5 s | 4,348,106 | 1,947 |

No query of the engine was ended by the source's statement timeout. The longest (25.7 s, `SELECT DISTINCT bukrs … LIMIT 20` on a table of a few rows) is Trino's wall time while the machine was shared with other tracks; it finished. The resource group held the engine at two queries of erp at once. One compilation sends about 1,100 queries to the sources, and the engine plans one every 24 hours by default.

### 5. Confinement: Holds by Confinement Only

- **Returning SQL without running it: no.** At the pinned commit no setting turns execution off. The answering agent runs its probes (`run_sql`, up to 10 per question) and its final query (`submit`) on the source; the `sql` event of `POST /api/chat/completions` arrives just before the final query runs. The data plane can therefore only check its SQL after the engine already ran it.
- **Confining its execution: yes.** The trial tried, with the engine's own identities, what an unconfined path would allow (`trial/confinement.py`):

| Attempt | Trino of T-002 as it is | With the trial's access rules (`trino/rules.json`) |
|---|---|---|
| Write, delete, create a table on erp | refused by the source's read-only account | refused by Trino |
| Create a table in `contracts` | **allowed** (a table definition in Trino's own file metastore; no file written, the volume is read-only; dropped after the test) | refused |
| Read another data source (erp from wms, fin from erp) | **allowed** | refused |
| Pass a 30 s query through to PostgreSQL (`system.query`) | ended by the source after 20 s | refused |
| Read its own source | allowed | allowed |

With the rules on, the engine still answered a question end to end. Confinement therefore needs, in the product: one Trino identity per data source for the engine, read-only and limited to its catalog, no table functions, the source's own read-only account and statement timeout, and a resource group per source. Its backend has no authentication of its own: during the trial, `POST /api/model/import` replaced the model with no identity at all. It must stay on the private network of the data plane, as architecture section 7 already says.

## Snapshot, Restore and Health

- NVIDIA: `snapshot` is its native export (32,023 lines of YAML, SHA-256 `b234f499…`); `restore` imported it back and a new export had the same hash. That proves the path, not a restore after a change. `health` reads `GET /api/health`.
- Native: it keeps no model of its own (its model is the release catalog), so its snapshot is empty and its health is always available.

## Follow-up verification on 19 December 2026

The [trial scoring tests](../../packages/engine/tests/test_trial_drafting.py) checked all 30 stored responses against their recorded expectations. The scores remained 12/15 and 14/15. The scoring checks used no live engine calls. Future trials skip the checker read when the catalog rejects a draft, and a failed call cannot count as a successful refusal. Free text without SQL or a named gap earns no refusal credit. The current NVIDIA adapter does not supply structured gaps in its drafting response. This limits automatic grading of future refusals. All 15 recorded NVIDIA responses included SQL. The guard covers the trial's own reads. The NVIDIA adapter still reports the engine's execution separately.

### Interrupted drafting responses

On 19 December 2026 the team checked the pinned engine image at `a8bc7cc`
against its [completion route](https://github.com/NVIDIA/auto-ontology/blob/a8bc7ccff4cf03ab056126cd8ff90d9781a3b659/auto_ontology/server/chat/router.py#L554-L566).
The route emits a SQL preview before execution. The final result can contain a
different statement or no SQL at all.

In the [offline regression](../../packages/engine/tests/test_trial_drafting.py),
a preview followed by a closed stream sent a query to the SQLite checker. Its count
matched the expected figure even though no answer arrived. The revised adapter takes
SQL only from the final result. An interrupted response now earns zero credit and
leaves execution unknown. Errors and replies without final SQL also leave execution
unknown. A text answer cannot revive a previous SQL attempt. A complete result still works without a chart or closing marker.

This tests the adapter with controlled response streams. The historical files do
not contain the event streams. All 30 recorded grades reproduced from the saved
answers, and the original scores and D-186 remain unchanged.

### Planning under the checker identity

On 19 December 2026 the team found a difference between the two grading paths.
The hybrid replay checked the final plan. The standard runner could submit a
catalog-approved draft directly for a read. Both now [check the plan](../../packages/engine/README.md#drafting)
under `t001_check` after any catalog qualification. The [regression cases](../../packages/engine/tests/test_trial_drafting.py)
cover an unavailable planner, a changed schema and a read that fails after planning.

A separate local run on Trino 484 used its synthetic `tpch.tiny.nation` table
(L-012, not comparable to TPC results, internal use only). The test release
bound only the key and name. The checker submitted one validation statement and one
read for a count of 25, which matched the independently planned count of distinct keys.
An average of the text column passed the catalog check but Trino rejected its plan.
The checker submitted one validation statement and no read. An unknown column stopped
before any statement reached Trino. These counts exclude the independent control.

No live model or original trial database was used. This check covers the trial's own
reads. It supplies no new measurement of engine execution, resource limits or scores.
Historical runs do not establish that the standard checker validated their plans.

### Offline replay checks

On 19 December 2026 the team replayed all four discovery and drafting results against the
matching truth file from the read-only reference volume. Every score and all 30 stored
answers matched the corrected files. The [offline scorer](../../packages/engine/README.md#replaying-stored-results)
now preserves the recorded fingerprint and checks the run and full question identities before
writing. Partial drafting runs use separate files and log labels. No engine was called during
this replay. The measured verdicts and the choice under D-186 remain unchanged.

### Discovery scoring

An offline replay used the truth file that matched the corrected scores' fingerprint. For each
engine, the 98 named bindings, 17 joins, precision and six defect comparisons matched the
recorded scores. The [discovery checks](../../packages/engine/tests/test_trial_discovery.py)
cover conflicting proposals and defects at similar locations. Each distinct proposed location
for a named binding counts once. Coverage credits a binding if its correct location was
proposed. A count from another source, schema, table or column earns no defect credit.

### Single export for the coverage report

The original coverage script archived one export and requested another for its counts.
If the model changed between requests, the archived digest could describe a different
model. The [adapter regression](../../packages/engine/tests/test_nvidia_coverage.py) reproduced
the mismatch with changing test responses. The [revised script](../../packages/engine/README.md#nvidia-export-coverage)
uses one snapshot for both operations and preserves its line endings. New reports also
record the reference data fingerprint. The historical coverage report has only the export
digest. No live export was retrieved in this check. There is no evidence that the two
historical responses differed. The original measurements and verdicts are unchanged.

### Targeted check of the missed join

A separate local PostgreSQL check used the recorded Purchase order binding and two
reference tables, without a named relationship or a model call. The original implementation
made no join check. With the [additional check](../../packages/engine/README.md#checking-references-outside-named-relationships),
one aggregate probe identified a type mismatch for all 60,480 filled values of
`logistics.goods_receipt.po_ref`. An independent join to `purchasing.po_header.po_id`
converted to text matched the same 60,480 rows. Discovery proposed no relationship.
[Regression tests](../../packages/engine/tests/test_native_references.py) exercise the check
on other table names and changing data.

This check did not run the full 147-table scope, Trino or either live model. The recorded
native discovery score remains five of six defects. P1 and D-186 remain open.

## Hybrid replay

**Discovery cleared P1 in this replay. Drafting tied native at 14/15.** The extra service
showed no accuracy advantage here. Keep the two original trial scores and D-186 open.
The [recorded measurements](T-001/hybrid/replay.json) are a separate experiment on
2026-12-19, on base `3a9cb4f` with the trial changes on `backend-ask-apps/hybrid-trial`.

### What changed

Both controls and the hybrid reused the original proposals. We rebuilt the four synthetic
catalogs in an isolated local stack, checked the data fingerprint against all four files,
matched the live inventory against all 147 NVIDIA tables and both scope sizes, and recomputed
profiles and join counts through Trino 484. No model ran. No stored outcome selected a
proposal. The questions, failures and mismatches were already known to the team.

| Proposals with fresh verification | Concepts | Properties | Joins | Binding precision | Exact defects |
|---|---|---|---|---|---|
| NVIDIA proposals | 15/21 | 42/77 | 12/17 | 57/98 | 4/6 |
| Hybrid | 21/21 | 75/77 | 17/17 | 96/98 | 6/6 |
| Native proposals | 21/21 | 77/77 | 17/17 | 98/98 | 6/6 |

The hybrid used the NVIDIA inventory and native scoped concepts, keys and named joins.
Of the 35 property misses in the original NVIDIA run, 20 were on the wrong table and 15 on
the correct table. The hybrid took 34 properties from NVIDIA where the column belonged to
the selected table and no other property of that concept proposed it. Native supplied the
other 43. The two disagreements both hurt accuracy. A weekly penalty rate pointed to a
signing date and a credit note reason to its identifier. Both need review. The native
control matched every binding without those substitutions.

The current native checks measured all six planted defects on both the hybrid and native
inputs, including the type mismatch across 60,480 filled references. Each produced 115
findings. The remaining 109 have no planted verdict. The four exact counts in the first
row come from adding those checks to NVIDIA proposals. Its original adapter reported none.

### Which questions worked

As in the original trial, drafting used the reference release independently of discovery.
For a single table, the selector preferred NVIDIA only where the validated table, columns,
aggregate and predicates agreed after alias normalization. It used native otherwise and
preserved named refusals. Each selected SQL statement passed the release check and Trino
plan validation before the trial read its figure. Eight NVIDIA and four native drafts
answered 12 questions, including the cross-catalog Q13. Both necessary refusals were
correct. The third refusal, Q10, cost one point. **14/15** ties the recorded native result.
A tie fails the strict drafting comparison.

In a **separate check after seeing the miss**, the [workshop transcript source](../../tests/reference-data/refdata/knowledge_material.py)
defines a goods receipt as the posting itself (`gr_def`). Under that interpretation, the
NVIDIA alternative counted 768 receipts without a delivery note, exactly the reference
count. This used extra context and a narrow diagnostic for missing-property counts.
It earns no point in the primary score. Never infer that a missing status is redundant
without evidence about the business event.

### Limits and next comparison

The trial sent 155 serial metadata and profile statements, 54 hybrid join checks and
24 statements for plans and reads. The controls and event probe are counted separately.
These are client statements. The experiment did not remeasure vendor compilation, source
concurrency, timeouts, spending or confinement. It cannot certify all five criteria.

Before a fresh comparison, freeze the same reviewed definitions, release, resource limits
and questions for each contender. Compare the native engine and the hybrid on unseen
questions, including event wording, payments, claims and cross-catalog joins. Keep all
refusals and errors in the denominator. The planned 60-question set is still in wave 3.

The [replay command](../../packages/engine/README.md#hybrid-replay) includes the optional
workshop check. Two design references, consulted 2026-12-19, are
[NVIDIA's description of expert certification](https://github.com/NVIDIA/auto-ontology#how-it-works)
and [Trino's plan validation](https://trino.io/docs/current/sql/explain.html#explain-type-validate).
The former informs the review step. The latter checks SQL syntax and semantics. Only the
measured results above describe this pinned trial.

## Join verification

On 2026-12-19 the [new run](T-001/hybrid/join-checks.json) repeated the [original replay](T-001/hybrid/replay.json)
with the changes on `backend-ask-apps/engine-verification`, base `97a4bca`. The current
generator produced a different fingerprint. We stopped that attempt and restored only
the four synthetic sources from the original archive into a disposable local stack.
All 168 table files (1,226,842 rows) and the schema digest matched the manifest.
The live trial scope covered the same 147 tables on Trino 484.

| Join verification | Original client statements | New client statements | Exact defects in both runs |
|---|---|---|---|
| Hybrid | 54 | 18 | 6/6 |
| Native proposals | 54 | 18 | 6/6 |
| NVIDIA proposals | 84 | 28 | 4/6 |

For these 64 probes, one aggregate returned both key types and three counts. Removing
128 metadata requests reduced client statements in this step by two thirds. This
does not measure latency, work inside the databases or model spend. The 155 metadata
and profile statements outside this step stayed the same. Both runs also used 24
statements to validate and read the selected SQL, plus two for the workshop check.

All three discovery summaries, all 15 individual outcomes and the separate event
check matched. Drafting stayed at 14/15. A fresh model comparison is still needed
to measure the effect of supplying permitted definitions and enforcing consistent
model verdicts. The archived release has no added definitions. No provider ran.

The [generated joins](../../packages/engine/trial/check_join_profiles.py) checked
eight further inputs in local Trino. Empty inputs preserved their declared types
through a schema change. One million references included 100,000 unmatched rows
covering 1,000 distinct missing keys. Duplicate target keys did not inflate counts.
These generated rows were separate from the archived sources.

For each of the four `ds-<catalog>` identities we sent `SELECT count(*)` to each
of the four tables listed under `additional_checks.catalog_access.tables` with the
trial rules enabled. All four own-catalog reads returned a positive count. The other
12 returned `PERMISSION_DENIED`. This checks read isolation only. The original
write and pass-through checks and the D-186 decision are unchanged.

## Invoice and refusal checks

A [separate local check](T-001/hybrid/invoice-checks.json) on 2026-12-19, base
`0a28311`, varied 10,000 synthetic invoices on Trino 484. It compared the saved
Q13 drafts with [rule R12](../../tests/reference-data/refdata/reference_model.py).
The rule compares each invoice to its order, uses the exact text of the order key
and excludes invoices at exactly 102% of the order value. An independent calculation
using decimal amounts identified 3,000 matches. Changing invoice lines alone should
leave that set unchanged.

| Invoice line amounts | Native count / correct records | NVIDIA count / correct records | Exact text comparison, count / correct records |
|---|---|---|---|
| Equal to invoice amounts | 5,000 / 3,000 | 0 / 0 | 3,000 / 3,000 |
| Low on a disjoint set | 5,000 / 3,000 | 3,000 / 0 | 3,000 / 3,000 |
| All equal to 100 | 5,000 / 3,000 | 8,000 / 3,000 | 3,000 / 3,000 |

NVIDIA compared against invoice lines, so it could get the total right while selecting
entirely different invoices. The saved native draft converted reference text to integers.
That accepted 2,000 padded or space-delimited references. A diagnostic variant converted
the order key to text instead and matched every reference result. This variant was
written after seeing the problem. It earns no trial credit. No model ran.

To repeat on local Trino, replace `{line}` in the recorded relation template with each
line expression, then append each query. The original source names were replaced with
the generated relations. Validate the plan under `t001_check` before each read. For
membership, repeat with only `i.invoice_id` as the outer projection. Compare the result
with IDs from 1 to 10,000 whose last digit is 2, 3 or 9. The [smaller regression](../../packages/engine/tests/test_trial_invoice.py)
also checks the effect of altering one order and duplicating an invoice line.

The trial now requires a single finite numeric cell for a fresh figure and an explicit
record of no execution for a refusal. A named gap must include the expected concept.
Swapping the two recorded refusals earns neither point. The [original scores](#summary)
are unchanged. This check compares words and cannot establish the meaning of arbitrary
paraphrases. Single numbers alone still cannot establish record membership.

## Checking typed reference keys

On 2026-12-19, base `49b05a6` with the changes on
`backend-ask-apps/text-reference-joins`, a [regression test](../../packages/engine/tests/test_text_keys.py)
submitted the recorded native Q13 comparison and the diagnostic comparison to
the validator with column types. The numeric conversion failed. The exact text
comparison passed. The archived replay still uses its original release.

A separate local Trino 484 memory catalog held 10,000 bookings with integer keys
1 to 10,000 and one parcel for each number. For numbers ending in 4 the reference
had a leading zero, 5 a null, 6 the word `unknown`, 7 the absent key `99999` and
8 surrounding spaces. The other five endings used the exact text of the key.

Two controlled proposals exercised the native retry loop. The engine made one
metadata request, two table profiles and one plan check. The first proposal
converted the text to an integer and never reached Trino. The second compared
against the integer cast to text. The independent `t001_check` plan and read
returned exactly 5,000 matches. A separate join profile measured 9,000 non-null
references, 4,000 unmatched rows and 2,002 distinct missing keys. This checks
validation and execution on a new domain. It does not measure how often a live
model proposes the correction.

## Reference checks across query blocks

On 2026-12-19, base `c52bf56` with the changes on
`backend-ask-apps/scoped-reference-joins`, all 12 recorded native SQL drafts and
15 NVIDIA drafts retained their original catalog verdicts against the archived
release. This check validated the catalog without running the saved SQL.

A separate local Trino 484 memory catalog held 30,000 shipments and 7,447 batches.
The batch numbers were 1 through 8,191, excluding multiples of 11. For shipment
number `n` from 1 to 30,000, the original reference was the decimal text of
`1 + (n * 48271) % 8191`. For remainders 0 through 6 of `n % 13`, respectively,
the fixture added a leading zero, added surrounding spaces, used null, used
`pending`, used `8192`, prefixed a plus, or appended `.0`. Other rows kept the
original text. A separate set comparison produced the expected IDs before each read.

| Query form | Expected and observed records |
|---|---|
| Common table expression with a renamed field | 12,581 |
| Nested derived tables | 12,581 |
| IN | 12,581 |
| NOT IN | 15,111 |
| Correlated EXISTS | 12,581 |
| IN with UNION ALL | 12,581 |

Each result matched the complete set of expected IDs without duplicates. The
2,308 null references belong to neither membership result. Each case used three
controlled proposals. The numeric conversion and trim stopped before planning.
Only the exact text comparison reached the native planner. Each case required
one metadata lookup, two profiles and one plan check. The independent checker
validated the six plans and read their results under `t001_check`.

The [database regressions](../../packages/engine/tests/test_scoped_key_results.py)
check the count changes on smaller inputs. The [scope tests](../../packages/engine/tests/test_scoped_joins.py)
also cover mixed-case aliases, independent aggregates and unapproved relationships.
These tests measure validation and retry behavior. No live model ran or received
the expected answers. The original scores are unchanged. D-186 remains open.

## Delivery rates with missing promises

The [additional run](T-001/hybrid/delivery-rates.json) on 2026-12-19 used
`e9af2e6` with the changes on `qa/delivery-rate-holdouts`. It repeated the
two saved October delivery questions on seven new datasets. Q04 covers all plants
and Q05 covers P300. The four archived queries passed on the original data.
The questions did not state the exclusion in [metric M01](../../tests/reference-data/refdata/reference_model.py).
No model ran again.

Each engine's saved SQL agreed with M01 in **4 of 14 cases**. Both counted deliveries
with no promised date in the denominator. The reference omits those deliveries.
All three seeded datasets exposed the difference. Examples for Q04 follow.

| Deliveries received in October | Eligible | Excluded | Both archived drafts | M01 |
|---|---|---|---|---|
| One on time, one late | 2 | 0 | 50.0% | 50.0% |
| Same two plus one without a promise | 2 | 1 | 33.3% | 50.0% |
| Three without promises | 0 | 3 | 0.0% | No figure |
| Seed 89 | 226 | 419 | 19.5% | 55.8% |

For the separate diagnostic we divided the on-time count by the count of eligible
promises and returned null for a zero denominator. It agreed in **14 of 14 cases**.
This query was written with the metric definition in hand and earns no drafting credit.

The [fixture and independent calculation](../../packages/engine/trial/delivery_data.py)
cover 1,635 deliveries, including repeated orders, missing receipts and month boundaries.
The original reference SQL independently reproduced all 14 sets of counts in DuckDB.
SQLite and Trino 484 returned the same 42 results to one decimal place, including the
null cases. Each Trino read followed a successful plan under `t001_check`. The inputs
were generated relations. Original trial scores are unchanged. A future drafting
comparison should give both engines the same definition and exclusion.

## Comparing drafts with the same definitions

On 19 December 2026 both [offline previews](../../packages/engine/README.md#shared-metric-definitions)
matched on all 15 questions. A second comparison limited to Q04 and Q05 also
matched. We verified each question against both archived runs on the original
synthetic reference data. The full input fingerprint starts with `12422b5279d1`
and the two-question fingerprint starts with `aa0ced0030e7`.

Every question, including both requests that should be refused, now has an
optional common glossary. It gives the name, definition, unit and exclusions for
M01, M03, M04 and M08. The glossary supplies the missing promise rule without
identifying the relevant measure for a question. It omits SQL, bindings, reference
amounts, scores and refusal reasons. A separate [adapter test](../../packages/engine/tests/test_metric_context_adapters.py)
captured outgoing requests in memory using a recording studio example.

This verifies the shared wording. Each adapter retains its own catalog handling.
The fingerprint includes the local scoring key so a changed target invalidates
the comparison. Neither adapter sees that key. The check cannot verify a live
server's contents. No provider ran and no score changed. Compare new drafts on the
same verified data and check their results on unseen inputs before awarding credit.

## Blank and absent delivery notes

On 19 December 2026 we checked the [Q10 alternative](#which-questions-worked)
again on [12,000 synthetic receipts](../../packages/engine/tests/test_receipt_notes.py).
The workshop definition establishes that the receipt represents a posting. It says
nothing about treating whitespace as a missing number. The executable
[R09 rule](../../tests/reference-data/refdata/reference_model.py) tests only for
null. In DuckDB 1.4.5 its matches were exactly the 1,000 IDs identified separately
in Python. The original native proposal was a refusal.

| Database | Saved NVIDIA count | R09 matches included | Extra IDs | Misses |
|---|---|---|---|---|
| SQLite | 4,000 | 1,000 | 3,000 | 0 |
| DuckDB 1.4.5 | 5,000 | 1,000 | 4,000 | 0 |
| Trino 484 | 7,000 | 1,000 | 6,000 | 0 |

Each value occurred 1,000 times. All three counted empty text, a single space
and three spaces as missing. DuckDB and Trino also counted the em space. Trino
counted tabs and line feeds too. All excluded the five nonblank text groups,
including a zero and the word `NULL`. We compared every contributing ID as well
as each count. Each Trino query passed plan validation under `t001_check`.

The separate null-only diagnostic returned the exact 1,000 IDs. Future replays
require one concept, a single status gap and one unambiguous property with an
`IS NULL` predicate before testing an alternative. The archived Q10 SQL no longer
qualifies. We checked that all 15 primary choices on the original release stay
the same. The historical 768 match, refusal and scores remain in the archive.
No new model ran.

## Conflicting property proposals

On 19 December 2026 we [compared three approaches](T-001/hybrid/property-checks.json)
to combining the same property suggestions. The two individual engines are controls.
The original hybrid considered only labels proposed by native and preferred
a unique NVIDIA suggestion on the scoped parent. A second experiment favoured
a column claimed by one label, then a
whole-word match on its name. It fixed both archived errors, but an obsolete
column can have the perfect name. On the deliberately difficult set this rule
made 64 mistakes, eight more than the original.

The revised trial keeps the native parent and its key on the NVIDIA inventory.
It accepts agreements and single suggestions within the requested scope. For
competing columns it checks whether the same engine reused a column or another
label has no alternative to it. If neither candidate wins, the property goes to
review. The final pass also withholds duplicate assignments. The revised trial
never uses the names experiment to break a tie.

Each cell gives **correct / wrong / withheld**. A withheld property receives no credit.

| Set | Labels evaluated | Native | NVIDIA | Original hybrid | Names experiment | Revised hybrid |
|---|---:|---|---|---|---|---|
| Archived proposals | 77 | 77 / 0 / 0 | 42 / 35 / 0 | 75 / 2 / 0 | 77 / 0 / 0 | 75 / 0 / 2 |
| Mirrored proposals | 288 | 184 / 48 / 56 | 184 / 48 / 56 | 192 / 40 / 56 | 200 / 0 / 88 | 200 / 0 / 88 |
| Misleading fields | 240 | 148 / 64 / 28 | 148 / 64 / 28 | 156 / 56 / 28 | 144 / 64 / 32 | 128 / 32 / 80 |
| Independent repeat | 2,048 | 1,280 / 512 / 256 | 1,280 / 512 / 256 | 1,312 / 480 / 256 | 1,373 / 301 / 374 | 1,228 / 240 / 580 |

On the archive, 42 pairs agreed and 33 native suggestions survived on their own
or after resolving a conflict. The penalty rate and credit note reason need review.
Only 37 of the 42 correct NVIDIA locations came with the correct parent from NVIDIA.
The location metric in the original trial remains unchanged.

The first two synthetic sets informed the revision. The independent repeat used a
separate fixture prepared without the selector, with a fixed key and table supplied
to both sides. It varied suggestions over 32 fields in rentals, energy, lending
and printing. Every pair of eight weighted choices was tested per field. Compared
with the original hybrid, 240 fewer choices were wrong, 84 fewer were correct and
324 more went to review. Where both sources were wrong, agreement alone could
still mislead. The sets measure how the selectors handle controlled errors.
They cannot predict the frequency of those errors on live data.

The [comparison](../../packages/engine/tests/test_property_comparison.py) uses the
same requested labels for each method and scores each physical location afterwards.
No live retrieval or model calls ran for this comparison. The production engine
choice remains open under D-186.

## Checking both ends of a join

The [19 December replay](T-001/hybrid/target-checks.json) used `b574527` with
the changes on `backend-ask-apps/join-evidence`. We verified the same 1,226,842
generated rows and the same reference fingerprint as the original trial. Trino
484 exposed 147 tables across the four catalogs. The engines supplied their
archived proposals. No provider ran again.

The former scorer could credit a finding on an unrelated target when its source
column and count matched. The [regression](../../packages/engine/tests/test_join_evidence.py)
reproduced this with another table, another column and a partial match. A finding
now records the target and overlap. Two independent membership queries, each
validated first under `t001_check`, reproduced the same counts as the profiles.

| Reference | Rows checked | Matched | Unmatched | Distinct missing keys |
|---|---:|---:|---:|---:|
| Invoice line to invoice | 121,400 | 121,083 | 317 | 110 |
| Goods receipt to purchase order | 60,480 | 60,480 | 0 | 0 |

For invoice lines the control tested whether the invoice ID existed in the invoice
table. For receipts it tested each non-null text reference against the purchase
order ID converted to text. The latter is a type mismatch even when all values
match. Both controls counted missing rows and distinct missing keys separately.
These four additional statements are outside the replay workload.

The revised hybrid and native checks each recovered six exact planted defects.
The same checks on the NVIDIA proposals recovered four. The revised hybrid
kept all 17 reference joins and made 75 correct property proposals, with two
sent to review. It submitted 18 join checks. The native and NVIDIA controls
submitted another 18 and 28 respectively. The shared profiles used 155 statements.

All 15 primary choices and scores matched the archive. Twelve plans and twelve
reads returned the expected figures. Two refusals correctly identified gaps
and Q10 remained an unnecessary refusal. The old Q10 alternative was excluded
before planning. The replay still scored **14/15**.

All eight additional join cases matched, including a million rows with 100,000
unmatched references to 1,000 different keys. The four allowed catalog reads
succeeded. Trino denied the other twelve. This checks the local rules and the
replay's statement counts. Live provider workload and cost remain unmeasured
for these changes.

## Ranked discovery on the selected parent

On 19 December 2026 we checked all 77 archived NVIDIA property suggestions
against the original release. Ten named a table different from their own concept's
table. Five of those ten named the right physical column, but the parent binding
was wrong. The archive contains the selected suggestions. It cannot tell us which
lower-ranked alternatives were available.

We tested the adapter from `36ee761` and the revision on the
[same synthetic responses](../../packages/engine/tests/test_nvidia_ranked_properties.py).
Sales, laboratory and repair orders use tables with the same name in different
schemas. Suggestions include another term on the same table, a column on a
different parent, stale references and a table outside the requested scope.

| Adapter observation | Earlier | Revised |
|---|---:|---:|
| Correct physical mappings among 21 supported requests | 3 | 21 |
| Unsupported requests left without a mapping, out of 12 | 6 | 12 |
| Properties assigned to another parent table | 12 | 0 |
| HTTP requests intercepted locally, including one export | 37 | 37 |

The revised adapter follows the supplied rank order within one scoped parent.
It skips an inconsistent suggestion and checks the next one in the same response.
A name shared by two eligible terms needs a matching identifier. A partial table
reference cannot establish a parent. A join requires a target attribute on
its own table. Only explicit boolean confirmation marks the join verified.

This tests selection given fixed rankings. It does not show how a live provider
would rank these fields. Compatibility with a new full export and the effect on
live discovery remain unmeasured. The original scores and D-186 are unchanged.

## Incomplete answers and missing evidence

We replayed the same [native completions](../../packages/engine/tests/test_completion_boundaries.py)
and [coverage and failure cases](../../packages/engine/tests/test_answerability_evidence.py)
against the adapter at `249a6c5` and the revision. The tests use intercepted
requests and synthetic catalog entries. In the first run 83 of 89 tests failed.
All 89 passed on the revision.

| Native behavior on the same inputs | Earlier | Revised |
|---|---:|---:|
| Unusable SQL replies sent to the planner, out of 8 | 8 | 0 |
| Unusable replies accepted as named gaps, out of 8 | 8 | 0 |
| Provider denials retried into a catalog refusal, out of 2 | 2 | 0 |
| Complete response controls passing, out of 2 | 2 | 2 |

The separate answerability check also rejected all 16 unusable replies.
On NVIDIA, the check now rejects a full score paired with a missing entity,
a numeric string and a malformed list. Each adapter rejects explicit errors
paired with apparent success. Coverage uses the original decimal before rounding
so a score just below the configured threshold cannot pass. A lower threshold
cannot override a named gap. If the public number would round a fractional
score to full coverage, the adapter returns the gap without a score.
The tests cover the handling of evidence at the adapter.
They do not measure live model accuracy or alter the original trial scores.

## Scoring a named refusal

The earlier scorer accepted a reference name anywhere in the list of missing
elements. The same list could earn credit for both refusal questions. Scoring
now checks one full label for the one gap in each question. Four reviewed
descriptions include both long answers from the original native run. These
are retrospective scoring aliases, separate from the engines and selector.

The [independent check](../../packages/engine/tests/test_refusal_holdout.py)
covers 192 synthetic examples from eight other domains. All versions received
the same successful catalog check. Each case had an expected outcome set
before comparison. The first revision missed all eight labels ending in
"key". We added that form alongside "ID" and reran the same cases.

| Scorer | Valid labels accepted out of 56 | Unsupported cases accepted out of 136 |
|---|---:|---:|
| Earlier, `c073219` | 52 | 48 |
| First revision | 48 | 0 |
| After adding the key suffix | 56 | 0 |

The final row is a retest after seeing the examples. We then held the scorer
fixed for a [second comparison](../../packages/engine/tests/test_refusal_replication.py)
on 16 new concepts. The earlier scorer accepted 221 of 224 valid labels and
128 of 304 unsupported cases. The revised scorer accepted all 224 valid labels
and rejected all 304 unsupported cases. These examples test the scoring rules.
They do not measure how often a provider refuses correctly. A qualifying
reason must be present. The scorer does not interpret its prose.

We checked all 30 archived judgments against the original reference volume
without writing the reports. Native retained 14 of 15, NVIDIA 12 of 15.
All 15 hybrid selections stayed the same. Replay preserves the original
attempt counts, including the two attempts on native Q13. The unused NVIDIA Q15 proposal
now retains its earlier execution and failed read during replay. Ambiguous
JSON fields or numbers that would change on a round trip stop the batch
before any report is written.

## Numeric scoring and report verification

We compared the scorer at `20fd118` with the revision on the same numeric
inputs. An [integer-based reference](../../packages/engine/tests/test_numeric_replication.py)
covered 318 counts, 452 amounts and 883 rates. Both versions agreed with
all 1,653 expectations. That set did not expose errors in longer decimals.

A [separate comparison](../../packages/engine/tests/test_numeric_boundaries.py)
used exact fractions at 12, 24, 30 and 36 decimal places, on each boundary
and one unit of the last place either side. The amount reference uses
an inclusive one-cent interval. The rate reference includes the lower
half step and excludes the upper half step.

| Scoring errors across 7,008 comparisons | Earlier | Revised |
|---|---:|---:|
| Amounts accepted outside tolerance | 32 | 0 |
| Rates accepted outside tolerance | 283 | 0 |
| Rates rejected inside tolerance | 284 | 0 |

Decimal arithmetic could lose the digit that distinguished an overage
from exactly one cent. Rounding the difference away from zero keeps an
overage outside the interval. A share is rounded to a thousandth before
conversion to a percentage, preventing a second rounding at the boundary.

We used the [read-only check](../../packages/engine/README.md#verifying-both-original-reports-without-writing)
with the original synthetic reference volume. Every stored judgment matched.
Native retained 14 of 15 and NVIDIA 12 of 15. Both report checksums stayed
unchanged. This checks scoring of stored answers. It does not measure new
provider responses, execute SQL or change the engine decision.

## Sharing evidence on unchanged sources

The [local Trino 484 comparison](T-001/hybrid/shared-joins.json) used the same
147 synthetic tables and the same four archived proposals as the earlier
join verification. We ran the original code at `fc0bfc5`, then the revision
with and without [sharing](../../packages/engine/README.md#sharing-join-counts-on-a-frozen-trial).
The original and the revised default submitted the same number of statements.

| Checks on the four catalogs | Requested | Submitted separately | Submitted with sharing |
|---|---:|---:|---:|
| Hybrid joins | 18 | 18 | 18 |
| Native joins | 18 | 18 | 0 |
| NVIDIA joins | 28 | 28 | 15 |
| Metadata and profiles | 155 | 155 | 155 |
| Draft plans and reads | 24 | 24 | 24 |
| Total | 243 | 243 | 212 |

The three controls requested 64 counts on 33 distinct directed column pairs.
Hybrid ran first, so all 18 native checks found their counts already available.
Reversing the order changes which control submits a read. Sharing removed 31
client submissions, 48.4% of join statements and 12.8% of the comparison total.
This measures the comparison workload. It does not establish a speedup for
standalone discovery or count the work inside a source database.

The 33 sets of counts, the three verified discovery results and all 15
selected answers matched across runs. Hybrid and native each retained six
exact defects and NVIDIA retained four. The hybrid still answered 14 of 15
correctly. In a separate SQLite check, 140 requests across 56 directed pairs
matched independent Python counts. A new run picked up a repaired target.

## Metadata read by the trial adapter

We compared the earlier adapter at `57ec785` with the revision on the same
four Trino 484 catalogs. For each catalog the adapter sent one column lookup.
The earlier query returned every column in the requested schemas and discarded
unrequested tables in Python. The revised predicate pairs each schema with
its requested tables. The adapter still checks the returned rows.

| Selection in trial inventory order | Requested tables | Earlier column rows | Revised column rows |
|---|---:|---:|---:|
| First table of each source | 4 | 692 | 27 |
| Every fifth table starting with the first | 30 | 2,036 | 428 |
| All tables | 147 | 2,036 | 2,036 |

The resulting table and column lists, order and types agreed for every selection.
The figures measure metadata returned to the adapter. They do not measure
the connector's internal scans. An [independent SQLite set](../../packages/engine/tests/test_metadata_scope.py)
covered 130 selections across 27 synthetic tables with colliding names,
apostrophes, spaces and quoted catalogs. The revised queries returned the
requested 1,350 column rows without omissions or extras.

We also compared profiles of all 2,036 columns. The two versions each
submitted 210 profile statements, excluding the independent plan checks.
Filled counts, distinct counts, latest dates and the sets of 4,412 value
labels across 649 columns agreed. The order of equally frequent values
can change because the revision sorts ties by text.

In a separate Trino check, one column grew from two distinct values to
500. No values were returned for that group. The adapter also checks the
returned group before passing any examples to the model. The two counts
cannot detect substitutions that preserve both counts. This experiment
made no provider calls and did not measure new discovery accuracy.

### Value hints for each question

The native engine used to keep profiles by table name across questions and
discovery. A [regression test](../../packages/engine/tests/test_draft_hints.py)
reproduced an earlier value appearing in a later prompt after its column
disappeared. The engine now requests a new profile for just the current
properties without explicit state mappings. Attempts to correct the same
draft share one context. No example survives to the next call.

We compared two successive answerability requests on the same engine instance
per version, using Q01 and Q02 of the unchanged synthetic release on Trino 484.
Both versions used the adapter from b88e19c. A local recorder captured the
prompts. The counts exclude separate validation plans.

| Measurement | Previous | Revised |
|---|---:|---:|
| Tables profiled on the first request | 21 | 21 |
| Columns profiled on the first request | 137 | 75 |
| Example values returned on the first request | 215 | 92 |
| Statements on the first request | 44 | 37 |
| Statements on the second request | 4 | 37 |
| Statements across both requests | 48 | 74 |

Both prompts matched their earlier text exactly. The second request used to
reuse old profiles. Fresh profiles cost more on repeated calls. These counts
do not establish a latency improvement or a new answerability score.
No external model was contacted.

In a separate simulation with changing metadata, caller subsets and 32 retries,
150 of 224 prompts previously disagreed with the expected examples across
192 requests. All 224 matched after the change. Metadata and profile statements
rose from 195 to 426 on those inputs.

A separate [join test](../../packages/engine/tests/test_text_keys.py) reproduced
a lossy comparison reaching the planner when two columns of the same name had
conflicting types. Changing column order changed the outcome. Both current
and fallback metadata now stop the request before the model or planner in
all 16 cases covering either endpoint, spelling and order. The engine treats
that ambiguity as a source error, never a missing business concept.

#### Grouping the profile reads

A local experiment replayed the 33 profile statements for Q01 on the same
fixed data. It grouped count statements and value statements separately
within each source using `UNION ALL` and a statement index. Count results
were packed into arrays of strings. We compared each group's rows with the
original as a multiset after converting non-null cells to text. All 33 results
matched on every pass.

After warmup, we ran each option three times in varying order. Times exclude
the four metadata statements and separate validation plans. Client time covers
serial submission and fetching all rows. CPU sums the Trino statement statistics
for each pass. The table shows medians across the three passes.

| Maximum statements per group | Submissions | Client seconds | CPU milliseconds |
|---|---:|---:|---:|
| Individual | 33 | 4.522 | 1,926 |
| 2 | 19 | 4.173 | 2,460 |
| 4 | 13 | 3.281 | 2,536 |
| 8 | 9 | 3.724 | 3,082 |

Each pass processed 771,234 rows with 1,611,836 physical input bytes and no
spills. Groups of four gave the lowest median client time here, with 32% more
CPU than individual submissions. Three passes on one local workload are too
few to choose a default. The engine still submits profiles individually.

### Drafts on filtered releases

A concept with no fields left after filtering used to interrupt qualification
of the entire draft, even when the query used a different table. A second issue
affected releases with visible fields. The validator expanded a physical
`SELECT *` against those fields, but the original SQL would ask the database
for every column. Native drafting and the trial checker now require explicit
columns from physical tables. They allow `COUNT(*)` and wildcards over
subqueries whose outputs have been checked. Positional renaming on a physical
table is refused because the visible list does not establish physical order.

The [regression cases](../../packages/engine/tests/test_release_projections.py)
include all 32 subsets of five fields and 320 projection and filter checks.
A separate 146-case review found 30 incorrect approvals involving unresolved
inputs to `HAVING`. All 146 matched the expected decisions after the correction.
A sort on an unambiguous output alias remains valid. Trino 484 accepted the
bare alias and both tested levels of parentheses.

Another review found that rewriting aliases could hide an input to a grouping
or aggregate filter. In a three-row Trino experiment, the alias of one column
was also the name of a second input. Grouping by both original inputs produced three groups despite
the common projected value. Grouping and filtering now resolve input names
before accepting a draft. An independent set of 495 checks covered name
collisions and sorting. All decisions agreed with the expected scopes.

On the synthetic release, we gave each of the 21 concepts its own catalog with
no visible fields. All 21 counts passed the checker and Trino validation.
The checker withheld all 42 physical wildcard drafts before planning. With
the original release, we replanned and read the 12 native and 15 NVIDIA SQL
statements under the trial checker identity. All 30 original judgments agreed,
including the three entries without SQL. NVIDIA Q15 returned a single null
aggregate again and received no credit. The original totals stayed at 14/15
and 12/15. There were no model calls. This evidence covers our checker and
does not prevent a provider from running SQL inside its own service.

### Bounded value groups for drafting

The earlier batching experiment grouped several tables into one statement
and increased CPU. Here we kept tables separate. For a database table with
up to eight selected columns, each branch groups one typed field, including
nulls, and retains at most 14 groups. If there are 13 distinct non-null
values, the column contributes no examples. A null group cannot hide the
thirteenth value. The adapter checks group counts and frequencies in Python.
This is a limit on groups passed to the window calculation. The database may
still read every row or scan a table several times.

We tested a preliminary version across all four catalogs. Physical input
rose from 1,611,836 to 3,204,837 bytes for the profile reads alone. All of
the increase was on the file catalog. The next experiment kept the
original file reader. Discovery still needs the full profiles.

#### Three database catalogs, experimental

On 19 December 2026 we used both readers for the same 15 reference questions,
alternating which reader went first. Each request refreshed its own examples.
A local recorder captured the answerability prompts. All 15 pairs of prompt
texts matched. For each pair we compared the selected 75 fields across 21
tables, including all 92 labels, their order, and the counts for fields
with labels. No external model was contacted.

The [30 measurements](T-001/profiling/requests.csv) include four metadata
statements per request. The client timer covers only the sequential profile
queries, including fetching the results. Trino counters include the metadata
reads. Separate plan checks are excluded.

| Measure | Fresh full profiles | Bounded groups |
|---|---:|---:|
| Statements per request | 37 | 26 |
| Statements for all 15 | 555 | 390 |
| Median client time per request, profiles only | 4.842 s | 4.076 s |
| Total Trino CPU | 31,134 ms | 16,162 ms |
| Median rows processed per request | 771,371 | 393,473 |
| Physical input per request reported by Trino | 1,620,735 bytes | 1,620,735 bytes |
| Highest single statement peak memory | 3,517,880 bytes | 10,492,816 bytes |
| Slowest individual profile read | 0.748 s | 0.830 s |

For the three-catalog experiment, total CPU fell by 48%. The largest individual
memory peak grew on the first bounded request. Neither reader spilled to disk. The counters describe Trino.
They do not measure each remote database's own work, model time or drafting
accuracy. Q12 took longer with bounded groups.

#### Checking the other tables

The release contains 21 of the 147 tables. We took the first one to eight
columns of each remaining table, cycling through those widths in inventory
order and alternating the first reader. All 558 field decisions and 1,441
labels across 203 populated groups agreed. The 126 tables included 123 from
`erp` and one from each other catalog.

For this single pass the number of submitted profile statements fell from
168 to 126, but client time rose from 20.401 to 27.036 seconds. On the 123
ERP tables alone, client time rose from 19.617 to 25.783 seconds and Trino
CPU rose from 3,270 to 5,556 ms. We therefore kept the ordinary reader for
ERP, too. The other tables informed the choice and cannot serve as a blind
evaluation of that choice.

#### Selected configuration for two catalogs

The first T-001 revision used bounded groups for `fin` and `wms`
only, up to eight selected columns per table. ERP, files,
other catalogs and wider selections use the ordinary profile. We repeated
the [same paired comparison](T-001/profiling/selected.csv), with fresh
controls. All 15 pairs of prompts and field comparisons matched again.

| Measure | Fresh full profiles | Selected reader |
|---|---:|---:|
| Statements per request | 37 | 32 |
| Statements for all 15 | 555 | 480 |
| Median client time per request, profiles only | 4.548 s | 4.019 s |
| Total Trino CPU | 28,986 ms | 16,389 ms |
| Median rows processed per request | 771,371 | 472,618 |
| Physical input per request reported by Trino | 1,620,735 bytes | 1,620,735 bytes |
| Highest single statement peak memory | 3,517,880 bytes | 4,265,680 bytes |
| Slowest individual profile read | 0.423 s | 0.486 s |

For this release, the selected reader used 43% less Trino CPU and took
12% less median client time for profiles than its paired control. The highest
individual memory peak and slowest statement both increased. No statements
spilled. Two fresh requests took 64 statements, down from 74. Reusing
potentially stale examples used to take 48.

We then checked different column selections on all six tables in each of
`fin` and `wms`. For each table we took the last column, up to the last
eight columns and, where available, up to eight columns outside the reference
bindings. These were synthetic inputs with a separate selection for each
test, independent of the model. All 32 pairs agreed on 104 field decisions
and 239 example labels. Columns can appear in more than one selection.

The single pass used 32 profile statements instead of 57. Total client time
fell from 11.351 to 6.282 seconds and Trino CPU from 6,866 to 2,268 ms.
For the wider selections, Trino processed 875,225 rows instead of 642,292.
A lower statement count does not guarantee fewer rows processed.

A [separate check](../../packages/engine/trial/check_draft_profiles.py)
generated nine relations in Trino 484, with zero to one million rows. Direct
Python counts agreed for every group and returned label count on eight typed
columns. The last 12 input rows of the 4,108-row case introduce 12 rare
codes after a run of 4,096 identical codes. The reader returned no examples
for that field. The independent SQLite freight test also matched all 344
expected examples with rows in both orders.

### State values in native prompts

A stored code with an apostrophe could appear as an invalid Trino literal.
A line break in a label or code put part of a mapping on another prompt
line. The [regression cases](../../packages/engine/tests/test_state_values.py)
exercise the shared catalog text for answerability and SQL drafting.
Before the fix, 36 cases failed.

Simple labels retain the existing notation. The native engine doubles
apostrophes in stored SQL strings. If a label needs delimiters or a stored
value contains a control character, the entire set of ordered label and
value pairs goes on one line as JSON. These mappings come from the supplied
release. Reading them requires no example query.

In 36 separately validated local Trino 484 queries, all 1,728 combinations
of three characters from a 12-character alphabet returned the original
strings. The alphabet included apostrophes, spaces, combining marks, a
backslash and non-Latin characters. An independent offline set recovered all
1,917 pairs across 838 cases. The original synthetic release has nine mappings
on two state properties. Its complete catalog text and types were identical
to those before this fix. The original scores are unchanged. This check
measures representation, with no new evidence about a model's choice of state.

### Preserving both controls on a repeat

A second run of either provider's full discovery or drafting command could
replace the report used for the original comparison. This also happened
when the new drafting run produced only unavailable answers. The runners
now save a repeat in its own local directory and print the path. The
[read-only comparison](../../packages/engine/README.md#keeping-the-original-controls)
can use either or both selected drafting reports against the same reference.
Explicit rescoring remains an in-place operation for a disposable checkout.

In an isolated directory we used the four archived synthetic reports for
96 writes with eight workers. All 96 complete repeats had different paths
and matched the corresponding original payload. We verified all four pairs
of original and selected drafting reports against the local reference.
The unchanged results were 14/15 native and 12/15 NVIDIA. All four original
files stayed byte-identical. These were storage checks using existing reports,
with no provider calls.

The writer closes the staged report before making it available. Windows
uses a rename that refuses an existing destination. Other systems use a
hard link. In a separate concurrency test with 128 synthetic writes on
Windows, four originals and 124 repeats survived. The same writer functions
in an isolated Linux Python 3.12.12 container preserved four originals and
252 repeats in 256 writes. Both tests checked every saved payload.

[Regression tests](../../packages/engine/tests/test_provider_runs.py) also
cover simultaneous creation of a first report, interrupted writes,
an unavailable archive, failed provider calls and incompatible inputs.
The file checks do not isolate concurrent provider logs or protect reports
from an explicit rescore.

### Mandatory links in drafted joins

The validator previously accepted `JOIN ... ON true` even on two concepts with
no relationship. A less obvious error, `ON a.id = b.id OR a.id IS NULL`,
associated each missing key with every row on the right. A third join could
also reuse the equality of the first two tables. Merely checking a total can
miss the error. In one regression two pairs passed with the approved key and
two entirely different pairs passed with a shifted key.

Each explicit join now has to require an approved key between its two inputs.
The [conditions](../../packages/engine/tests/test_join_conditions.py) include
grouped joins, nested queries, repeated aliases, numeric conversions, mixed
expression lists and union branches. Only a corrected native draft reached
the test planner. The checker withheld an unrelated vendor join and retained
the vendor execution flag.

| Independent SQLite check | Requests | Correct at 6e0dea6 | Correct now |
|---|---:|---:|---:|
| Valid links | 168 | 168 | 168 |
| Missing or incorrect links | 324 | 20 | 324 |

The reviewer compared row identities and multiplicities with a separate
Python enumeration. The main set combined five source shapes, four join
directions and 21 predicates, plus 12 `USING` and ten chain cases. A second
set covered 40 projected keys and ten repeated table aliases. These are
synthetic tests of the validation rule, separate from the provider scores.

The [reproducible check](../../packages/engine/tests/test_join_pairs.py)
uses nine other inputs, including empty relations, duplicate and missing
keys, skew and integers beyond 32 bits. All 144 queries agreed on all
4,496 output rows in both SQLite and Trino 484, including unmatched outer
rows. Trino validated each plan before reading. In `packages/engine`, run
`python -m tests.test_join_pairs --port 18087` with the port of the local
trial instance. It uses generated values and the trial checker identity.

The same reference data returned the recorded results for all 27 original
queries, including the single NULL for NVIDIA Q15. All 30 judgments stayed
the same, 14/15 native and 12/15 NVIDIA. The original release has no key
types. Its Q13 numeric conversion still needs the separate typed check.
No new model responses were collected.

### Verifying saved SQL against the release

A correct number could earn credit even if its saved query used a field
outside the release. The offline programs checked the recorded catalog
flag without establishing whether the query deserved it. A wrong answer
could also distort the separate count of out-of-scope drafts.

The [verification command](../../packages/engine/README.md#verifying-both-original-reports-without-writing),
rescorer and hybrid replay now resolve the submitted SQL and check again
when the trial adds catalog names. Each query must agree with its saved
verdict. A rejected or absent statement cannot have a checker plan or
figure. An explicit failed plan cannot yield a figure. Older reports
lack the plan field. The recorded provider execution flag remains separate.

| Check on local synthetic inputs | Outcome |
|---|---|
| 27 archived statements, each changed seven ways in separate copies | 54 consistent copies accepted and 135 conflicting copies rejected |
| Independent releases, results and catalog changes, 180 cases | 78 accepted and 102 rejected in each of the three programs |
| Duplicate table identities or conflicting relationship names, 30 cases | All rejected before rescoring could write |
| Both providers, preview and ordinary start, three invalid source or schema combinations | All 12 stopped before changing the run label or contacting a provider |

The 189 copies included an equivalent query and a correctly recorded
rejection for every statement. The other five variants used a hidden
column, wildcard, missing join key, unapproved relationship or false
rejection. The original reports stayed byte-identical.

The independent rows in the table use a corrected fixture. The first
210-case set contained a table in `fin.purchasing` in 202 references.
Only `fin.dbo` is configured on that source. All 202 invalid references
were rejected, including when a query ignored that table. The other
eight cases split evenly between accepted and rejected. The separate
210-case set moved that table into `fin.dbo` and tested ambiguity using
an unqualified table name in two configured schemas. All three programs
accepted 78 and rejected 132 without writing on any rejection.

The offline check cannot certify the origin of a report or recompute a
number from a stored query. We separately validated all 27 plans and read
the same synthetic data through Trino 484. All results and judgments matched,
including the NULL with no credit. Native retained 14/15 and NVIDIA 12/15.
The release used for both original reports has no key types. This comparison
does not replace the typed checks or measure new provider responses.

### Checking release bindings before adapter calls

A relationship could contribute columns even when a named endpoint
belonged to a different table. Two spellings of the same table could
also cause a text reference to lose its type. The [binding tests](../../packages/engine/tests/test_release_bindings.py)
cover standalone SQL validation plus drafting and answerability through
both adapters. They observe lookups, prompts, requests and plans.

| Independent controls | Accepted | Stopped |
|---|---:|---:|
| Supplied catalogs, five validation and adapter paths | 480 | 1,380 |
| Current metadata returned to the native adapter | 72 | 144 |

All expected outcomes agreed. In the first 1,400 invocations before the
fix, all 360 valid controls passed, while 1,040 ambiguous inputs either
passed or reached metadata before rejection. The final set added 460
checks, including 120 for conflicting metadata spellings found in review.
Invalid supplied bindings now stop before any lookup or provider call.
Conflicts on table identities or join keys first observed in current
metadata stop after that lookup. Duplicate metadata on other fields
suppresses the affected examples.

We replayed both sets of 15 fixed responses using the same type information
for all 21 release tables from local Trino 484. The native adapter received
one recorded proposal per question, with fresh metadata and examples.
The NVIDIA adapter received the archived SQL through a local test transport.
The checker validated plans and read the synthetic reference for all 26
admitted SQL drafts. The results agreed with the stored figures, including
the one NULL. No live model or external provider was used.

| Fixed inputs | Native | NVIDIA |
|---|---:|---:|
| Original release without key types | 14/15 | 12/15 |
| Current types and one recorded response | 13/15 | 12/15 |

The difference is Q13. The original numeric conversion happened to give the
expected count but can conflate padded references. With current types the
native adapter withheld it before planning. A separate controlled retry used
the [text comparison template](T-001/hybrid/invoice-checks.json), originally
tested on a separate fixture. We qualified its table names for the original
reference data. Only the corrected proposal reached planning. It matched
the [Q13 expectation of 1,380 invoices](T-001/drafting-native.json).
The test supplied this diagnostic. It adds no credit to either score.

The original reports remain unchanged. The typed replay measures what happens
to fixed proposals. It cannot predict how a live model will revise a draft or
show that the vendor's own execution is confined to the supplied release.

### Database work for draft examples

A lower Trino statement count hid extra CPU work on both database
containers. We kept the same four synthetic sources and measured the
two catalogs where [bounded grouping](#bounded-value-groups-for-drafting)
was selected. A first [ordinary versus bounded comparison](T-001/profiling/connector-bounded.csv)
showed how the work moved. For 16 passes on SQL Server, container CPU
time increased from 7.59 to 14.28 seconds. On MySQL it increased from
4.86 to 11.76 seconds. Both services sent fewer bytes.

For two to eight fields we now count non-null and distinct values in
up to 64 rows first. Thirteen different values already prove a column
is ineligible. A smaller count proves nothing about eligibility. Even a
field with only nulls in the subset must go through full grouping before
the reader supplies a label. Single fields keep the previous query.
The subset yields counts only. There is no sample of labels in the prompt.

Each comparison used five tables per source. For each of eight pairs,
the ordinary or previously selected reader and the candidate took turns
going first. Each timed block covered two passes over the same five
tables. Metadata, plan validation and warmup were separate. We used the
local trial checker with no provider call and no change of run label.
Independent full group counts and a separate sort checked the 17 fields
and 12 labels in `fin` and 14 fields and 26 labels in `wms`. Every
timed result agreed, including decisions to omit examples.

The first candidate [comparison against ordinary profiles](T-001/profiling/connector-ordinary.csv)
showed a 15% reduction in SQL Server container CPU and 25% on MySQL.
We subsequently tightened the consistency check on group frequencies.
The SQL stayed the same. The [comparison against the previous reader](T-001/profiling/connector-paired.csv)
used that final check.

| Container | Reader | Statements | CPU seconds | Sent bytes | Total seconds |
|---|---|---:|---:|---:|---:|
| SQL Server | Bounded groups | 80 | 12.59 | 38,920,200 | 16.78 |
| SQL Server | Count first | 128 | 5.73 | 14,371,794 | 14.16 |
| MySQL | Bounded groups | 80 | 12.26 | 31,266,430 | 15.00 |
| MySQL | Count first | 128 | 3.64 | 1,627,796 | 12.80 |

Across these two services the new reader used 62% less container CPU and
sent 77% fewer bytes. Both measures improved in all 16 pairs. Elapsed
time fell by 15% in total and improved in 14 of 16 pairs. The price was
60% more profile statements for these ten tables. We kept the change
because fewer submissions had more than doubled database CPU in the
first comparison. Each arm ran its queries in sequence.

A separate [comparison of all 15 questions](T-001/profiling/prefilter.csv)
alternated which reader ran first after a warmup. Each pair produced
the same prompt and the same profiles on 21 tables, 75 fields and 92
labels. No model was called. Client time covers the profile reads only.
The statement and Trino counters also include four metadata lookups
per question. Validation plans are separate.

| Measure | Bounded groups | Count first |
|---|---:|---:|
| Statements per question | 32 | 38 |
| Statements for all 15 | 480 | 570 |
| Total client time | 64.061 s | 58.908 s |
| Median client time | 4.156 s | 3.891 s |
| Trino CPU | 18,573 ms | 13,105 ms |
| Rows processed | 7,089,270 | 4,711,650 |
| Physical input | 24,311,025 bytes | 24,311,025 bytes |
| Largest statement peak memory | 2,270,736 bytes | 2,374,136 bytes |

Trino CPU fell by 29% and total client time by 8%. Q04 and Q07 took
longer. The new count also exceeds the 37 statements from the earlier
ordinary run by one. Neither arm spilled. Twelve separate generated
relations from zero to one million rows matched direct Python counts
in Trino 484, including the boundary at 64 rows and a thirteenth label
first appearing after 4,107 rows. The trial scores are unchanged.

The measurements use differences in cgroup `usage_usec` and `eth0`
byte counters read at either end of each block. The collector checked
the Compose project, service, instance, health, start time, restart count,
interface and counter direction. Each service also had three five-second
idle windows. The totals include background activity, health checks and
the local counter reader. They are whole-container observations. They
cannot establish per-query scans, database statements or performance on
a client system. A SQL limit alone cannot bound work at the connector.

Two reads need not share one snapshot. The consistency checks withhold
impossible groups but cannot detect every change between reads. An update
that preserves the observed counts can escape detection. Results from
these fixtures do not justify enabling this on other connectors.

### Source evidence for a matching figure

A correct total can come from the wrong records. On a five-invoice check
the order rule selected 11 and 37. The archived NVIDIA line comparison
selected 29 and 48. Both returned two. The previous trial scorer credited
both. It now withholds credit for the line comparison because no order
source contributed to the answer.

For numeric questions the scorer follows the result through the qualified
query. A row count can depend on a filter, a join or the rows of a
subquery even when the projection is a literal. Counting a scalar aggregate
that always returns one row is different. The scorer excludes unused query
blocks, discarded fields, inactive branches and several constant expressions.
It ignores table lists reported by the provider. A source mismatch is scored
as an incorrect answer. The catalog check, plan validation, figure and
provider execution record remain separate observations.

The source list comes from the scoring question. Neither adapter nor the
hybrid selector receives it for this check. Fresh grading, verification and
offline rescoring use the same test. No new SQL goes to the planner or data
source. A static trace cannot prove that a predicate implements a business
rule. It can miss indirect contributions such as duplication on an outer
join, or accept a redundant expression it cannot simplify.

An independent set of 204 fresh results and 148 saved cases previously
received credit for all 180 unsupported totals. After the change all 180
lost credit and all 172 positive cases kept it. Twelve more cases checked
inactive filters and membership subqueries. Five needed credit and seven
did not. All twelve matched the independent judgments. We also replayed
the 27 original SQL results and verified all 30 historical judgments.
Native stayed at 14/15 and NVIDIA at 12/15.

#### Invoice identities on unseen inputs

The [generated inputs and observations](T-001/hybrid/invoice-sources.json)
use Trino 484, 3,072 orders, 49,152 invoices and 98,304 invoice lines in
each variant. Keys above 2^53 and padded strings deliberately exceed the
[reference generator](../../tests/reference-data/refdata/fin.py) width of
ten characters. These are generated query inputs. All three [fixed comparisons](T-001/hybrid/invoice-checks.json)
saw the same inputs. Each count and a second projection of the invoice IDs
passed plan validation before the read. An independent Python calculation
used exact reference text, integer cents and the strict test
`100 × invoice > 102 × order`. It also reconstructed the two proposals
separately. All twelve observed counts and identity sets matched their
respective calculations. An [offline test](../../packages/engine/tests/test_trial_invoice.py)
rechecks the recorded sets using decimal arithmetic and the SHA-256 digest
of sorted integer IDs, each followed by a line feed.

Each cell below shows **selected / correct IDs**. The rule matched 12,288
invoices every time. Repricing replaced 3,072 of those invoices.

| Input | Native numeric conversion, original release | NVIDIA line comparison | Separate text comparison |
|---|---:|---:|---:|
| Two lines adding up to the invoice | 24,576 / 12,288 | 0 / 0 | 12,288 / 12,288 |
| Low line totals on unrelated invoices | 24,576 / 12,288 | 12,288 / 0 | 12,288 / 12,288 |
| Low line totals on a mix of invoices | 24,576 / 12,288 | 12,288 / 6,144 | 12,288 / 12,288 |
| Same mixed lines after repricing orders | 20,480 / 12,288 | 12,288 / 4,096 | 12,288 / 12,288 |

With the text and integer key types supplied, the trial withheld the native
conversion before planning in all four cases. Its membership counts above
come from a separate run under the historical untyped release. The NVIDIA
proposal passed the typed release and plan checks, but all three apparent
ties lack order evidence and earn no credit. The text comparison is an
independent diagnostic. Neither engine receives its results.

A separate SQLite holdout varied line totals five ways across 24,576
invoices and 2,048 orders. In one case the line comparison selected 4,096
invoices with no overlap with the 4,096 required. The text comparison matched
the expected IDs on every variant. These checks use generated inputs and
fixed SQL. No model was called and the original reports are unchanged.

### Checking profiles before discovery

Previously, a profile for a different table could contribute labels to a
model prompt, a binding to the wrong parent and a defect on a table outside
the request. A field present only in a profile could also trigger an inferred
join check. We reproduced both cases with generated data.

Both adapters now check the request before starting discovery. They reject
ambiguous labels, unbound relationship endpoints and table names that
collide when written as one dotted name. The NVIDIA trial also checks before
explicit compilation or export. This does not change the vendor's connection
permissions or limit its own compilation to the requested tables.

Native discovery checks the complete table list before profiling. Each
profile must belong to its table and contain exactly its columns with the
same types. The adapter checks counts and labels before the first prompt,
including on tables without named concepts. A malformed inventory stops
the run without disclosing the offending value. A draft can proceed without
optional examples. Local comparison checks the same inventory before any
join probe, even on a frozen run.

The Trino reader rejects inconsistent counts before a second read for
examples. Four local casts on Trino 484 confirmed the text forms of UTC,
Europe/Paris and fixed offsets of +02:00 and -04:30. The date check
recognizes fractional seconds, validates the calendar and checks offset
minutes. This change does not revise how the existing freshness rule
compares local dates across time zones.

An independent set of 218 generated cases kept 75 valid inventories and
rejected all 143 invalid ones. Another set of 360 valid cases preserved
the expected bindings and counts, including partial examples, empty strings,
reordered columns and same-named tables from different sources.

We also ran the same discovery comparison twice locally on Trino 484, before
and after the checks. The native adapter received recorded choices from the
[original proposals](T-001/discovery-native.json) and fresh aggregate
profiles from all four synthetic catalogs. All 39 prompts had the same
combined digest. The 147 tables covered 2,036 fields and 4,412 example
labels. Each run submitted 236 reads through native discovery and another
64 to recheck the three proposal sets. Each read had a separate validation
plan. All three result digests matched their controls.

| Rechecked proposals | Concepts | Properties | Relationships | Exact defects |
|---|---:|---:|---:|---:|
| Native | 21/21 | 77/77 | 17/17 | 6/6 |
| NVIDIA | 15/21 | 42/77 | 12/17 | 4/6 |
| Hybrid | 21/21 | 75/77 | 17/17 | 6/6 |

The defect counts include the local checks on fixed proposals. The original
native and NVIDIA runs remain at 5/6 and 0/6 respectively. No live model or
external service produced new proposals in this comparison.

### Competing discovery proposals

A repeated concept could select a different table for properties and
relationships when the model returned the same proposals in the opposite
order. A second issue affected keys. Repeating the same observation could
multiply a defect, while contradictory keys could still cause reference
checks.

Native discovery now retains distinct proposals, including separate reasons
for the same choice. It asks for properties and a named join only when
the relevant concepts each identify one table. It checks each bound
table's fields once. A declared key takes precedence. Without one, the
undisputed parents must agree on the key, including every component. A
missing key and a supplied key do not count as agreement. Other concepts
and references supported by the metadata remain usable.

An explicitly failed proposal cannot supply a binding. A failed model call
stops discovery. The direct verifier checks saved names and keys before
submitting a probe. It skips a named link on a disputed table because the
recorded link has no concept identifiers to resolve the conflict. It can
still check independent physical links. The full hybrid selector continues
to require unique input labels before verification.

On 128 generated cases we reversed each set of proposals and compared the
resulting bindings, probes and findings against independent expectations.

| Measure | Previous | Revised |
|---|---:|---:|
| Pairs with order-dependent decisions | 16/64 | 0/64 |
| Model requests in the test harness | 768 | 704 |
| Join probes | 312 | 240 |
| Findings | 1,344 | 752 |
| Duplicate findings | 280 | 0 |

All 128 revised cases matched the reference. The 72 omitted probes consisted
of 32 named checks on disputed parents and 40 inferred checks without key
agreement. In 32 more cases all 32 independently declared probes remained
and 24 other unsupported probes disappeared. Another 192 permutations
covered independent aliases sharing a table with a disputed choice.
No external provider was called.

The same Trino 484 comparison on all 147 tables retained the previous
39 native prompts, bindings, 300 reads and exact defect scores. The
native and hybrid results were unchanged. In the direct check of
[NVIDIA proposals](T-001/discovery-nvidia.json), two concepts shared one
table. Reconstructing the previous calculation reproduced its result
digest. The new calculation reported 113 findings instead of 116. The
set of 113 distinct findings was identical. Two repeated findings on
nearly unique columns and one repeated missing-value finding disappeared.
The original evidence remains unchanged.

### Invoice reference retries

Local, 19 December 2026. A second proposal could still join different invoice
numbers after a direct numeric conversion had been rejected. An equality inside
a set operation, a grouped key or an indirect comparison could lose the type
check. Repeated unbounded casts of an exact text key could also be refused.

The native validator now follows corresponding positions in INTERSECT and EXCEPT,
including their ALL forms. It checks returned keys in selected aggregate, array
and window expressions. It still requires a direct relationship for a join.
COUNT, rank, independent date measures and a plain UNION remain separate controls.

Independent review retained 130 cases against `d36ee0c`. All 54 valid forms
passed there, but 48 of 76 lossy forms reached planning. Review of the first
revision added 18 cases for CASE, NULLIF and array extraction. The final run
kept all 60 valid forms and stopped all 88 lossy proposals before planning.
A separate 96-case repair and asset check preserved all 48 exact corrections
and failed all 48 repeated lossy proposals without naming a missing concept.

On Trino 484, eight grouped expressions including both array subscripts and
element_at returned the same 2,014 parcel IDs out of 10,577. Python compared
the original strings against the decimal spelling of 1,511 booking keys.
Every submitted read had a separate validation plan. The native engine planned
drafts only. The trial reader obtained each count and a second result with IDs.

#### New Q13 inputs

For each k from 1 through 2,719, use order ID 9,007,199,254,741,051 + 23k
and net cents 4,000 + 50 × (101k mod 997). Build 17 invoices per order.
Add the following cents to exactly 102% of the original net value, in order.

```text
-201, 0, 1, 70, -1, 50, 1000, 25, 100, 15, 200, 40, 4, 0, 7, -100, 55
```

Positions 1 through 6 and 17 have the literal reference. The rest have a
leading zero, a plus, both spaces, a null, four zeros alone, a leading X,
three leading zeros, a trailing space, a leading space or a leading 9.
Invoice ID is 17k plus position. Two lines sum to the invoice amount except
at positions 7 through 10, where their sum is 100 cents. For repricing, add
100 × ((k mod 5) − 2) cents to the order only.

A separate Python reference used exact string membership and integer cents
with a strict greater-than test. For each of the 46,223 invoices it also
computed membership under each historical query's own rule. All 14 figures
and ID sets agreed with those independent calculations.

| Input | Query | Returned | Extra IDs | Missed IDs |
|---|---|---:|---:|---:|
| Original prices | Historical native, untyped | 24,471 | 13,595 | 0 |
| Original prices | Historical NVIDIA | 10,876 | 10,876 | 10,876 |
| Original prices | Exact text and each of four fixed retries | 10,876 | 0 | 0 |
| Repriced | Historical native, untyped | 19,571 | 10,330 | 0 |
| Repriced | Historical NVIDIA | 10,876 | 10,876 | 9,241 |
| Repriced | Exact text and each of four fixed retries | 9,241 | 0 | 0 |

For each input, the typed native loop received the original numeric join,
then a numeric comparison using MAX, element_at, CASE or INTERSECT, then an
exact proposal. Only the final proposal reached planning in all eight runs.
Repeating the second proposal exhausted the limit in eight more runs without
a plan or a claim that the catalog was incomplete. These are fixed proposal
sequences. They do not measure how often a provider will produce a correction.

Repeating the four earlier populations of 49,152 invoices reproduced all
12 figures and ID sets. The original 27 statements and 30 judgments also
replayed unchanged. The reference reports and D-186 remain unchanged.

`uv run pytest -q tests/test_typed_retry.py` runs the offline regressions.

### Conflicting answers and visible fields

Local, 19 December 2026. A valid-looking gap could be accepted alongside a
failure, an answer or SQL in a different field. The model could also report
a name it had just seen in the release as missing. Both errors were possible
on the first reply and after a rejected draft.

The native adapter now checks the completion envelope, choice, assistant
message and decoded answer. Only the content can carry a verdict. A malformed
response stops the draft before another prompt or plan. A real missing
concept may still be identified on retry. Only the fixed reminder to preserve
the text reference carries forward when a subsequent attempt fails for a
different reason.

The trial also checks the current release. For Q14 the reviewed wording
`Invoice.Payment date` requires the Invoice parent and an absent Payment date
property. Earlier invoice payment date descriptions also lose credit when
that property is bound. Neither a plural nor a previously accepted description
can conceal that Payment or Penalty claim now exists. These are checks on
the trial reference. Its answers do not enter the provider prompts.

| Independent control | Observed |
|---|---|
| Offline native completions at `041faaa` | 115 conflicting replies accepted out of 546, all 115 valid replies accepted |
| Same inputs after the fix | 546 conflicting replies rejected, all 115 valid replies accepted |
| Conflicting fields outside the decoded answer | All 96 rejected, including 84 previously accepted |
| Separate refusal sequences | False credits fell from 21 to zero, all 72 valid refusals kept credit |
| Three attempts with an intervening rejection | All 36 retained the key rule exactly once without disclosing planner details |
| Independent Q14 property checks on each of the fresh and supplied draft paths | 18 legitimate credits and 66 negatives per path |

For every previously correct row from both archived runs, the checker compared
12 conflicting response variants and three consistent variants. The full
report check and proposal replay agreed on all 390 cases. All 312 conflicting
variants were rejected. The 78 consistent controls retained credit. The
original reports remained byte-identical. No model was called for these checks.

`uv run pytest -q tests/test_refusal_consistency.py tests/test_check_drafting.py`
runs the offline regression tests.

### Explicit plan approval

Local, 19 December 2026. A driver call that returned no rows, false, a number
or several rows was previously treated as approval. A Trino error with a null
message could also allow a read. Permission and connector errors could start
a second provider request and end as a credited business refusal.

The trial now requires exactly one row with a single boolean true from
`EXPLAIN (TYPE VALIDATE)`. The generated profile check uses the same condition.
A revised proposal is permitted only for a complete Trino user error in the
six SQL categories listed in the package guide. A driver placeholder for an
absent diagnostic does not establish a correctable statement error. A failed
adapter call ends the native attempt without forwarding the diagnostic.
The checker preserves the engine's execution flag even when its own read
is withheld. This cannot constrain NVIDIA's separate execution path.

Independent review applied 85 inputs to five paths on `5fc854d` and the
candidate. Both execution flags were tested in the scorer. For the native
loop, either a revised SQL response or a named gap followed the first reply.

| Expected behavior | Before | After |
|---|---:|---:|
| Direct plan result or sanitized failure | 1/85 | 85/85 |
| Checker reads, withholding and credit | 106/170 | 170/170 |
| Native planning and retry outcomes | 14/170 | 170/170 |
| Total | 121/425 | 425/425 |

There were 64 checker reads after invalid validation results, 64 unvalidated
native drafts and 82 retries after technical failures before the fix. None
remained. A further 90 combinations of absent, placeholder and blank
diagnostics stopped across all six categories. The profile checks withheld
the read in all 12 failure cases both with and without the optional driver.

On the local Trino 484 instance, all six SQL errors produced a correction
notice. Missing table and schema errors stopped the attempt. A valid plan
returned one true boolean. Three proposed corrections after type, function
and grouping errors passed a new plan and independent checker plan, each
returning the expected count of two. Generated profile results for all 12
populations from zero through one million rows matched direct counts.

The same reader replayed the 27 recorded statements with their original
figures or null result, verified all 30 judgments, and validated 21 count-only
statements. All 42 physical wildcard projections were withheld. The 14 Q13
totals and identity sets from the new invoice inputs remained unchanged.
The historical native and NVIDIA scores remain 14/15 and 12/15.

Run `uv run --extra trial pytest -q tests/test_plan_validation.py` for the
driver checks. Without the trial extra, 25 cases that construct driver errors
are skipped. All driver cases ran locally.

### Failed discovery responses

Local, 19 December 2026. A failed first-ranked suggestion could trigger
retrieval for the wrong parent. In a native reply a successful sibling
could hide a missing table or column, and a table could then be reported
as new. A nested explanation was converted to text in the evidence.

Both adapters now check completion status before using discovery candidates.
A retrieval failure leaves no usable result if every rank failed. A clean
ranked alternative still works when an earlier failed item has no valid ID.
Native discovery distinguishes an explicit empty list or null destination
from a failed request. A named failed row needs a valid reply about that
same name. A qualified table echo can differ in case. A different parent
cannot claim the column or authorize a named join. Only text can supply
a concept explanation. A scope without concepts or tables needs no native
binding request. An empty table scope skips metadata and compilation.
Without an eligible exported term, NVIDIA skips retrieval.

Independent checks of the two adapters passed 237 of 1,006 cases on
`788df60` and 1,006 on the revision under the same expectations. A separate
360-case set included 24 malformed fields alongside a valid sibling, 24
replacements and 24 explicit abstentions. All stopped or continued as expected.

The Trino 484 comparison checked plans before reading 147 synthetic tables
with 2,036 fields. The original 21 native concept and 77 property suggestions
were replayed, then paired with 98 additional failed alternatives. Both
passes produced identical native results and 39 identical prompts. Each
direct pass submitted 236 metadata, profile and probe reads, plus one
validation statement per read. Rechecking native, NVIDIA and hybrid proposals
brought the total to 300 reads per pass. Physical property matches stayed
at 77, 42 and 75 respectively out of 77. Verified exact defect counts were
6, 4 and 6 out of 6. These are replay checks with frozen suggestions.
The original results and the engine decision remain unchanged.

`uv run pytest -q tests/test_discovery_responses.py` runs the response regressions.

### Supported discovery locations

Local, 19 December 2026. A correct location can appear among competing
suggestions or on a table the same engine did not propose for its concept.
The original coverage and precision count proposals. A separate diagnostic
also requires one correct parent and one uncontested field. Multiple reports
of the same exact location count once. A spelling variant may contest a
location but cannot supply an exact match.

| Frozen proposals | Concepts found / supported | Properties found / supported | Physical joins found / supported |
|---|---|---|---|
| Native | 21 / 21 | 77 / 77 | 17 / 17 |
| NVIDIA | 15 / 15 | 42 / 37 | 12 / 6 |
| Hybrid before probes | 21 / 21 | 75 / 75 | 17 / 0 |

The denominators are 21, 77 and 17. A physical join requires two supported
endpoints, a positive confirmation for the exact columns in either order and
no contrary report. The initial confirmation is a recorded flag. It gives
no assurance about the relationship name, direction or key uniqueness.
The hybrid clears all inherited confirmations before its own checks.

The same Trino 484 inventory and synthetic reference supplied a second
check of all three runs. Of 64 directed requests, 31 reused an identical
probe on this frozen fixture. The comparison submitted 251 read statements,
each preceded by a successful validation. Supported joins after checking
were 17, 6 and 17 respectively. Exact defect checks gave 6, 4 and 6 of 6.
An independent comparison rebuilt the expected fully qualified locations
from the generator file and checked every category. No new model requests.

The replay reader now rejects failed envelopes, malformed nested evidence,
coerced confirmations and impossible reported counts. In 2,846 independent
checks, including 110 scope checks, all expected outcomes held. Fourteen
previously accepted impossible records were rejected. A separate set rejected
120 nested failure markers and 22 malformed fields without quoting their
contents in the error. Both original discovery reports still load unchanged.

Run `uv run pytest -q tests/test_discovery_support.py` from the engine package
to repeat the logistics, conflicting confirmation and archive regressions.

### Property storage evidence

Local, 19 December 2026. A proposed field with an incompatible storage
type can be ruled out if a domain requirement specifies the family. That
does not establish the other field as correct. Both engines can miss
the intended field, which may be absent from the source.

The new trial checks the complete scoped metadata and the parent proposed
by each engine. A missing or ambiguous required label stops the comparison.
An unknown type on a competing proposal leaves the typed field for review.
The baseline is `hybrid.resolve` on the same pair of proposal sets.
The default veto policy can withdraw a location only. The typed variant
also allows new choices after eliminating known incompatible candidates.
The corroborated variant requires an incompatible rival and a unique
whole-word match anywhere in the table for a new choice.

#### Independent checks

Each cell gives correct, wrong and withheld decisions in that order.
The test cases were fixed separately from the selectors. Each available
location was judged against its expected parent and column. An accepted
proposal for an absent field counts as wrong.

| Synthetic decisions | Baseline | Typed | Corroborated | Veto |
|---|---|---|---|---|
| 2,112 single and paired choices in eight schemas | 576 / 720 / 816 | 840 / 448 / 824 | 580 / 410 / 1,122 | 576 / 398 / 1,138 |
| 200 mirrored choices, including 32 absent fields | 36 / 52 / 112 | 68 / 40 / 92 | 36 / 40 / 124 | 36 / 40 / 124 |
| 384 choices in cable pulls, kiln loads and crate hires | 54 / 162 / 168 | 90 / 150 / 144 | 60 / 122 / 202 | 54 / 90 / 240 |

The 2,696 decisions included multiple alternatives for the same property.
They measure specific failure modes. They do not estimate traffic frequencies.
The veto sent 406 wrong choices to review, retained all 666 correct choices
and still made 528 errors. Of 96 absent-field cases in the fresh replication,
it accepted 36 wrong choices, down from 54. On the separate 32 absent-field
cases it still accepted 20. Both promotion rules introduced new errors.
On the eight schemas, the typed rule turned 48 reviews into wrong choices
and the corroborated rule did so 12 times. A legacy column can be the
only name match and still have the wrong business meaning.

An additional 605 cold-chain decisions can be repeated offline with
`uv run python -m tests.test_property_evidence`. Of the 121 decisions
where the requested owner was absent, the typed variant increased false
matches from 30 to 34. Corroboration and veto each left six false matches.
For the 484 decisions with a planted field the baseline had 12 correct
and 108 wrong. The veto kept all 12 and reduced wrong choices to 15.

#### Frozen provider comparison

The exploratory requirements in `trial/check_property_evidence.py` cover
23 numeric, 13 text and 16 temporal fields. They were chosen from business
labels before this metadata check, with the earlier disagreements known.
They are hypotheses for a retrospective test. The other 25 fields have no
declared family. No production requirement or engine selection was changed.

All five comparisons shared the same 147 tables and 2,036 columns on four
Trino 484 catalogs. Eight metadata reads each had a separate validation.
Only the requested concept and property names entered the scope. Independent
reference calculations verified every selected location. Changing all 77
expected columns in a separate replay left every selection unchanged.

| Method | Agreement | Native alone | Review | Correct out of 77 |
|---|---|---|---|---|
| Baseline | 42 | 33 | 2 | 75 |
| Parent check only | 37 | 38 | 2 | 75 |
| Typed | 37 | 40 | 0 | 77 |
| Corroborated | 37 | 40 | 0 | 77 |
| Veto | 37 | 38 | 2 | 75 |

The two additional matches were the weekly contract penalty rate and
the credit note reason. Their alternatives were a signing date and a
numeric identifier. The results on fresh data argue against promoting
either rule on the strength of the retrospective alone. The comparison
runs with `uv run --extra trial python -m trial.check_property_evidence`
on the isolated trial stack. No paid inference or archive changes.

A separate drafting regression reproduced all 30 earlier judgments on the
synthetic fixture. The checker validated and ran 27 recorded drafts, including
the NVIDIA result with a single null. Native remained at 14 of 15 and
NVIDIA at 12 of 15. All 21 count-only plans validated and 42 wildcard
projections were withheld before submission.

## The Package

`packages/engine` holds the interface (`ontaix_engine/engine.py`: `discover`, `draft_query`, `check_answerable`, `snapshot`, `restore`, `health`, with pydantic types in `ontaix_engine/models/`), the check of a drafted query against the release catalog (`ontaix_engine/validation.py`, sqlglot: one SELECT, catalog tables and columns, approved joins only), the NVIDIA implementation (`ontaix_engine/nvidia/`) and the native one (`ontaix_engine/native/`). See the [package checks](../../packages/engine/README.md#scoring-t-001) for the current test commands. `trial/` holds the trial's stack, proxy and scripts; it is not product code.

## Decision

### Original escalation under D-186

Criteria 1 and 2 fail. Under D-186 the team does not decide. The owner chooses:

| Option | What it means | What it costs |
|---|---|---|
| Keep and fix | Keep the engine for discovery, `check_answerable` and step three of Ask, and fix the gaps | Grounding of our concepts on its terms (our own matcher, or a person maps each term once); cross-source joins (it binds one catalog per connection); refusals instead of constant answers; a no-execution mode or our own confinement of its path; keys and query history through Trino; the Responses API to give its agent reasoning with tools. Most of this is upstream work in its code, and the trial would run again |
| Discovery only | Use its model as a first draft of terms, descriptions and joins; draft queries natively | Its discovery is the criterion that failed most (54.5% of properties grounded); it still needs grounding and our own defect checks; one compilation took an hour and about EUR 5 for 147 tables |
| Native implementation | `packages/engine` native engine for discovery, drafting and `check_answerable`; take the engine's ideas (term index, honest refusals, certification with questions) as the plan already says | No second service to run and confine per organization; already built and tested here; it was ahead on both failed criteria. It depends on a scope of named concepts (from knowledge or a person), which the engine did not need |

**Advice of the team: the native implementation**, keeping the adapter so that the engine can come back. The native engine found every planted binding and five of six defects. Both engines answered 12 of 13 answerable questions correctly. Only native refused both questions that required refusal. Native discovery ran 269 queries. During drafting the native engine executed none of its 12 SQL drafts. The trial ran the validated drafts to check the answers. NVIDIA produced a first ontology from the data alone and answered single-source questions well. It also executed its drafts, missed joins across sources and drafted answers to questions that required refusal. Because the question set is small, the team proposes to run criterion 2 again on the sixty questions in wave 3, with both engines behind the same adapter, before the engine's code is removed from the plan.

### Delegated decision, 19 December 2026

**Select the native implementation** for discovery, query drafting and
`check_answerable`. The owner delegated this choice after the recommendation.
[ADR 0008](../adr/0008-engine-adapter-and-trial.md) records the decision and the
limits of the comparison. Keep the NVIDIA adapter for explicit comparisons only.

Of the 15 paired outcomes, both engines were right on 11. Native alone was right
on Q13, Q14 and Q15. NVIDIA alone was right on Q10. The difference in totals
comes from the two required refusals. Native also identified all three planted
cross-catalog relationships and left execution to the data plane. These criteria
outweighed NVIDIA's shorter median time per question, 10.2 seconds compared with
19.9 for native, calculated from the recorded
[NVIDIA](T-001/drafting-nvidia.json) and [native](T-001/drafting-native.json) rows.

The discovery inputs and reasoning settings differed. Native received a named
scope. NVIDIA generated an ontology from data alone. The result supports this
architecture choice within Ontaix. It cannot establish a market ranking, and
the original discovery proof still fails. Repeat P1 with fresh provider results
and test the dataset-only path independently.
