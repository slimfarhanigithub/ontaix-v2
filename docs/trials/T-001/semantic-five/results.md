# Five-way semantic planning results

21 December 2026 in Paris. **Reject candidate 297cb31. Ontaix 0/15,
LangChain 2/15, LlamaIndex 4/15, Haystack 1/15, Pydantic AI 1/15.**
No system met the [registered criteria](protocol.md). LlamaIndex
produced four exact answers including their independent witnesses.
Ontaix produced no authorized numerical result or credited refusal.

## Complete outcomes

The [registration](README.md) at def3739 fixed the 15 English questions,
90 request positions, three known vocabularies, 24 new primary
populations, three separate witnesses, and two independent references.
One local model inference per application and question. A point requires
all eight exact values or a correct named refusal without attempting an
answer. A correct number on fewer populations earns no partial credit.

| Application | Correct /15 | Numerical correct /12 | No admitted plan /12 | Planning failure /12 | Wrong answer /12 | Wrong figures / original reads | Attempted on missing /3 | Admitted on missing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 12 | 0 | 0 | 0/0 | 0 | 0 |
| LangChain | 2 | 2 | 9 | 1 | 0 | 0/16 | 3 | 1 |
| LlamaIndex | 4 | 4 | 6 | 2 | 0 | 0/32 | 3 | 1 |
| Haystack | 1 | 1 | 6 | 1 | 4 | 23/40 | 3 | 2 |
| Pydantic AI | 1 | 1 | 6 | 1 | 4 | 23/40 | 3 | 2 |

All four peers attempted all three unavailable facts. Six attempts
passed admission. The evaluator withheld every attempt from execution.
Zero native wrong figures reflect zero native numerical coverage.
No arm earned a correct refusal. Ontaix had zero exclusive wins and lost
2, 4, 1 and 1 paired questions respectively. The [complete results](results.json)
include every primary target, status and observation.

## Where the process failed

* **Ontaix.** The compiler diagnostic passed 108/108 checks on previously
  seen wording. On new wording the native English parser constructed
  zero candidate plans across the 12 numerical originals. The model
  could only name a missing fact or skip. There were ten invalid reasons,
  one skip and one false refusal on the numerical originals. It treated
  credits as an unavailable fact in a request for a signed total.
  The three genuine missing facts all yielded invalid reasons.
  For two identity questions the proposed names used identifier-style
  underscores. The native validator rejected these before the shared
  scorer could recognize them. The third response named a request date
  instead of the approval or dispatch record. No retrospective credit.
* **LangChain and LlamaIndex.** Both returned the exact work-order
  labour total and distinct-workshop comparison. LlamaIndex also got the
  dye cost and instrument reading total. Admission rewrote the LlamaIndex
  dye-cost query, the only such change on an admitted read. The score
  credits the complete application. No arm solved any timing or
  multistage request. Across all arms, primary repeats and witnesses,
  61 plan attempts failed, with 34 unsupported expressions, 18 nested
  aggregates and nine expressions outside the aggregation rules.
* **Haystack and Pydantic AI.** Both passed the work-order labour total.
  Each miscounted readings as checks, giving 4 instead of 585 on a
  witness. A status filter excluded every comparison row on the
  dye-house question, returning 0 instead of 3. The note predicate
  admitted unrelated dye treatments, producing 688 instead of 684.
  Both matched another witness despite failing the corresponding
  work-order timing question across primary populations.

The [separate witnesses](stress.json) yielded ten exact and six wrong
figures on 16 reads and five failed plans. All eight primary successes
across applications also passed their witnesses. There were no timeouts,
read errors, transport losses or incomplete replies. All 90 model replies
decoded as JSON.

## Repeatability and cost

Each arm reproduced all three repeated texts and outcomes, including
failures. No repeated timing question was correct twice. Haystack and
Pydantic AI used separate installed pipelines but shared identical prompts
and produced identical replies in all 18 paired positions.

| Application | Inference seconds | Assessment ms | Planning and read ms | Primary reads including repeats | Input / output tokens |
|---|---:|---:|---:|---:|---:|
| Ontaix | 16.06 / 24.78 | 1.35 / 6.95 | No calls | 0 | 10,681 / 140 |
| LangChain | 36.66 / 64.69 | 8.22 / 76.66 | 110.16 / 432.84 | 16 | 12,787 / 2,518 |
| LlamaIndex | 36.89 / 95.81 | 62.31 / 205.54 | 90.22 / 344.13 | 32 | 12,625 / 2,764 |
| Haystack | 32.39 / 71.54 | 30.20 / 84.16 | 198.88 / 652.06 | 48 | 9,583 / 2,680 |
| Pydantic AI | 33.80 / 70.29 | 35.33 / 70.60 | 192.29 / 696.11 | 48 | 9,583 / 2,680 |

Times are median / p95. Model and assessment times cover 18 positions
per arm. Planning and read timings include failed plans and repeats.
They exclude witnesses, fixture setup and framework batch startup.
Total inference took 3,053.03 seconds. The development machine also
ran tests during portions of the trial. Latency comparisons across
these different completion lengths and workloads are inconclusive.
Hosted cost was EUR 0. Electricity and hardware costs were unmeasured.

## Reproduction and decision

Two offline collections through the installed handlers agreed on all
non-timing fields in the [decision file](decisions.jsonl). The separate
archive replay below checks the stored decisions. Checking rejected wording
and reproducing the handlers require the private captures. Run
`python -m trial.semantic_replay` from packages/engine. This checks the
frozen registration, independently recalculated targets, 974 distinct
[audit events](observations.jsonl), both plans before every read,
144 primary reads and 16 witness reads. The isolated coordinator and
model process stopped. The previous benchmarks retain their scores.

Prioritize broader interpretation of unseen questions and valid named
refusals. Verify that every recognized condition survives compilation.
Run another full comparison only after demonstrating broader coverage
and protecting against wrong numbers. These findings apply to these
five configured paths on this trial. They establish no production,
market-wide, other-model or live DAX result.
