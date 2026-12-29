# Paired reasoning pilot

21 December 2026 in Paris. T-001, US-141. This is a development study.
Keep every earlier score and the selected implementation unchanged.

## Question

Does using low reasoning effort instead of none on the approved model
improve accuracy enough to justify the extra latency and cost? Use the
event program planner from the reviewed local commit 14db568, native
direct, LangChain Classic 1.1.0 create_sql_query_chain and LlamaIndex
Core 0.14.26 NLSQLRetriever SQL-only. Both settings get identical
instructions within a path. Across paths match business questions,
catalog facts, approved scope, model, input and output limits,
opportunities and read checks. Proposal languages and structural
feedback differ. No examples, tools, answers, sample rows or diagnostics
in requests. No stored results feed the candidate.

## Freeze before authors see the task

Use [these two releases](schemas.json) with four synthetic populations
each. Scope before calculation. The single view describes orchard visits.
The paired views describe courses and sessions and retain courses with
no visible sessions. Exclude out-of-scope records, orphans and null
parent references from sessions. Include zero amounts, signed values,
duplicate dates, ties, missing text, sparse and dense inputs. Check every
visible row and metadata field before evaluation.

Two independent writers each see only their own business rules and task.
Each supplies eight difficult multi-stage questions with exact integer
answers, two questions needing an unavailable fact and one on an excluded
location. No access to trial history, operators, results, other authors,
test rows or prompts. Independent SQLite references must agree with the
authors' Python references across all four populations before inference.
Resolve ambiguities before freezing the bank. Retain all cases, including
constant answers and failures. No changes driven by a model response.

## Execution

Shuffle questions per domain with seed 49300 plus its domain number.
Rotate all eight combinations of path and effort once per question.
Use the same EU gpt-6-sol-2026-09-22 deployment as the two-schema study.
First run all 176 initial proposals. Allow exactly one additional proposal
when the frozen planner emits an eligible structural or coverage hint, or
an otherwise bound and in-scope SQL proposal fails the single aggregate
check. Use fixed feedback only. A replacement always stands. No retry
on a provider failure, access issue, missing fact, rejected relation,
planner failure, wrong answer or unavailable model setting. Pin both
initial and possible revision bodies before dispatch.

Log each start and settlement, model, effort, token totals and latency.
Reserve 5,000 input and 1,200 total completion tokens per outstanding
request at the fixed study rates. Keep at most eight outstanding. No
automatic retries. Stop before EUR 1.50 incremental or EUR 12 cumulative.
Prior estimated spend is EUR 8.119578272100. Stop dispatch on any
unsettled call, unverifiable usage or unsupported setting. Partial evidence
cannot establish a preference. No switching model, endpoint or account.

Use isolated Trino 484 memory views and common authorization, approved
columns and relations, one scalar aggregate, validation and distributed
planning. Missing or excluded labels prevent planning and reads across
all paths. A proposal on such a case counts as a false acceptance even
if blocked. Count all attempts. A guard backed by labels does not prove
production safety. Null pair overflow is a refusal. Logs for rejected
proposals contain hashes in place of their text.

## Decision

Score one answer per question only if exact on all four populations.
Report first and final results over every one of the 16 numerical cases.
Report six missing or excluded cases separately. Show errors, abstentions,
false acceptances, stability across populations, paired wins and losses,
provider and read timing and estimated cost. This does not measure
run-to-run model stability. Prefer low for further program research only
if it gains at least two exact answers without increasing wrong figures
or false acceptances on either pass. Otherwise retain none as the
reference. Assess both competitors at both settings.

This pilot cannot qualify a release. A separate larger, harder blind
test must exceed 90 percent, beat both competitors under matched
conditions and have zero wrong figures and zero false acceptances.
Confirm any qualifying result on another independent holdout.
