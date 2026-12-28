# Five complete answer paths on previously unseen questions

21 December 2026 in Paris. **Ontaix scored 5/15. LangChain scored 6/15.
LlamaIndex, Haystack and Pydantic AI each scored 7/15.** None qualified.
The new trial measures 15 fresh questions on three familiar synthetic
releases. The earlier hosted 25/27 result used another model and other
questions. Keep the two studies separate.

## What counted

Commit 54761de froze the [protocol](protocol.md) and candidate before
question authorship. Commit accd559 fixed [the questions](questions.json),
[missing-fact terms](gaps.json), [input hashes](inputs.json), and two
independently written calculations in [Python](../../../../packages/engine/trial/five_python_ref.py)
and [SQLite](../../../../packages/engine/trial/five_sqlite_ref.py).
They agreed on all 72 numerical targets. Twelve questions required
a single exact number on every one of six populations. Three required
a specific refusal. Repeats add no credit. Every first attempt stays
in the denominator. The third question on each release was repeated.

Each installed handler formatted its own messages for Qwen3 4B
Instruct 2507 Q4_K_M. The trial made one real model call per
opportunity. During parsing, the reconstructed request had to match
the original. The [position hashes](requests.json) cover every call.
All 90 replies were captured. Each proposed answer went through the
same Ontaix compiler and scope checks. No alternative path or retry
was available. These are configured generation and parsing pipelines
using a shared data plane. Haystack and Pydantic AI shared a custom
prompt. A win under these conditions would still need an independent
confirmation before any claim of readiness.

## First attempts

| Path | Overall | Exact numbers / 12 | Refusals / 3 | Blocked numerical proposals | Failed plans | Wrong numerical answers | Wrong cells / primary reads |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 5/15 (33.3%) | 5 | 0 | 5 | 0 | 2 | 6/42 |
| LangChain | 6/15 (40.0%) | 4 | 2 | 7 | 0 | 1 | 5/30 |
| LlamaIndex | 7/15 (46.7%) | 5 | 2 | 6 | 0 | 1 | 5/36 |
| Haystack | 7/15 (46.7%) | 5 | 2 | 4 | 1 | 2 | 7/42 |
| Pydantic AI | 7/15 (46.7%) | 5 | 2 | 4 | 1 | 2 | 7/42 |

A failed plan counts once per question in this table. The two
nested aggregate proposals each failed Trino validation on six
populations. The shared policy also rejected proposals before
planning, including some SQL shapes that the database may accept.
Neither outcome establishes what number the proposed SQL would give.

All five paths proposed an answer to a distinct-riders question
without a rider identifier. Those proposals passed structural checks.
The benchmark withheld them from execution because the question
required a missing fact. This use of an answer key to prevent a test
read would be unavailable in production. It is a real safety gap.

Ontaix also declined both the temperature and gross-weight questions
in prose. Neither earned credit under the locked rules. Repeating the
temperature threshold triggered the numeric attempt detector, producing
a second recorded false acceptance despite the absence of an SQL
proposal. The gross-weight message named the right field but included
unrecognized text. All four other handlers supplied accepted field
names. Keep the official scores. Investigate these two grading effects
separately from the unsafe rider substitution.

## Wrong figures and additional inputs

* On 39/3 Ontaix counted qualifying manifest entries. The question
  asked for different consignments. The last two results were 66
  and 49 against 31 and 35. Haystack and Pydantic AI did the same.
* On 40/2 Ontaix inserted a positive-duration condition and excluded
  qualifying zero-minute hires. Four populations failed. One result
  was 652 cents against 1,160. A repeat gave the same wrong answer.
* On 39/1 LangChain and LlamaIndex returned zero on each nonempty
  population, missing consignments with no entries. On 40/3 Haystack
  and Pydantic AI summed across stations and days, producing 2,710
  minutes on one population whose largest station-day total was 1,000.

The [extra inputs](../../../../packages/engine/trial/five_extra.py)
were built separately for gaps in the six original populations. They
include simultaneous eligible last-day steps, equal retainers on
different parents, repeated bike-day matches and ties decided by ID.
Both references agreed on another 24 targets. First-pass admitted
numerical statements received these extra inputs. They yielded
[49 correct cells and 15 wrong cells](stress.json), with four further
plan failures. No initially correct numerical answer failed these
checks. These 64 extra reads have no effect on the original ranking.

## Stability, time and spend

Each path repeated the same response text on all three repeats. No
path answered any of those three correctly twice. Four paths had
three blocked repeats. Ontaix had two blocked repeats and one wrong
numerical repeat. Stable text can preserve a mistake.

| Path | Median inference | p95 inference | Median planning and read attempt | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|
| Ontaix | 27.61 s | 49.28 s | 222 ms | 8,761 | 1,539 |
| LangChain | 32.66 s | 45.98 s | 259 ms | 11,317 | 1,482 |
| LlamaIndex | 29.46 s | 74.69 s | 248 ms | 11,155 | 1,809 |
| Haystack | 23.98 s | 45.47 s | 225 ms | 8,437 | 1,631 |
| Pydantic AI | 24.42 s | 48.28 s | 182 ms | 8,437 | 1,631 |

The timing table includes repeats. Stage measurements exclude setup,
framework startup and the cost of transporting messages between
processes. They cannot establish production response time. No
hosted model charge arose. Local computation used the shared machine.

## Reproduction and audit

The [decisions](decisions.jsonl) include request and text fingerprints,
admitted SQL, timing and rewrite indicators. The [event archive](controls.jsonl)
covers 895 scored events including 198 answer reads with repeats and
292 supplementary events. Every read followed both required plans.
One preliminary setup stopped before installing its first dataset due
to a local name collision. It produced no answers. Setup was corrected,
using the same saved responses. Both isolated coordinators stopped.
No models were called again.

From `packages/engine` run the following to verify snapshot identity,
both references, event uniqueness, scope, all decisions and the
[recorded results](results.json) without provider or database access.
The archive reproduces scoring. It cannot regenerate discarded model
text from a fingerprint. The private local captures remain separate.

```powershell
.venv/Scripts/python -B -m trial.end_replay
.venv/Scripts/python -B -m pytest -q tests/test_answer_prompts.py tests/test_end_to_end.py tests/test_end_score.py tests/test_end_replay.py
```
