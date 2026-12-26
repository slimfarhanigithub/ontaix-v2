# When should Ontaix suggest a ranking query?

**Keep the first prompt unchanged. Test the suggestion again after a
blocked self-join.** On this holdout the suggestion recovered six more
answers than ordinary correction, with no losses. Giving it on the first
attempt improved the total but lost a previously correct answer. The
[registered rule](protocol.md) disqualifies that use.

T-001, US-141. Internal Wave 0 study on 20 December 2026 in Paris.
The production engine, selected implementation and original scores are
unchanged. This study tests drafting and refusal, one part of T-001.

## First attempts with equal information

Each path answered the same 14 supported and four unsupported questions
twice. The unit below is a question in one pass. Each correct answer
had to return exactly one integer matching both references on all
three datasets. A blocked query earns no credit. A refusal needs the
missing noun. The populations test each answer and do not triple the score.

| First attempt | One event /12 | Several events /8 | Other /8 | Total correct /28 | Blocked /28 | Correct refusals /8 |
|---|---:|---:|---:|---:|---:|---:|
| Ontaix native | 0 | 5 | 6 | 11 | 17 | 8 |
| Native with ranking instruction | 12 | 5 | 6 | 23 | 5 | 8 |
| LangChain Classic | 12 | 4 | 6 | 22 | 6 | 8 |
| LlamaIndex | 12 | 4 | 6 | 22 | 6 | 8 |

- Native gained A01 through A06 in each pass with the instruction.
  A10 asks for the cost of **every** firing on each kiln's first day.
  The instruction gained A10 going forward and lost it in reverse.
  In reverse, ordinary native grouped costs by day and used the minimum
  date. The candidate proposed a blocked self-join. That single loss
  fails the decision rule. Repeated prompts gave different results.
- Each library missed A09, A10 and A14 twice. All 34 blocks across
  the four paths involved an unapproved link from firings to itself.
  Native rejected these internally. The common release check stopped
  peer SQL. Both checks precede planning.
- Zero false refusals on supported questions in the first pass or its
  reversal. All 32 unsupported replies identified the missing field.
  None proposed SQL. Neither native path named another missing field.
  Each library also mentioned alternative start and end times twice,
  an operator assignment or join twice and a model join once. These are
  additional explanations, scored once per question. A direct field
  for the requested fact would suffice in each case.
- No executed proposal on either stage gave a wrong number or shape.
  No planner errors, unusable replies or provider failures occurred.
  All 178 HTTP requests returned 200. A preflight stopped before the
  first request on a stale transport hash. Replacing it with the
  independently rendered kiln digest required no repeated requests.

## Corrections on the same rejection

Only the 17 supported ordinary native drafts blocked for self-joins
qualified. The original prompt, draft and rejection were reproduced
in the two-attempt adapter. The two second attempts differed only in
the system paragraph. First position alternated. No third calls.

| Second attempt | Correct /17 | False refusals | Blocked again | One event /12 | Several events /3 | Other /2 |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary correction | 9 | 6 | 2 | 8 | 1 | 0 |
| Correction with ranking instruction | 15 | 2 | 0 | 12 | 3 | 0 |

Gains came on A02, A03 and A09 forward, then A09, A05 and A04 in
reverse. There were no lost answers, new false refusals or new errors.
The three multi-event rejections cover A09 twice and A10 once. Neither
of the two-event questions A07 and A08 required correction.

Both corrections refused A14 in both passes. A14 asks for **all** pieces
from kilns with two or more passes. The proposals wrongly treated an
approved relationship as necessary. The reference counts passes per
kiln and sums pieces for every firing in qualifying kilns. The totals
are 778, 4,543 and 8,661. Test this distinction on fresh questions
before extending the instruction. Keep rates, order lines and other
unrelated controls in that test.

Combining the ordinary first results with those second attempts would
yield 20/28 for ordinary correction or 26/28 for guided correction.
These are reconstructions with extra calls. Each library received one
attempt. There is no matched two-attempt library score here. With only
18 distinct questions, no market ranking follows from these counts.

## Time and estimated usage

