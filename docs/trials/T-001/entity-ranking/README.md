# Selecting entities across ranked categories

21 December 2026 in Paris. All three paths withheld answers to 34-17
and 36-05 in the [four-domain comparison](../scoped-holdout/README.md).
The original proposals were discarded. We cannot infer the SQL or
establish why a particular draft failed. The new operation can express
both questions. **No model chose the plans.** The original scores and
ordinary Ask path are unchanged.

## Semantics

The [optional compiler](../../../../packages/engine/ontaix_engine/analytics/entity_ranking.py)
uses only the approved event view, including on releases with parents.
Each entity must have a stable non-null integer ID, a non-null category,
verified flag, quantity and signed cents. The caller must enforce row
scope, unique events and the approved metadata before use. The plan
specifies the category, measure, scoring filters, order and tie rule.
It then specifies how many lists an entity must place on, whether
it needs activity outside its winning categories and what to report.

First total the matching scores by entity and category. A genuine zero
or negative score remains eligible. A category without matching rows
has no score, sorts last and cannot place. The other rows stay available
for the outside-category condition and the final total. The query
references the approved view once. It uses no self-join or new source.

Trino [window ranking](https://trino.io/docs/current/functions/window.html)
has three useful interpretations of a cutoff. For a top-three request
with scores 10, 10, 8, 8, 7 and 0, the boundary controls verified
the following counts on every release.

| Rule | Selection | Count |
| --- | --- | ---: |
| ID | Take the first three rows, breaking ties by smaller entity ID | 3 |
| Competition | One plus the number of entities strictly ahead determines rank | 4 |
| Dense | Keep the three highest distinct scores | 5 |

A final grouping counts wins per entity. A requirement for activity
elsewhere must be met in a category outside the entity's winning set.
After selecting entities, the report counts them or totals all their
visible rows once. Scoring filters do not filter that final total.
Answers requiring a different reporting subset, an alternative tie
breaker or parent properties need a different operation. Monetary and
quantity sums must fit the intermediate DECIMAL(38,0) values.

## Historical and new controls

| Request | Independent targets and verified Trino results, in population order |
| --- | --- |
| 34-17, net cents over all rows of the parcels placing in the top three for any handling code | 0, −6, −10, −29, 506 |
| 36-05, meters placing third or better at exactly one depot with a HOLD job at a different depot | 0, 5, 0, 0, 2 |

The [study](../../../../packages/engine/trial/entity_study.py) checked
these ten answers against both original references. It also checked
nine plans on each of 59 visible populations. These include the 20
earlier four-domain populations, 18 [transfer populations](../candidate-adapter/README.md)
and 21 [additional inputs](../../../../packages/engine/trial/entity_inputs.py).
The additional rows test ties around a cutoff, repeated winners, flags
inside and outside the selected groups, hidden locations, invisible
parents and orphan details, and adjacent integer values above the
consecutive-integer range of binary64.

The [reference calculations](../../../../packages/engine/trial/entity_reference.py)
are separate from the compiler. Python counts entities or distinct
scores ahead of each candidate. SQLite filters first, ranks a reduced
table and looks up the original rows for qualifying entities.
They agreed on all 531 cells and on 1,062 additional seeded combinations
of filters, scores, cutoffs, tie rules, outside groups and reporting modes.

All 531 [Trino reads](results.json) matched. Zero wrong numbers, nulls,
invalid cells, planning failures or read errors. Median read time was
93 ms and p95 was 249 ms, excluding setup, planning and model time.
The [archive](controls.jsonl) covers 2,614 unique events on isolated
Trino 484, including both plan checks before every read. The coordinator
was stopped. There was no provider usage.

## Comparison limits

The existing concise draft accepts the new operation only when
`entity_ranks=True`. The previous settings remain available. Native,
LangChain and LlamaIndex were offered identical instructions for the
operation through their respective installed handlers. In the
[offline comparison](preflight.json), 258 earlier templates and 102
more recent templates fit the existing 8,500-byte check. Their maxima
were 7,924 and 8,093 bytes respectively.

The earlier bank was used for template construction. On the recent
bank, the 522 previous messages retained their decision and SQL digest.
An additional 162 scripted messages covered each of the nine plans
and invalid zero cutoffs on all three releases through each path.
The handlers matched across all 196 scripted cases per path. The
remaining 96 messages were retained proposals and refusals. This
exercise measures response handling. It does not estimate model
selection, new blind accuracy or false acceptances on unseen questions.

From packages/engine, the last command needs the installed comparison
libraries. All commands below run offline.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_entity_ranking.py tests/test_entity_replay.py
.venv/Scripts/python -B -m trial.entity_replay
.venv/Scripts/python -B -m trial.entity_preflight
```
