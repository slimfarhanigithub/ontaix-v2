# Free-form typed proposals

21 December 2026 in Paris. [Protocol](protocol.md), [questions](questions.json),
[response metadata](captures.jsonl) and [results](results.json).

The local model scored **0/12**. All twelve replies reached a normal
stop. None produced a valid typed selection or a correct explicit
abstention. Therefore there were no SQL reads and no DAX statements
from this generation run. A separate authored reference check
matched all 288 expected numerical results. That check uses the
answer keys and adds nothing to generation accuracy. The
[reference trace summary](reference.json) is separate. With the optional
DuckDB 2.0.1 package installed, run `python -B -m trial.typed_reference_replay`
from packages/engine to reproduce it.

The model used 1,906 input and 2,725 output tokens. Median generation
time was 10.31 seconds and maximum time 22.95 seconds on a shared
CPU. Incremental hosted cost was zero. The archive retains hashes
and outcomes. The specific syntax of rejected replies cannot be
reconstructed and the invalid category includes contract rejections.

Keep the opt-in planner separate from production Ask. A successful
compiler control cannot establish that the draft conveys the business
question. Evaluate constrained output on new questions, with the
same protected inputs, without revising these grades.

The associated [load checks](../../../../packages/engine/tests/test_query_load.py)
covered 1,280 planning calls across 320 synthetic tenants and forced
template eviction. Another 16 callers competed for six shared slots
with a maximum of two per tenant. These are process-level admission and
isolation tests. No throughput guarantee follows.