Times are milliseconds, median / maximum. HTTP covers model calls,
including refusals. SELECT covers recorded reads of admitted queries
on the three populations, excluding validation and planning. Neither
column measures app latency. The server and caches were shared across
sequential reads. The correction stage ran later.

| Stage and path | HTTP | SELECT | Reads | Estimated EUR |
|---|---:|---:|---:|---:|
| First, native | 1106.9 / 1560.2 | 57.2 / 178.4 | 33 | 0.06971 |
| First, with instruction | 1036.3 / 1369.7 | 51.8 / 144.1 | 69 | 0.07140 |
| First, LangChain Classic | 913.2 / 1605.6 | 53.1 / 311.3 | 66 | 0.05162 |
| First, LlamaIndex | 904.4 / 1580.0 | 52.6 / 150.9 | 66 | 0.05023 |
| Second, ordinary | 1091.1 / 2724.9 | 35.5 / 154.6 | 27 | 0.03846 |
| Second, with instruction | 1162.3 / 1435.9 | 34.8 / 89.8 | 45 | 0.04330 |

On the 17 paired cases, adding each original request duration to its
second gives 2404.4 / 4124.7 ms for ordinary and 2477.7 / 2734.9 ms
for guided correction. The guided second calls cost about 13% more in
aggregate. At the [trial rates](../meter-order/README.md#time-and-usage)
the first stage cost EUR 0.24295 against a 3.50 stop and the second
EUR 0.08177 against 1.35. Total estimated model usage was EUR 0.32472,
counting the original calls once. These estimates exclude infrastructure.
The provider reported zero cached tokens. First requests used 62,808
input and 9,649 output tokens. Corrections used 22,551 and 2,965.

## What was verified

The question author sealed the [questions](questions.json) and
[rules](rules.json) together before release. A separate author supplied
the generator. Another transcribed the questions for SQLite without
the rules. Python grouped and sorted the rows independently. All 42
integer answers agreed. Flipping the tie-breaking ID changed every
A01 to A08 result on all populations. Keeping just one row for A07 to
A10 also changed all 12 results. These checks cover specific errors.

| Seed | Kilns | Synthetic firings |
|---:|---:|---:|
| 12473 | 17 | 70 |
| 43867 | 71 | 296 |
| 95713 | 179 | 679 |

All paths used the same approved EU deployment of gpt-6-sol, version
2026-09-22, common instruction, question and released fields. Each
adapter retained its own output contract. No rows, reference rules,
case IDs or answers were sent. Requests rotated the starting path and
reversed the full sequence. The native paths used the same opt-in
scalar check. The isolated Trino 484 coordinator had no published
ports or outbound network. A separate setup identity installed the
tables. Source rows and column types were checked before each batch.

Primary sources checked on 20 December 2026 explain the design.
[Trino window functions](https://trino.io/docs/current/functions/window.html)
assign different row numbers even to peers. Ordering by date alone
cannot identify the specified ID, and selecting a single row would
drop ties on A09 and A10. The
[LangChain SQL chain](https://github.com/langchain-ai/langchain/blob/master/libs/langchain/langchain_classic/chains/sql_database/query.py)
accepts table context. The
[LlamaIndex SQL retriever](https://github.com/run-llama/llama_index/blob/main/llama-index-core/llama_index/core/indices/struct_store/sql_retriever.py)
can return SQL for separate checking. The [adapter](../../../../packages/engine/trial/meter_peers.py)
checks the installed versions, LangChain Classic 1.1.0 and LlamaIndex
Core 0.14.26. These comparisons concern those library paths.

## Reproduce offline

From `packages/engine` with the trial and comparison environments
installed, run `.venv/Scripts/python.exe -B -m trial.kiln_score`.
The [scorer](../../../../packages/engine/trial/kiln_score.py)
recreates 178 request digests, verifies the paired refusals, regenerates
the [references](../../../../packages/engine/trial/kiln_reference.py)
and replays the archived results with in-memory SQLite. No live model
or database server is needed.
It binds all 1,009 unique Trino event identities to statements, source
catalogs, role and resource group. These include 37 setup events, 54
activation and verification events and 306 reads each with two plans.
Logs contain synthetic proposals and measurements only. The temporary
coordinator was removed. Original T-001 baselines remain separate.
