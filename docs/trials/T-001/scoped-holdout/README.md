# Four-domain blind comparison

21 December 2026 in Paris. Native answered **46 of 64** eligible questions
(71.88%). LangChain answered 38 (59.38%) and LlamaIndex 37 (57.81%).
Native led on this sample and fell 12 answers short of the required 58.
It also produced a wrong figure on a first attempt and another on a
repeat. The release fails. Preserve the current default.

| Path | Exact / 64 | Numeric on all five inputs | Wrong | Blocked | Planner failed | Refused | False accepts / 16 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 46 | 47 | 1 | 16 | 0 | 1 | 0 |
| LangChain | 38 | 39 | 1 | 23 | 2 | 0 | 0 |
| LlamaIndex | 37 | 38 | 1 | 26 | 0 | 0 | 0 |

No invalid cells, nulls, execution failures, truncated completions
or transport failures. Of the 17, 25 and 26 missing numbers, the
scope or binding check accounted for 15, 22 and 24. One draft per
path failed the scalar check. LlamaIndex also failed one closed-value
check. LangChain encountered NOT_SUPPORTED twice on every population.
Native incorrectly declined 36-14, citing a missing net charge even
though the signed row amounts were available.

| Path | Parcels / 16 | Productions / 16 | Meters / 16 | Agreements / 16 | Common / 31 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 14 | 13 | 9 | 10 | 30 |
| LangChain | 12 | 10 | 7 | 9 | 30 |
| LlamaIndex | 12 | 9 | 7 | 9 | 30 |

In order of population, native had 47, 47, 46, 47 and 47 exact answers.
LangChain had 39, 39, 38, 39 and 39. LlamaIndex had 38, 38, 37, 38 and 38.
All paths were equally accurate on the 31 questions all three executed.
Native's higher score came from wider coverage. Against LangChain, 12
questions favored native and four favored LangChain. Against LlamaIndex
the split was 11 to two. Descriptive paired two-sided exact sign tests
gave p = 0.0768 and p = 0.0225. They do not adjust for two comparisons
or dependence within four authored domains. No general lead established.

## Incorrect figures and stability

The first attempts all missed 34-05 on the sparse population. In
population order the reference cents were **0, 25, -7, 0, 244**.
Native and LlamaIndex returned **-15** on the third input, LangChain
**-2**. The question ranks a window ending on each event date. The
references count a hub with inspections or returns as active, even
without loads or collections. Native and LlamaIndex required a load
or collection within the window. LangChain required positive pieces.
"Skip idle hubs" could encourage a narrower interpretation. We kept
the original question and reference. On Beacon all four endpoints tied at zero
pieces. The earliest contributed -5 cents. Requiring a load or
collection changed it to -13. Requiring positive pieces removed
Beacon entirely. River Gate contributed -2. Every other first-attempt
numerical result matched on all five inputs.

Eight prescheduled numerical questions per path were repeated once,
without replacing any first attempt. Matching includes equal verdicts
and all observed rows. Shared vetoes can match without any number.

| Path | Exact repeats / 8 | Same verdict and rows / 8 | Blocked twice | Same numbers / numeric twice |
| --- | ---: | ---: | ---: | ---: |
| Native | 3 | 4 | 2 | 2/3 |
| LangChain | 3 | 5 | 3 | 2/3 |
| LlamaIndex | 3 | 8 | 5 | 3/3 |

