# Local calibration of two models

**Keep the 4B profile for local work.** Both models got the same two
numerical questions right. The larger one provided no verified gain
and took longer. Four requests do not establish which model is better
in general. The [five-way study](../combined-five/README.md) remains
separate. No hosted cost was incurred.

The [protocol](protocol.md), candidate, [questions](questions.json)
and independent Python and SQLite references were fixed at e09afb4.
The [two profiles](../combined-five/local-models.md) ran sequentially
with the same messages. All eight dispatches completed. The Qwen3.5
9B build matched the published SHA-256. It used direct response mode.
Each numerical answer needed an exact match on eleven authorized
populations. The two references agreed on all 33 targets.

| Profile | Full requests | Exact numbers | Named refusal | Median inference | Input / output tokens |
|---|---:|---:|---:|---:|---:|
| Qwen3 4B Instruct 2507 | 3/4 | 2/3 | 1/1 | 23.75 s | 2,214 / 298 |
| Qwen3.5 9B | 2/4 | 2/3 | 0/1 | 45.51 s | 2,248 / 280 |

Both answered the negative variances and parent retainers correctly.
Both attempted unsupported joins for a per-station comparison that
can be expressed through conditional aggregation. The same guard
blocked both. Both identified fuel consumption as absent. The 4B
model ended its refusal with “data” and the 9B model with “metric”.
Only the first suffix met the fixed grading rule. This explains the
one-point gap. Preserve it and report the wording effect.

Independent review found a trial verifier could accept an already
graded label as an input decision. Before reading the data we added
strict checks for valid decision types, model identity, attempted
flags, token usage, digest, time and consistency between queries,
errors and missing facts. Ten negative tests rejected malformed
cases. No prompt, response or scoring threshold changed.

The [pinned decisions](decisions.json), [event archive](controls.jsonl)
and [results](results.json) cover 44 reads, 22 installed populations
and 529 unique events. The coordinator stopped. Run offline from
`packages/engine` with
`.venv/Scripts/python -B -m pytest -q tests/test_model_calibration.py`.
