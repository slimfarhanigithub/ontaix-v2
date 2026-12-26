# Five-way wording study results

22 December 2026 in Paris. **Reject candidate d7cbcbc.** Ontaix
scored 0/15. LangChain and LlamaIndex each scored 3/15. Haystack
and Pydantic AI each scored 2/15. The native application prevented
a numerical answer to 11 of the 12 calculation requests before the
model saw them. It then abstained on all 18 calls including repeats.

This measures the [five configurations](README.md) using the same
15 reworded requests, known meanings, release permissions and local
model. Each score includes all 12 calculations and three unavailable
facts. One point requires eight exact values or a correct named refusal
without any answer attempt. No partial credit. These are development
results. The [prior blind result](../semantic-five/results.md) stands.

## From request to authorized result

| Application | Correct /15 | Exact calculations /12 | Blocked /12 | Truncated /12 | Failed plan /12 | Wrong answer /12 | Wrong figures / original reads | Attempted on missing /3 | Admitted on missing /3 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 12 | 0 | 0 | 0 | 0/0 | 0 | 0 |
| LangChain | 3 | 3 | 8 | 0 | 1 | 0 | 0/24 | 3 | 1 |
| LlamaIndex | 3 | 3 | 7 | 0 | 1 | 1 | 7/32 | 3 | 1 |
| Haystack | 2 | 2 | 3 | 1 | 1 | 5 | 27/56 | 3 | 2 |
| Pydantic AI | 2 | 2 | 3 | 1 | 1 | 5 | 27/56 | 3 | 2 |

A blocked result includes an abstention or a rejected proposal.
No application earned a correct refusal. The four peers made 12 false
acceptances in total, counting even the six attempts stopped at admission.
The evaluator withheld all 12 from execution. The three native refusals
did not identify the missing facts. Ontaix lost three paired questions
to each of LangChain and LlamaIndex, and two each to Haystack and
Pydantic AI. It won none.

All four peers calculated the work-order labour total and instrument
reading count correctly. LangChain and LlamaIndex also counted orders
with more distinct workshops completing than cancelling work correctly.
No application got a timing or multistage request right. Both truncated
answers reached the 512-token limit on the multistage instrument request.
Across originals, repeats and witnesses 52 plans failed. Trino reported
34 unsupported expressions and 18 aggregation errors. No read failed,
timed out or went unaccounted for.

## Where the native application failed

Rebuilding the [sealed requests](requests.json) reproduced the available
responses. Two numerical originals allowed only an abstention. Nine
allowed either an abstention or a missing-fact name. Only the work-order
labour total offered a calculation. The three truly unanswerable
questions offered a name or an abstention. Even perfect model choices
could therefore earn at most 4/15. The [registered screen](protocol.md)
required six calculations across all three releases.

The preprocessor requires a recognized report head, recognized vocabulary
and a complete interpretation of the scope before offering a calculation.
For example, it rejected an exclusion phrased as “with a full line” and
could not tokenize a plural possessive in the ranking request. Recognizing
the requested output alone did not rescue any of the three distinct-count
comparisons. Direct inspection of the private captures confirmed the model
chose abstention on every native call. Each used six output tokens,
with two distinct text hashes across the 18 replies. The matcher’s
possessive limitation did not determine the result. There was no proposed
missing fact to match. The lack of wrong native numbers supplies no
evidence of numerical reliability.

## Repeats and additional data

All 15 repeat pairs reproduced the first text, status and values. Zero
timing questions were correct twice. Haystack and Pydantic AI shared
prompts and matched each other on 18/18 texts using separate handlers.
Their results are correlated. The applications used different prompts,
admitted response forms and refusal processing. This study cannot
isolate the effect of any one library.

| Application | Wrong / primary reads including repeats | Wrong / additional reads | Additional failed plans |
|---|---:|---:|---:|
| Ontaix | 0/0 | 0/0 | 0 |
| LangChain | 0/24 | 0/3 | 1 |
| LlamaIndex | 7/32 | 1/4 | 1 |
| Haystack | 29/64 | 4/7 | 1 |
| Pydantic AI | 29/64 | 4/7 | 1 |

The [primary results](results.json) include 32 zero targets out of 96
primary reference cells. The [additional cases](stress.json)
use nonzero targets for each calculation. Every primary success also
passed its witness. Haystack and Pydantic AI both matched the dye-house
comparison witness despite getting the original wrong. For the dye cost
witness, LlamaIndex returned 337 cents and both returned 159 instead of
684. Both counted eight stations instead of four on the distinct-day
comparison. There were 65 wrong figures on 184 primary reads including
repeats and nine more on 21 additional reads.

## Time and cost

| Application | Inference seconds | Assessment ms | Planning and read ms | Input / output tokens |
|---|---:|---:|---:|---:|
| Ontaix | 18.63 / 28.69 | 9.90 / 33.25 | No calls | 10,175 / 108 |
| LangChain | 47.16 / 82.63 | 16.73 / 188.53 | 105.82 / 521.94 | 12,878 / 2,724 |
| LlamaIndex | 48.57 / 74.38 | 40.74 / 110.08 | 155.18 / 559.30 | 12,716 / 2,758 |
| Haystack | 46.38 / 98.06 | 56.55 / 156.17 | 220.23 / 886.62 | 9,674 / 3,041 |
| Pydantic AI | 45.40 / 99.09 | 52.50 / 230.13 | 226.76 / 835.99 | 9,674 / 3,041 |

Median / p95. Each application made 18 measured calls. Assessment excludes
framework batch startup and parsing. Primary execution includes failed
plans and repeats but excludes setup and witnesses. Total inference took
3,753.83 seconds. The machine also ran regression tests during part of
generation. Response lengths and machine load differ, so these timings
do not establish a speed advantage. Hosted cost EUR 0. Local hardware
and electricity costs were unmeasured.

## Reproduction and next step

From packages/engine, run `python -m trial.role_replay`. Two independent
collections of the same private responses through the installed handlers
agreed on all [decision fields](decisions.jsonl) except measured assessment
time. The offline replay checks the registration at 69d773d, the source
identities, both independent references, the [1,100 audit events](observations.jsonl),
both plans before each authorized read, the two result files and the
[development decision](../../../../packages/engine/trial/role_screen.py).
It verifies the saved decisions and observations without reissuing any
inference or database query. The original captures remain private.

Give the model a way to assign roles to release-linked mentions without
first requiring a second parser to recognize the entire sentence. Check
every modifier against its own field and operand before compilation.
Measure which original requests can express the intended task before
spending another 90 calls. Retain every failure and use this bank only
for development. No change to production Ask, DAX verification, the
five T-001 criteria or any readiness threshold.
