# Release-specific generation check

Local development calibration only. The [portable study](portable-five/results.md)
rejected a prompt that produced ten invalid JSON replies on 15 questions.
The [new proposal](../../../packages/engine/trial/bound_path.py) gives
the same local model a machine-readable constraint built from the approved
release. Status codes and location alternatives come from that release.
It offers totals, filtered selections, comparisons, named missing facts
and abstentions. It cannot express general programs or elapsed-day math.
The compiler can reject a syntactically valid proposal, for example
when a parent total has a detail filter. The platform rechecks the
current release and uses the same admission and execution checks.
No deployment or change to Ask.

An unrelated decoder check failed because the installed server rejected
a literal false schema. The length-two constraint now uses prefixItems
with equal minimum and maximum lengths. An unscored smoke question
about quantity also elicited unrequested status codes after we included
two example codes in the instructions. The candidate removes concrete
status and area examples. Generation can still invent filters or drop
conditions.

## Criteria before generation

A separate author prepared nine new English prompts and reference functions
without access to the parser. The task families were agreed in advance.
The author used the known synthetic textile, maintenance and instrument
data, including the previous counterexamples. This design tests whether
generation and meaning have improved on operations the parser can express.
It cannot measure comparative accuracy or performance on an unseen schema.

Freeze the code before opening the authored file, then freeze questions,
reference outputs and accepted missing phrases before inference. Use one
local Qwen3 4B Instruct 2507 Q4_K_M call per question with the existing
CPU settings and at most 512 output tokens. Keep all nine, including
malformed replies, blocks and errors. No retries or access to expected
values in the generator. Count syntactic success separately from accuracy.

For each of eight numerical questions require one admitted query and an
exact integer result on **all nine** authorized populations, seeds 0–8.
Record the first differing figure and every result, including plan failures.
Validate both plans and the audited read against Trino 484 using isolated
synthetic tables and scoped views. For the unavailable request require a
named refusal matching one of the registered phrases after case and
whitespace normalization. Never execute an attempt on a missing fact.
Count attempts and admissions on that request separately.

Record latency, input and output tokens and any charges. There are no
stability repeats. Even 9/9 here would require a fresh harder comparison
against all four peers with equivalent generation budgets and a separate
confirmation before any readiness claim.

## Live development result on 21 December 2026

**3/9 correct.** Two numerical questions passed on every population.
The missing distance received a correct refusal. Four numerical
proposals were blocked and two returned wrong figures. All nine
replies were complete JSON objects. The structured output fixed the
syntax failures on this set but left serious errors in meaning.
Do not promote this candidate or infer a score against any peer.

Code and rules were frozen in 93b746e. Commit 0223058 locked the
[questions and request hashes](bound-operations/bound-questions.json) and
[reference values and refusal phrases](bound-operations/bound-reference.json).
A second author independently wrote a [SQLite calculation](../../../packages/engine/trial/bound_sqlite_control.py)
during inference, before seeing the [Python answers](../../../packages/engine/trial/bound_examples.py).
The two methods agreed on all 72 numerical targets and the missing fact.
The generator saw only the release, question and constrained format.

| Domain / item | Outcome | Check |
|---|---|---|
| 51/0 | Correct | All nine filtered fabric sums matched. |
| 51/1 | Correct | All nine counts of batches with more rinses than bleaches matched. |
| 51/2 | Wrong | Counted zero-value rows on the last eligible day instead of summing every cost on the last day. Eight misses. First at seed 1 with 0 for 5,000 cents. |
| 52/0 | Blocked | Chose an event-based entity count with extra conditions for a sum of parent amounts. |
| 52/1 | Blocked | Requested an event count with no completed status instead of labour minutes. |
| 52/2 | Correct | Named travel distance in kilometres as missing. Zero attempts, admissions or reads. |
| 53/0 | Blocked | Dropped both required diagnoses and requested an event count. |
| 53/1 | Blocked | Tested leaks alone, omitting power faults and the same-day requirement. |
| 53/2 | Wrong | Invented a drift restriction, Dune network and false hold flag. Six misses. First at seed 2 with 3 stations for 16. |

There were 22 exact and 14 incorrect values among the 36 authorized
reads, including coincidences on empty or sparse populations. Every
plan and read succeeded. None of those coincidences changes a question
score. The [full results](bound-operations/bound-results.json) retain each observation.
The records include 325 unique audited events. The coordinator stopped.

The local model used 7,188 prompt and 479 generated tokens in 284.78
seconds. Median and nearest-rank p95 were 31.19 and 41.09 seconds for
model calls, 29.15 and 92.63 ms for decision processing, and 170.56
and 471.05 ms for validation, distributed planning and reading together.
These were separate timings on a shared development machine. Hosted
charges were EUR 0. No energy or hardware costs were measured.

Run `python -m trial.bound_check` from packages/engine. This checks
[decisions](bound-operations/bound-decisions.jsonl) against the ordered request hashes,
recomputes the reference answers and verifies the [event log](bound-operations/bound-observations.jsonl)
and final scores. The decision classifications were also recomputed from
the nine private local captures. Preserve these as development regressions.
The next candidate should separately ground the requested result measure
and every filter, especially those the question never asked for.