Native and LangChain both changed a correct result on 34-04 to
**0, 10, 10, 0, 50** instead of **0, 13, 13, 0, 45** percent.
Both repeated SQL proposals averaged decimal indicators 1.0 and 0.0
before scaling to a percentage. The three nonzero fractions were
1/8, 1/8 and 33/73. Early rounding can change the answer.
See [Trino decimal arithmetic](https://trino.io/docs/current/functions/decimal.html).
Native and LangChain each had four repeat vetoes, LlamaIndex five.
The nine pairs executed twice all used different SQL text. None of the
ten pairs blocked twice had matching discarded response hashes.

## Timing and estimated cost

First attempts include the 14 unavailable cases that reached each
provider. Read times cover only SQL execution on eligible inputs,
excluding metadata, validation and planning. Requests overlapped.
These are per-operation observations, with different read coverage.

| Path | Calls | Median / p95 provider ms | Reads | Median / p95 read ms | First EUR | Repeat EUR | First EUR per exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 78 | 3,693 / 6,973 | 235 | 81 / 197 | 0.50104 | 0.07009 | 0.01089 |
| LangChain | 78 | 2,750 / 6,392 | 195 | 81 / 177 | 0.40142 | 0.05316 | 0.01056 |
| LlamaIndex | 78 | 3,060 / 6,362 | 190 | 78 / 166 | 0.40858 | 0.05763 | 0.01104 |

All 258 calls settled. Six local prechecks consumed no tokens.
Uncached input, cached input and completion rates were EUR 2.187685,
0.218769 and 10.938426 per million respectively. The first pass had
no cached input. The native repeat on 35-00 had 1,024 cached input
tokens at call index 243. The reported cost already includes the credit.
The total estimate was EUR 1.491908068196. Peak exposure including
reservations was EUR 1.519548 rounded up, within EUR 1.55. The series
estimate is EUR 10.300925710897 of 12. Verify every later ledger before
dispatch. Remaining estimated headroom is under EUR 1.70. No reset of
the usage limit changes this ceiling.

## Design

The [decision rules](../scoped-drafting/prospective.md) and four
[release descriptions](../scoped-drafting/releases.json) were committed
at 119a2df before questions. Four new authors worked separately, each
with one release. Separate authors wrote independent SQLite references
from the rules and questions. A separate data author had no access to
the proposed answers. Both implementations agreed on the 400 question
and population pairs. All 64 numerical answers varied across inputs.
The [questions](questions.json), [references](references.json), input
code, dispatch order and request bodies were pinned before inference.
See the [manifest](freeze.json). All 80 questions are now regression data.

We checked the same proposed SQL on five inputs. A question earns one
point if all five answers match. This follows the motivation for
[testing SQL across multiple databases](https://arxiv.org/abs/2010.02840).
Agreement on finitely many inputs cannot prove equivalence. Locations,
note definitions, time rules and entities differ, but these still use
only two schema patterns. The data are synthetic. Each cell below shows
visible detail rows, or parents followed by visible details.

| Domain | Empty activity | Boundary | Sparse | Varied | Dense |
| --- | ---: | ---: | ---: | ---: | ---: |
| 34 Parcels | 0 | 63 | 16 | 60 | 721 |
| 35 Productions | 5 / 0 | 15 / 58 | 5 / 8 | 15 / 62 | 98 / 622 |
| 36 Meters | 0 | 81 | 10 | 66 | 721 |
| 37 Agreements | 5 / 0 | 15 / 66 | 6 / 7 | 16 / 58 | 98 / 628 |

We used native scoped direct drafting,
[LangChain Classic 1.1.0 create_sql_query_chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
and [LlamaIndex Core 0.14.26 NLSQLRetriever](https://developers.llamaindex.ai/python/framework-api-reference/retrievers/sql/)
in SQL-only mode. The comparison covers these specific configurations.
Each received the same question, catalog, glossary, calculation
instructions, one proposal opportunity and no tools. The frameworks
have different envelopes, system instructions and output formats.
No execution feedback, retries or selection between drafts. All used
the approved EU gpt-6-sol-2026-09-22 deployment with
[low reasoning effort](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning),
5,000 input and 1,200 total completion tokens per call.

The same location check ran first. All paths declined Summit hub and
Slate depot locally. The provider correctly named the missing fact or
excluded location on the other 14 cases per path. Zero false acceptances.
A withheld support label also prevented planning and reads on unavailable
items. It was never used to prompt, select or correct a proposal.
The label is an evaluation safeguard unavailable at runtime.

We used isolated Trino 484, checked the full authorized metadata and
rows before inference and again before each population's reads. The
binding, scalar and closed-value checks were common. Both validation
and a distributed plan were required before each read. A scope rejection
records the response hash and broad reason only. We cannot reconstruct
the lost SQL or attribute the cause of an individual rejection.

## Replay

From packages/engine, run `python -B -m trial.holdout_score` in the
engine environment with the pinned benchmark library environments.
This reconstructs all templates and scores the archive with no provider
calls or running Trino service. SQLite checks the references in memory.
The test suite also checks the results without requiring
the peer environments. See [calls](calls.jsonl), [setup](setup.jsonl),
[reads](reads.jsonl) and [results](results.json). All 2,678 distinct
database events were verified, including 675 reads of accepted proposals.
The coordinator was stopped. The same candidate would need to qualify
on two independent studies before promotion. It failed the first.
