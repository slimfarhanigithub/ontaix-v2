# Grouped questions across five complete answer paths

21 December 2026, Paris. **Ontaix tied LangChain at 3/15. LlamaIndex,
Haystack and Pydantic AI each scored 2/15.** This fails the registered
14/15 threshold, the strict lead and the robustness checks. Keep
the candidate out of ordinary Ask. Even on this focused set, none of
the systems delivered reliable grouped answers.

## Design

[Candidate and protocol](protocol.md) frozen at 762bffc before authorship.
Three independent authors wrote five questions apiece on three familiar
synthetic releases. These are new [questions](questions.json) on known
schemas. At 62c8d27, [request hashes](inputs.json), [refusal labels](gaps.json)
and independent calculations in [Python](../../../../packages/engine/trial/group_five_python.py)
and [SQLite](../../../../packages/engine/trial/group_five_sqlite.py) were locked.
Both references agreed on 72 original targets and 84 additional targets.
Twelve further nonzero witnesses serve as a separate diagnostic.

The [five installed handlers](../five-frameworks/README.md) each took
one fresh local Qwen3 4B Instruct 2507 Q4_K_M call per opportunity.
The same question, catalog and glossary passed through each framework's
own instructions, parsing and the shared Ontaix approval checks. Haystack
and Pydantic AI used identical prompt text. All 90 calls returned and
matched their original request hashes. No retries. The 15 repeated
attempts carry no additional credit. Numerical credit requires the exact
authorized result on all six original populations. A missing fact
requires an accepted, specific reason without a proposed answer.

## First attempts

| Path | Total | Exact figures /12 | Accepted refusals /3 | Blocked numerical | Wrong reason | Attempts on missing | Admitted on missing |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 3/15 | 2 | 1 | 10 | 1 | 1 | 0 |
| LangChain | 3/15 | 3 | 0 | 9 | 1 | 2 | 1 |
| LlamaIndex | 2/15 | 2 | 0 | 10 | 1 | 2 | 1 |
| Haystack | 2/15 | 2 | 0 | 10 | 1 | 2 | 1 |
| Pydantic AI | 2/15 | 2 | 0 | 10 | 1 | 2 | 1 |

All five answered the filtered totals 38/0 and 40/0. Only LangChain
received credit on 38/1. Only Ontaix received credit on 38/4. The
remaining eleven questions were misses for every system. This gives
Ontaix one exclusive success against each competitor, with one exclusive
loss against LangChain and zero against each of the others.

All four peers attempted an insured-value answer that passed the shared
guard. The trial withheld execution using the frozen unavailable-fact
key. That key is available to the evaluator only. On 40/4 all five
attempted an answer without a rider identity. None reached execution.
No unavailable request was read. The guard alone cannot establish
that an admitted proposal uses the right business concept.

The frozen matcher rejected the peers' unit-only reasons on 38/4
and Ontaix's longer wording about the missing insured value on 39/4.
These are plausible refusals on human inspection. Crediting all five
of those wording differences would raise each total by one and leave
the tie intact. This sensitivity check does not change any score.

## Why Ontaix missed

The general path got 3/11. The missing-identity path got 0/4. Its
heuristic treated three answerable subjects as unbound, including
kiln and day pairs, station and day pairs, and bikes referred to later
in a question. The model still attempted an unavailable rider count.
The comparison menu was offered on **zero** questions. This trial
does not measure how well the model chooses an offered operation.

Screening the ten blocked numerical proposals separately identified
five unapproved relationships, four invalid scalar result shapes and
one unresolved column. The approved parent key did not authorize
a second equality between event day and booking day. Keep these
checks in place. The authored [group controls](../group-controls/README.md)
had passed 156/156. That coverage did not reach the user through this
English routing step.

## Read verification and failures

The isolated Trino 484 coordinator checked visible rows, validation and
distributed plans before reads. Eleven first numerical proposals made
66 successful original reads with zero wrong cells. Every repeat was
blocked. Only the kiln and rental domains had an executable numerical
proposal. No shipping query earned credit through an absent read.

Seven additional populations gave 77 reads. Seventy matched. All five
systems overflowed on 38/0 at seed 11, whose expected total is
9,223,372,036,854,775,809. The audit recorded NUMERIC_VALUE_OUT_OF_RANGE.
The extra LangChain credit on 38/1 came from six all-zero targets.
Its query counted repeated rows at one kiln instead of distinct kilns
within a day. It returned 1 instead of 0 on seeds 9 and 12. On the
separate diagnostic at seed 13, ten of eleven reads matched. That same
query returned 1 instead of 2. Ontaix had 13/14 matching additional
reads, one overflow, and 2/2 diagnostic matches.

Across both phases there were 154 actual answer reads and 799 unique
verified audit events. The coordinator stopped. See the [decisions](decisions.jsonl),
[original outcomes](results.json), [stress outcomes](stress.json)
and [audit](controls.jsonl). Run `python -m trial.group_five_replay`
from packages/engine for the offline [integrity check](../../../../packages/engine/trial/group_five_replay.py).
It uses the frozen decisions and reconstructs every grade from the
reference calculations and events. It makes no model or database calls.

## Stability, time and spend

Each path reproduced the text and outcomes of all three repeated
requests, with zero correct twice. The table shows median and p95
inference time over 18 calls per path, then median and p95 total
validated planning and read time per original numerical execution.
These timings cover separate stages. They exclude fixture setup and
framework startup. P95 for 18 calls is the longest observed call.

| Path | Inference seconds | Plan and read ms | Original reads | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|
| Ontaix | 25.69 / 59.51 | 151 / 548 | 12 | 9,938 | 2,173 |
| LangChain | 36.03 / 67.97 | 159 / 455 | 18 | 11,366 | 2,542 |
| LlamaIndex | 39.64 / 56.31 | 153 / 273 | 12 | 11,204 | 2,528 |
| Haystack | 29.96 / 46.50 | 146 / 441 | 12 | 8,486 | 2,354 |
| Pydantic AI | 29.96 / 50.61 | 175 / 264 | 12 | 8,486 | 2,354 |

Local inference totaled 3,006 seconds. Incremental hosted spend was EUR 0.
Local energy and hardware cost were unmeasured. These findings concern
the specified model and configurations only. Question mix and versions
differ across studies. Preserve the earlier scores separately.
