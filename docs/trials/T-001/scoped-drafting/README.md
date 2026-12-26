# Scoped native drafting and harder regression data

21 December 2026 in Paris. The [paired pilot](../effort-pilot/README.md)
remains at 14/16 for native direct with low reasoning effort and 12/16
for each library. **One of the 14 successful native drafts failed on
a new empty input.** It returned null for a sum whose reference was
zero. This follow-up made no new model requests. Neither the new wording
nor the filters have a fresh blind score.

## Opt-in implementation

Use `analytics.scoped_draft.draft_scalar` with an authorized event or
parent/detail release, metered model and matching scoped data plane.
It compares the release columns and types to current metadata, checks
keys when reported and drafts at most once without profiling. The caller
must verify key integrity even when the source reports no key. The
existing native binding, aggregate and planning checks still apply.
The data plane must enforce row visibility, allowed operations, cost,
audit, validation and execution. This helper never executes the query.

The optional client setting `reasoning_effort="low"` is now available.
`"none"` explicitly disables reasoning on the tested deployment. With
no setting the request remains unchanged. Keep provider support and
token limits explicit. A rejected request never triggers an automatic
retry or fallback. See [Microsoft's guide to reasoning models](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning).

The additional checks can decline a named location before a prompt
and reject some invalid location or state comparisons before planning.
They rely on the caller supplying an exhaustive permitted list. The
English matcher covers specific place phrases, including quoted names.
It can miss indirect wording or mistakenly treat capitalized words as
places. SQL checks cover direct comparisons and lists with common case
conversions. Transformed expressions, aliases or ambiguous columns may
escape detection. No inference about authorization follows from passing.

[Offline scope checks](scope.json) covered 124 native question and
setting combinations from two earlier studies. The precheck would
have stopped all four previous false acceptances, on three distinct
excluded locations, and two already-correct refusals. Of 95 retained
replies, 58 had reached execution, including 56 exact answers and two
wrong answers. All 58 passed the added checks. Thus the veto also
retained both wrong answers. Twenty-nine rejected replies were no longer
available to reprocess. The replay used recorded replies, a simulated
planner and no inference. It cannot measure new prompt behavior.

## Independent transfer check

Another author saw the schemas and questions and wrote
[additional data](../../../../packages/engine/trial/effort_stress.py)
without access to the plans, previous inputs, answers or scores.
Each release has four further populations. There were 0, 22, 11 and 897
visible visits, and 4/0, 9/17, 28/8 and 102/770 courses/sessions.
Cases include 14 and 15-day gaps, holds on only part of a history, zero
activity, missing notes, ties, signed values, hidden areas and orphans.
The Python and SQLite references agreed across all new populations.

The [complete run](reads.jsonl) checked all 78 previously executed
drafts on four additional inputs each. The denominators below count
previously executed proposals only. The 16 eligible questions per path
remain the denominator for accuracy. No previously blocked proposal
was executed. Independent population checks do not add questions.

| Setting | Path | Exact across four extra populations | Exact across all eight out of 16 |
| --- | --- | ---: | ---: |
| none | Event programs | 3/6 | 3 |
| none | Native direct | 5/8 | 5 |
| none | LangChain | 8/10 | 8 |
| none | LlamaIndex | 8/8 | 8 |
| low | Event programs | 8/8 | 8 |
| low | Native direct | 13/14 | 13 |
| low | LangChain | 12/12 | 12 |
| low | LlamaIndex | 12/12 | 12 |

With low effort only native 33-03 failed. Its four expected totals were
0, 313, 57 and 3,673. Observed totals were null, 313, 57 and 3,673.
With none, native returned null on empty inputs for 32-03, 32-06
and 33-03. LangChain did so for 33-03. Both also missed nonempty
32-06 values. The earlier three wrong program results each failed
again. [Full transfer results](transfer.json) include every observed
value, population and timing summary. Per-read times are in the complete
run log. The new guidance calls for explicit
handling of empty sums and keeps undefined rates separate. No saved
answer was silently converted to zero.

## Developer controls and audit

Two separately written calculations for native's previous misses
matched independent references on all eight populations each.
For 32-09, a bounded three-key cube and [Trino grouping bit set](https://trino.io/docs/current/sql/select.html#grouping-operation)
generated offsets zero to six per visit. Only observed endpoints
qualified. For 33-04, subtracting same-course window counts from
studio counts isolated different courses. Same-day partners were
counted at half weight to avoid counting both orders. These checks
establish feasibility under the original relationship restrictions.

The 312 transferred reads and 16 controls produced 1,306 audit events.
Read median was 119 ms and p95 was 230 ms. A separate earlier
[interrupted run](interrupted.jsonl) completed 111 reads. The first
calendar control used a seven-branch union. On the dense population
two checks finished and the transport failed before a matching read
event could be recorded. Its outcome is unknown. All 390 recorded
events were preserved. The 111 completed values matched the later
run with the revised control. Neither those repeated values nor the
interrupted read count in the complete run. The same access, resource
and audit requirements stayed in force.

Three more [developer controls](../../../../packages/engine/trial/empty_controls.py)
produced exact totals on all eight inputs each for 32-03, 32-06 and
33-03. They explicitly coalesced an empty sum to zero. The balance
control also included the starting zero. The [24 reads](empty.jsonl)
had median 199 ms and p95 384 ms across 394 audit events. The examples
apply only where the release defines an empty sum as zero. See
[Trino aggregate functions](https://trino.io/docs/current/functions/aggregate.html)
for null semantics. All three coordinators stopped.

## Reproduce

From packages/engine, use the project environment. The commands
recompute the Python and SQLite references and check the recorded
statements, audit events and numerical outcomes. They do not execute
model SQL or send provider requests.

```powershell
.venv/Scripts/python.exe -B -m trial.scope_replay
.venv/Scripts/python.exe -B -m trial.effort_transfer
.venv/Scripts/python.exe -B -m trial.empty_controls
.venv/Scripts/python.exe -B -m pytest -q tests/test_scoped_transfer.py tests/test_scoped_draft.py tests/test_reasoning_option.py
```

All questions in this report are now regression cases only. The next
blind test must freeze the implementation and decision before new
question writing. Require more than 90 percent exact answers on the
full in-scope denominator, a lead over each library, no wrong figures
and no false acceptances. A second independent holdout must confirm
a qualifying result. The [prospective protocol](prospective.md) fixes
the next comparison before the independent authors begin.
