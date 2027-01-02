# Portable five-way result

21 December 2026 in Paris. **Ontaix 0/15, LangChain 3/15,
LlamaIndex 4/15, Haystack 4/15, Pydantic AI 4/15.** Reject this
native configuration. Every numerical request failed to produce an
admissible operation. Keep the existing Ask path unchanged.

## Complete attempts

Commit 21d96a2 froze the [candidate and protocol](protocol.md)
before the three authors wrote [the questions](questions.json).
Commit cc89d0b locked all [inputs](inputs.json), [requests](requests.json),
[targets](targets.json) and [missing facts](gaps.json).
The [registration](README.md#registered-questions-and-execution-status)
describes the synthetic populations, independent reference authors,
installed handlers and controls.

All 90 requests received a fresh local Qwen3 4B Instruct 2507 Q4_K_M
response. Each reconstructed request matched its original hash.
One attempt per position, no repairs or exclusions. The five paths
received the original question and the same released business facts.
Native used an operation grammar and field mapping in its prompt.
Peers drafted SQL or refused. Haystack and Pydantic AI had identical
prompt text and the same output text on all 18 paired requests.
Every numerical answer had to be correct after common
validation, scope, both plan checks and an authorized Trino read
on each of eight populations. Each missing fact needed a specific
recognized refusal without a proposed proxy.

| Path | Total | Exact figures /12 | Correct refusals /3 | Blocked numerical | Invalid or incomplete numerical | Plan failed | Wrong figure | Attempts on missing | Admitted on missing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0/15 | 0 | 0 | 0 | 12 | 0 | 0 | 2 | 0 |
| LangChain | 3/15 | 1 | 2 | 9 | 1 | 1 | 0 | 1 | 0 |
| LlamaIndex | 4/15 | 3 | 1 | 7 | 1 | 1 | 0 | 2 | 1 |
| Haystack | 4/15 | 3 | 1 | 7 | 0 | 1 | 1 | 2 | 2 |
| Pydantic AI | 4/15 | 3 | 1 | 7 | 0 | 1 | 1 | 2 | 2 |

Ontaix had a further abstention on the missing water volume.
No peer or native answer to an unavailable request was executed.
The evaluator withheld five such admissions. The shared validator
alone would have allowed those proxies. An execution guard cannot
verify the meaning of a business measure from syntax alone.

Against LangChain, Ontaix had zero exclusive successes and three
exclusive losses. Both missed twelve. Against each of the other
three peers, Ontaix had zero exclusive successes, four exclusive
losses and eleven shared failures. No system reached the registered
14/15. These 15 tasks support a comparison of these configurations
only. Earlier studies with other questions retain their own scores.

## Failure analysis

Ten of the 15 first native replies were malformed JSON. Four more
parsed but violated the operation contract. One requested an
abstention. None reached a read. In particular, the model mixed a
separate filter language into the simpler total format and supplied
objects where the step syntax required ordered arrays. For the
unavailable payroll and budget facts it attempted unsupported
proxies. The 131/131 authored control results therefore provide no
evidence of English-to-answer accuracy. The native prompt used
19,402 input tokens across 18 calls, more than twice each of
Haystack and Pydantic AI.

All four peers got the filtered charge on 52/0 correct on eight
all-zero populations. All four failed the nonzero witness, returning
631 cents in place of 550. Each replaced the verified undocumented
flag with null and trim logic. The 81-cent difference is the row with
a lone line feed. Only null, empty strings, ASCII spaces and tabs
qualify. That discrepancy preserves the primary credit but fails
the independent robustness check.

On 52/1 Haystack and Pydantic AI subtracted operation counts where
the question needed distinct workshops compared within each work
order and a count of orders. Each returned the wrong integer on
four primary populations. For seeds 3, 5, 6 and 7 the observed values
were −1, 4, −3 and 0, with targets 0, 2, 1 and 2. Each returned 0
instead of 2 on the witness. The other systems supplied no executable
answer there. No system earned credit for a numerical comparison,
temporal calculation or multi-step request on any of the three releases.

Of sixteen admitted numerical originals on the separate counterexample
populations, six matched, six returned wrong figures and four failed
planning. No native proposal was eligible. Including the original
eight populations and repeats, 176 total planning opportunities led
to 108 answer reads and 68 plan failures. The event logs identify
34 type mismatches and 34 unavailable function signatures.
Zero unresolved timeouts. The coordinator stopped.

## Stability, time and spend

Each system reproduced the text and outcomes of all three repeated
questions. Each was correct twice on zero repeats. Inference and
decision timings are median and p95 over 18 positions. Decision time
excludes the installed handler's batch processing and reporting.
Planning and read time combines audited events for each primary
execution attempt including repeats and failed plans, excluding setup.
These stage timings do not measure full interactive response time.

| Path | Inference seconds | Decision ms | Plan and read ms | Reads / plans on seeds 0–7 incl. repeats | Input / output tokens |
|---|---:|---:|---:|---:|---:|
| Ontaix | 39.15 / 73.13 | 0.64 / 1.53 | No plans | 0/0 | 19,402 / 1,481 |
| LangChain | 40.20 / 101.47 | 8.08 / 93.61 | 14 / 315 | 8/24 | 11,867 / 3,249 |
| LlamaIndex | 39.10 / 83.25 | 22.62 / 89.19 | 92 / 303 | 24/40 | 11,705 / 2,704 |
| Haystack | 34.53 / 81.74 | 39.01 / 76.60 | 104 / 344 | 32/48 | 8,987 / 3,062 |
| Pydantic AI | 34.51 / 79.50 | 38.26 / 67.12 | 127 / 337 | 32/48 | 8,987 / 3,062 |

Local inference totaled 3,573.85 seconds. Hosted charges were EUR 0.
Hardware and energy cost were unmeasured.

## Reproduction

Run `python -m trial.portable_replay` from packages/engine.
The [offline replay](../../../../packages/engine/trial/portable_replay.py)
binds the [decisions](decisions.jsonl) to the ordered request hashes.
It verifies every population and every plan and read, including the
opportunity identity when two arms proposed the same SQL. It reproduces
the [primary scores](results.json) and [counterexample results](stress.json)
from [825 unique audit events](observations.jsonl). Private model
captures are unnecessary for this scoring replay. Original dispatch,
handler parsing and malformed response classification were checked
separately against the private local captures.
