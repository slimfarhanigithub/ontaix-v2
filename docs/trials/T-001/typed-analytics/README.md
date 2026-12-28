# Does compiling an event selection improve exact answers?

20 December 2026 · T-001 · US-141 · Local Wave 0 experiment

**Yes, under the tested release policy.** The typed compiler path returned
473 exact answers out of 500 (94.6%). Both SQL libraries reached 372
(74.4%) and the native direct drafter reached 318 (63.6%). The typed path
also gave **17 wrong figures** and proposed answers on **two unsupported
requests**. It passed the numerical comparison and failed the zero false
acceptance requirement. Keep the current engine default and the new entry
point opt-in.

A [separate follow-up](#follow-up-on-new-domains) tested an added instruction.
It reached 99/100 and declined all 60 unsupported questions on that set.
No library was retested in the follow-up.

## What was measured

Two separate writers each supplied ten new synthetic business domains.
Each shares a single event table shape, with a unique event ID, a parent,
a date, a status, quantities, cents, a note, an area and a verified flag.
The question writers knew which operations were being tested. The 600
different questions are variations on a smaller set of operations. This is
a targeted generalization test across vocabulary, records and phrasing. It
does not measure unrestricted SQL, arbitrary schema designs, joins across
sources, production access control or the complete app.

The [frozen protocol](protocol.md) assigned one first call per integration
per question, rotating the order. The same 500 supported requests and 100
missing facts went through four paths. All received identical business
definitions, fields, state mappings and legitimate restrictions. No teaching
examples, answer keys or data rows were sent. The [released inputs](releases.json)
are separate from [author annotations](annotations.json). All paths used
the approved EU model snapshot `gpt-6-sol-2026-09-22` with reasoning set
to none. Concurrent HTTP requests ran in groups of up to eight, with no
automatic retries. The model log preserves request hashes, parsed replies,
timing and usage. Region and transport settings were checked by the runner.

- The native direct drafter used its existing first-attempt prompt. The
  [two library integrations](../../../../packages/engine/trial/meter_peers.py)
  used LangChain Classic 1.1.0 and LlamaIndex Core 0.14.26 SQL-only templates.
- The [typed path](../../../../packages/engine/ontaix_engine/analytics/)
  selected structured operations. Its compiler implements ordering,
  qualifying groups, filtering, rates and thresholds. It has a narrower,
  purpose-built vocabulary. The comparison measures these four integrations
  under Ontaix policy. A library using the same structured compiler could
  behave differently.
- The same validation, one-aggregate check, exact release table restriction,
  Trino validation and distributed plan were required before each read.
  No self-relationship was approved. All unsupported questions were withheld
  using the evaluation labels, even if a path returned SQL or a plan. That
  protects the experiment. It does not show production can detect every gap.

## Primary results

A supported answer needed one exact integer across three independent seeded
populations. A refusal, blocked proposal, unusable reply, wrong number or
invalid result counts as a miss. Correct refusal reasons require the
distinguishing noun in singular or plural form. All paths had zero
malformed result shapes and zero planning failures after admission.

| Path | Exact /500 | Wrong number | Blocked | False refusal | Unusable | Named declines /100 | False acceptances |
|---|---:|---:|---:|---:|---:|---:|---:|
| Typed compiler | 473 | 17 | 0 | 2 | 8 | 98 | 2 |
| Native direct | 318 | 7 | 134 | 33 | 8 | 94 | 0 |
| LangChain | 372 | 11 | 117 | 0 | 0 | 88 | 12 |
| LlamaIndex | 372 | 9 | 118 | 1 | 0 | 94 | 5 |

Native direct declined 100 unsupported requests and missed the prescribed
noun on six. LlamaIndex declined 95 and missed one noun. All 473 exact
typed results also matched the independent author's structured meaning,
allowing for the two interchangeable status orders. The two unsupported
typed plans treated an absent appraisal fact and an absent festival entry
as answerable. Both were withheld. Do not equate any high numerical score
with safe deployment.

The typed path led both libraries in all 20 domains. It exceeded 90% in
19 of them. The lowest domain score was 22/25 (88%). The
[per-domain breakdown](results.json) includes all four integrations.

The 95% paired bootstrap intervals resample all 20 domains with replacement
10,000 times as registered. Typed accuracy was 93.0–96.2%. Its gain over
LangChain was 20.2 percentage points (17.4–23.0), over LlamaIndex 20.2
(17.8–22.8) and over native direct 31.0 (27.2–35.0). These intervals reflect
variation among these domains. They cannot correct for shared authors,
templates or a workload designed around the compiler's operations.

### Why the ranking changed

**Coverage drove the lead.** On a post hoc subset of 307 questions where
every path returned a number on all three seeds, typed was exact on 296,
native direct and LangChain on 301 and LlamaIndex on 303. That subset is
selected for successful execution. It does not replace the primary score.

One reason is that a direct SQL drafter often related a table to a grouped
copy of itself. The common validation policy rejected these relationships.
Such SQL might be valid in a less restricted system. Of 369 blocks in the
three direct paths, 361 were solely unapproved self-references. The compiler
uses window operations to retain the correct set of rows without a self-join.
No restriction was relaxed to improve the scores.

| Example family | Questions | Typed | Native direct | LangChain | LlamaIndex |
|---|---:|---:|---:|---:|---:|
| Same-day qualification and all rows in a qualifying entity | 20 | 20 | 0 | 1 | 3 |
| Every row tied on the latest day | 20 | 20 | 0 | 4 | 3 |
| At least two distinct matching days | 20 | 20 | 5 | 5 | 5 |
| Simple filtered totals and distinct counts | 140 | 120 | 124 | 138 | 138 |
| Per-event rates | 40 | 39 | 34 | 40 | 39 |

Every supported label was also compiled directly without asking the model.
On 18,050 synthetic records in 60 populations all 1,500 such calculations
agreed in SQLite with the [independent references](../../../../packages/engine/trial/typed_reference.py).
This checks what the grammar can represent. It is separate from recognizing
what the user meant. Numeric equality alone can miss errors. Two questions
had zero answers on every seed, some reversed tie-breakers or omitted filters
would yield the same values and only one rate case hit an exact half. The
tests separately cover empty denominators. A zero denominator gives a null
unmeasurable result. It never occurred in the scored populations.

### Timing and usage

Times are milliseconds, median / p95. Provider time excludes retrieval,
compilation, planning and execution. SELECT time includes only the individual
admitted read. The query mixes differ. Costs cover all 600 calls per path
at the registered rates, excluding infrastructure. These are estimates.

| Path | HTTP ms | Reads | SELECT ms | Tokens in / out | EUR | EUR per exact answer |
|---|---:|---:|---:|---:|---:|---:|
| Typed compiler | 828 / 1,059 | 1,470 | 38 / 77 | 343,296 / 16,022 | 0.9263 | 0.00196 |
| Native direct | 1,076 / 1,424 | 975 | 32 / 67 | 360,695 / 46,404 | 1.2967 | 0.00408 |
| LangChain | 942 / 1,267 | 1,149 | 32 / 66 | 291,695 / 36,710 | 1.0397 | 0.00279 |
| LlamaIndex | 927 / 1,260 | 1,143 | 32 / 63 | 286,295 / 35,934 | 1.0194 | 0.00274 |

## Follow-up on new domains

Comparing the saved structured selections against the intended operations
accounts for all 17 wrong figures in the primary trial. In 14, the planner
chose a rate instead of counting distinct parents. Eleven of these used a
scale of one and three used 100. In two, it reversed a negative condition
on every event (04-08 and 07-24). In one, it picked the last event and
then tested the filter instead of picking the last qualifying event (10-07).

The first run also accepted two absent filters. A [new protocol](extra-protocol.md) froze
guidance about missing predicates, units, thresholds and negation. A
separate writer supplied four [new domains](extra-releases.json) with 100
answerable questions emphasizing those difficulties and 60 unsupported
ones. Input shape stayed the same. The two typed variants used the same
population and budget per question with alternating order. All 300
reference values agreed on 3,669 new rows. These results remain separate.

| Typed path | Exact /100 | Wrong | False refusals | Unusable on supported | Named declines /60 | False acceptances |
|---|---:|---:|---:|---:|---:|---:|
| Original | 82 | 11 | 3 | 4 | 56 | 3 |
| Additional guidance | 99 | 0 | 1 | 0 | 60 | 0 |

One original unsupported reply was unusable. Guidance gained 17 exact
semantic matches without losing any. Both variants declined 22-12, a
supported rate question. Guidance passed this trial's advancement rule.
The next test should include new authors, multiple related tables and
new ambiguities. A result on 100 supported questions cannot establish the
same accuracy across the full app.

| Typed path | HTTP ms | Reads | SELECT ms | Tokens in / out | EUR |
|---|---:|---:|---:|---:|---:|
| Original | 828 / 1,103 | 279 | 34 / 54 | 91,559 / 3,974 | 0.2438 |
| Additional guidance | 817 / 1,028 | 297 | 33 / 51 | 113,319 / 3,609 | 0.2874 |

## Compiler checks on fresh records

From `packages/engine`, run
`.venv/Scripts/python.exe -B -m trial.typed_boundaries` offline.
The [stress test](../../../../packages/engine/trial/typed_boundaries.py)
generates 480 populations with 18,432 new records. Each of the 600
supported selections was tested on 20 populations under full and reduced
area permissions. The same records stayed in the SQLite source for both
scopes. Only the two independent references used prefiltered rows.

All **21,580 permitted calculations** agreed with both references, including
1,261 undefined rates and 1,582 results above 2^53. The compiler rejected
the other **2,420 requests** for excluded areas before SQL execution.
The records include equal dates, shuffled IDs, empty groups, threshold
boundaries and very large integers. This is a separate SQLite test of
compiled author selections. It adds no questions to the model scores and
cannot establish Trino behavior at those limits.

## Reproduce the evidence

From `packages/engine` with both trial environments installed, run
`.venv/Scripts/python.exe -B -m trial.typed_score` offline. It verifies
all 2,720 prompt digests, receipt pairings, approved bindings, source
records, event identities, reference values and statement hashes, then
prints the [results as JSON](results.json). No model or Trino access is needed for replay. SQLite executes
only reference queries. The [audit code](../../../../packages/engine/trial/typed_audit.py)
does not execute saved proposals.

The isolated Trino 484 coordinator logged 15,472 primary and 1,980 additional
events including 5,313 scored reads. The combined estimated model cost was
EUR 4.8132, below EUR 12. There were no cached input tokens. Prices per
million input, cached input and output tokens were EUR 2.187685, 0.218769
and 10.938426. The trial coordinator was removed.

Ten separate retrieval checks passed in a disposable, network-isolated
PostgreSQL 16 database with pgvector. They exercised exact aliases, word
search, synthetic vector distances, ambiguous matches and isolation across
organization, version and scope. The test transaction rolled back and the
container was removed. These fixtures establish retrieval behavior only.
No measured improvement is attributed to search, embeddings or certified
lookups in either comparison. No original score or production default changed.
