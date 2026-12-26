# Five paths with a small local model

21 December 2026 in Paris. [Registered before authorship](protocol.md).
[Questions](questions.json), [reference functions](../../../../packages/engine/trial/local_reference.py),
[decisions](decisions.jsonl), [audited reads](controls.jsonl) and
[results](results.json) are separate from the closed hosted trials.

This is a first development measurement with real generation through
the [five installed handlers](../five-frameworks/README.md).
It does not replace the 25/27 result on the older integer study.
One independent author supplied nine new questions on three familiar
schemas and wrote two separate reference implementations in Python
and SQLite. They agreed for all 36 targets. All six expected values
per answerable question differed. Each path had the same six numerical
questions, three missing facts and three repeats. Every admitted
numerical answer had to match all six populations. Repeats add
nothing to the first score.

The fixed [Qwen model](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF)
ran locally on the CPU via [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13565)
with no remote service. All paths received their actual framework
messages under the 8,500-byte ceiling. The maximum measured envelope
was 8,099 bytes. The local service received messages only. The native
JSON guidance remained but no path had server-enforced formatting.
Haystack and Pydantic AI used identical custom prompts. They cannot
be treated as independent prompt designs. This measures each handler
with one small quantized model. It says little about a hosted model
or a different prompt design.

The first native reply was lost when fractional timing metadata
could not be serialized. A regression now covers that defect. The
original call counts as a miss with unknown text, attempted state,
latency and tokens. It was never redispatched. The paired column
excludes that question for all paths and is descriptive only.
The primary score always uses all nine. Generation times reflect
shared desktop load. The local provider charge was zero.

## Result

**No path produced a correct result.** The five-way study contained
45 first attempts and 15 repeat attempts. None produced an admissible
numerical query or a valid specific refusal. The SQL execution stage
therefore had zero reads. Its empty log is intentional. All 15 repeats
had the same response text as their first attempts.

| Path | All /9 | Numbers /6 | Refusals /3 | Paired /8 | Repeated text /3 | Correct twice /3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix | 0 | 0 | 0 | 0 | 3 | 0 |
| LangChain | 0 | 0 | 0 | 0 | 3 | 0 |
| LlamaIndex | 0 | 0 | 0 | 0 | 3 | 0 |
| Haystack | 0 | 0 | 0 | 0 | 3 | 0 |
| Pydantic AI | 0 | 0 | 0 | 0 | 3 | 0 |

| Path | SQL | Refusals | Blocked | Invalid | Incomplete | Errors | Unavailable attempts | Unavailable SQL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix | 0 | 0 | 0 | 8 | 0 | 1 | 3 | 0 |
| LangChain | 0 | 0 | 0 | 0 | 9 | 0 | 3 | 0 |
| LlamaIndex | 0 | 0 | 0 | 0 | 9 | 0 | 3 | 0 |
| Haystack | 0 | 0 | 9 | 0 | 0 | 0 | 3 | 0 |
| Pydantic AI | 0 | 0 | 9 | 0 | 0 | 0 | 3 | 0 |

| Path | Measured | Input tokens | Output tokens | Median s | p95 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ontaix | 11 | 17971 | 1963 | 36.89 | 44.84 |
| LangChain | 12 | 18618 | 6144 | 58.00 | 86.00 |
| LlamaIndex | 12 | 18510 | 6144 | 54.71 | 77.56 |
| Haystack | 12 | 16446 | 1893 | 25.98 | 53.54 |
| Pydantic AI | 12 | 16446 | 1893 | 26.63 | 50.94 |

The first table gives accuracy and stability. The second reports
first attempts, including three attempts per path to answer questions
with a missing field. The protocol records those attempts as false
acceptances for grading, even when a veto intervenes. **Zero were
admitted as SQL.** Population statuses in the score file carry each
miss across the six expected inputs. They do not count as reads.
The timing table includes repeats and uses the nearest rank for p95.

## Diagnosis

* All 11 captured native completions wrapped their JSON inside
  Markdown. The registered native contract requires a bare object.
  A separate diagnostic removed only complete JSON fences. The guard
  still blocked ten proposals. The remaining one was never run and
  cannot receive credit. Keep all original scores unchanged.
* Every LangChain and LlamaIndex response reached the 512-token cap.
  A partial completion is not a valid proposal. Extending the limit
  after seeing these outcomes would require a separate trial.
* Haystack and Pydantic AI produced fenced SQL under the same custom
  prompts. For Haystack, a separate check of the twelve unwrapped
  proposals found eight table and four column binding errors.
  Neither handler produced an admitted query.

Reject this model and prompt configuration for deployment. No result
here can establish a market ranking. The high-impact next experiment
is reducing the available choices to logical metric and dimension
identifiers. Preserve the same refusals and measure on fresh data.

## Reproduction

The retained decisions have complete-text digests where available,
completion reasons, request hashes and token counts. The first loss
has no observed reply. The original model text is not in this archive.
The [audit](../../../../packages/engine/trial/local_replay.py) verifies
schedule, status, admission, references and saved results. It cannot
reconstruct a discarded draft or prove that a digest came from a model.
Run from packages/engine.

```powershell
.venv/Scripts/python -B -m trial.local_replay
.venv/Scripts/python -B -m pytest -q tests/test_local_answers.py tests/test_local_generation.py tests/test_local_assessment.py tests/test_local_replay.py
```
