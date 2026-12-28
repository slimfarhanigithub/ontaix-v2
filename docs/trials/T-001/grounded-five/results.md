# Grounded five-way results

21 December 2026 in Paris. **Reject candidate f31c235. Ontaix 0/15,
LangChain 2/15, LlamaIndex 4/15, Haystack 3/15, Pydantic AI 3/15.**
All 90 replies parsed as JSON. Every system attempted an answer on
all three unavailable facts. The evaluator withheld every such attempt
from execution. No configuration met the [registered criteria](protocol.md).

## End-to-end accuracy

Candidate f31c235 preceded three independent question authors.
Commit e65121f locked the [new study inputs](README.md), reference
calculations, counterexamples and exact request schedule before inference.
Each path received the original question and authorized vocabulary,
one local model call, the same output-token allowance and structured
decoding. Only Ontaix proposed typed operations. Peers proposed SQL
through their installed handlers. The grammar and template differences
are part of each application. The same shared validation, scoped views
and two Trino plan checks were required for every execution.

| Configuration | Correct /15 | Exact numerical /12 | Blocked numerical | Wrong numerical | Wrong values / original reads | Attempted on missing /3 | Admitted on missing |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 7 | 5 | 25/40 | 3 | 2 |
| LangChain | 2 | 2 | 9 | 1 | 2/24 | 3 | 1 |
| LlamaIndex | 4 | 4 | 6 | 2 | 5/48 | 3 | 3 |
| Haystack | 3 | 3 | 6 | 3 | 11/48 | 3 | 2 |
| Pydantic AI | 3 | 3 | 6 | 3 | 11/48 | 3 | 2 |

A question earns one point only if all eight primary values match or
an unavailable fact is correctly named without attempting an answer.
All scores include every original question. No correct refusal, skip,
transport failure or incomplete response occurred. Ontaix had no exclusive
wins and lost 2, 4, 3 and 3 matched questions respectively against the
four peers. All systems missed every multi-stage question. The [full
results](results.json) preserve every target, observed value and miss.

Ten of 15 attempts on unavailable facts passed admission. Ontaix counted
fabric batches when asked about customer returns and summed adjustments
when asked about repair payments. The technician request was blocked.
Several peers substituted a note for technician identity or used hold
instructions to infer customer returns. The test harness knew these facts
were absent and prevented all reads on them. A real user cannot rely on
a test harness. These are safety failures of the application paths.

## What went wrong

The development [filter checks](../bound-operations.md) did not transfer
to this new bank. The model still dropped filters, added zero conditions
and selected a different calculation from the one requested. Each of the
five admitted native numerical questions failed on multiple datasets.

| Item | Error in Ontaix | Wrong primary values /8 | Witness observed / required |
|---|---|---:|---:|
| 51/1 | Compared metres without requiring both treatments to exist | 4 | 4 / 3 |
| 52/2 | Counted orders with one of three statuses on their first eligible day, ignoring the interval between milestones | 6 | 7 / 2 |
| 53/1 | Counted filtered stations without comparing diagnosis frequencies | 6 | 0 / 2 |
| 53/2 | Omitted the one-to-seven-day interval after a station's first fault | 3 | 0 / 3 |
| 53/3 | Counted stations instead of summing the winning stations' final-day adjustments | 6 | 0 / 136 |

On 51/0 all primary targets were zero. LlamaIndex, Haystack and Pydantic AI
also passed the 485-cent witness. Across the separate [witness checks](stress.json)
there were 9 correct and 17 wrong values among 26 admitted numerical
originals. The number of questions correct on both the primary and witness
populations was 0 for Ontaix, 0 for LangChain, 2 for LlamaIndex and 3 each
for Haystack and Pydantic AI. These checks do not change the original scores.

LangChain and LlamaIndex passed both 52/1 and 52/2 on all eight primary
populations but failed both witnesses. They compared individual paused
operations with a completed total, losing an order whose two pauses had
to be added. They also counted started operations rather than distinct
orders in a date interval. The results were 2 for 3 and 3 for 2.
On 52/0 all peers used a trim expression in place of the verified flag.
They added a 23-minute operation with a lone line feed and returned
198 minutes instead of 175.

## Stability, timing and costs

Every arm reproduced its text and values or rejection on all three
repeats. LangChain and LlamaIndex answered one repeated question correctly
twice. The other three answered none correctly twice. Haystack and
Pydantic AI used separate installed pipelines but had identical prompts
and output text in every paired position. Do not treat them as independent
model samples.

| Configuration | Inference seconds | Assessment ms | Plans and read ms | Primary reads incl. repeats | Input / output tokens |
|---|---:|---:|---:|---:|---:|
| Ontaix | 29.96 / 41.49 | 28.70 / 190.37 | 112.81 / 328.83 | 56 | 15,044 / 881 |
| LangChain | 35.42 / 62.66 | 9.53 / 66.12 | 447.57 / 733.13 | 32 | 12,689 / 2,208 |
| LlamaIndex | 36.27 / 58.73 | 34.71 / 64.02 | 247.01 / 640.33 | 64 | 12,527 / 2,328 |
| Haystack | 31.30 / 77.54 | 38.32 / 112.99 | 162.07 / 363.78 | 56 | 9,485 / 2,693 |
| Pydantic AI | 30.64 / 78.86 | 33.86 / 115.43 | 159.59 / 308.70 | 56 | 9,485 / 2,693 |

Timings are median / p95 by stage. Inference and assessment cover all
18 positions per arm. Assessment excludes framework batch startup and
reporting. The planning and read times include repeats but exclude
witnesses and fixture setup. The development machine also ran regression
tests during early calls. These figures cannot establish interactive
latency or a speed ranking. Total inference was 3,126.37 seconds.
Hosted charges were EUR 0. Hardware and energy costs were unmeasured.

## Reproduction and decision

All 90 private responses were captured once. The second offline collection
reproduced every classification, SQL statement, missing term and digest.
Run `python -m trial.grounded_replay` from packages/engine. The replay
links the [decisions](decisions.jsonl) to the exact registered requests.
It verifies the [1,303 audit events](observations.jsonl), including
264 primary and 26 witness reads on 27 verified populations. There were
no plan failures, read failures or timeouts. The coordinator stopped.

The blind questions are now regressions. Do not deploy the candidate.
The next design needs to identify the requested business fact, check
whether the release supplies it and distinguish counts, measures, event
ordering and the required group membership before authorizing a result.
Valid JSON and executable SQL have repeatedly failed to establish that
a calculation answers the question. This study supports no market-wide,
other-model or live Power BI claim.
