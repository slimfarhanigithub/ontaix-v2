# Preparing one verified catalog for a synthetic batch

20 December 2026, Paris. US-141, T-001. [Paired study](README.md).

**Median preparation for 20 questions fell from 12.671 s to 2.288 s**
across eight paired local runs. This includes a check of the underlying
view before every question and at the end. The faster path works only
on the four sealed synthetic populations in this study. Ordinary Ask
continues to read fresh profiles. A live release would need a reliable
source revision and authorization check before reuse could be considered.

## What changed

The [earlier reference run](../native-repeat/README.md) issued 570
profile and metadata reads for 15 questions. This experiment measured
a smaller, separate workload. It used the same [repair and inspection
questions](definitions.md) with all definitions and the Tag binding.
The trial reader supplied examples of frequent values for shops,
districts, costs and fees. The model received no source rows, key values,
ticket or tag values, or reference answers.

[ProfileBatch](../../../../packages/engine/trial/frozen_profiles.py)
checks the full release, the read identity and a fingerprint of a
literal Trino view before each question. It checks the rendered catalog
and typed release too. The fresh path rebuilds both for every question.
The batch path keeps the first validated pair in memory for that series
alone. Native checks proposed SQL against the release. Only an eligible
single aggregate proceeds to planning. The batch shares no model answer,
SQL result or plan. It runs serially and closes on verification failures,
exceptions or exit. A rejected proposal does not close the batch.

Trino [views](https://trino.io/docs/current/sql/create-view.html)
re-evaluate their stored query. An unchanged view definition could conceal
changes in a table underneath. Here the views contain only typed literals
and run with invoker rights. We checked every generated row in order and
verified column types in an isolated loopback Trino 484 with no mounts.
On each domain we switched two labels between rows. The number of rows,
label frequencies and rendered prompt stayed identical. Both view changes
stopped the next question before inference. Restoring the original data
did not revive either closed batch. New batches captured fresh profiles.
These checks do not provide transactional isolation against concurrent writers.

## Local preparation without model calls

Each run processed all 20 questions. Two populations per domain ran in
both directions with fresh and reused preparation. Fresh ran first in
forward order and second in reverse order. There were 320 preparations.
All 160 pairs had identical rendered catalog hashes and typed releases.
Times include series initialization, first capture and closing verification.
Population setup, model requests and SQL answer execution are excluded.

| Population | Fresh median /20 | Batch median /20 | Pairs |
|---|---:|---:|---:|
| Repairs, seeds 17011 and 18233 | 13.577 s | 2.401 s | 4 |
| Inspections, seeds 24371 and 25579 | 11.519 s | 2.236 s | 4 |
| All series | 12.671 s | 2.288 s | 8 |

Each fresh series performed 60 reads for catalog metadata, profile counts
and frequent values. The batch performed three. Each series also performed
21 view checks. Including one [validation](https://trino.io/docs/current/sql/explain.html)
per read, actual total statements fell from **162 to 48**.
Even excluding all view checks from the fresh side, its profile work
alone took a median 10.856 s. The full batch took 1.993–2.554 s and
was faster in every pair. No throughput or multi-source speedup was measured.

## Live drafting with matching inputs

The same approved EU deployment and model handled 160 serial calls.
Every question rotated the starting path across fresh native, LangChain
Classic, batch native and LlamaIndex. The [original protocol](README.md#protocol)
sets the framework versions, response rules and token rates. We used one
attempt with up to 1,200 output tokens. Both native paths received byte-identical
system and user prompts on all 40 pairs. Both frameworks saw the same
profile-enriched catalog, question and definitions through their own templates.

Across 40 questions per native path, median time to a draft or refusal fell
from **1,644.4 ms to 1,126.4 ms**. The batch path was faster on 39 pairs.
The 95th percentiles were 2,050.2 and 1,578.8 ms, using nearest rank.
These figures include each question's view check, preparation, model call
and native validation, excluding series initialization, closing checks and
the independent execution. Fresh native requested 27 draft plans and batch
native 24. Frameworks were supplied the context directly, so the table
compares only HTTP time across all four paths. Latency is local to this run.

| Set | Path | Exact /16 | Wrong | Declined | Blocked | Named gaps /4 | Median HTTP ms | Estimated EUR /20 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Repairs | Native fresh | 11 | 0 | 4 | 1 | 4 | 984.5 | 0.040538 |
| Repairs | Native batch | 10 | 0 | 4 | 2 | 4 | 1,062.5 | 0.040778 |
| Repairs | LangChain | 13 | 0 | 0 | 3 | 4 | 1,031.5 | 0.034970 |
| Repairs | LlamaIndex | 15 | 0 | 1 | 0 | 0 | 1,156.5 | 0.040385 |
| Inspections | Native fresh | 14 | 2 | 0 | 0 | 4 | 1,047 | 0.043981 |
| Inspections | Native batch | 12 | 2 | 2 | 0 | 4 | 945.5 | 0.042100 |
| Inspections | LangChain | 14 | 2 | 0 | 0 | 4 | 953.5 | 0.034935 |
| Inspections | LlamaIndex | 14 | 2 | 0 | 0 | 4 | 906.5 | 0.036598 |

Each numeric answer had to match all three standard populations. We then
checked the same statements against three separate boundary populations
per domain. All 19 undefined values and 13 zeros that reached execution
matched their references. No question changed its verdict in this second
check. All 111 eligible drafts passed independent release, physical table
and Trino plan checks before 666 reads. This is a repeat on familiar
questions. All 160 HTTP responses succeeded. Combined usage was 98,336
input tokens and 9,065 output tokens with none cached. The incremental
rate estimate was EUR 0.314285, excluding infrastructure and earlier work.

## Where the answers broke

- Repeated native calls changed response type on five of 40 pairs with
  identical prompts. Batch answered repair A01 while fresh declined.
  Fresh answered A02 and A11 while batch rejected A02 and declined A11.
  Only fresh answered inspection A02 and A03. In three of those refusals
  the model asked for definitions it had received. The numerical scores
  differed by three overall. This single repetition cannot attribute the
  difference to profile reuse. LangChain repeated question text before SQL
  on repair A01, A07 and A16. The shared validator rejected all three.
- The four LlamaIndex repair gaps scored zero under the original extraction
  rule. R01 named the technician in an apparent refusal but missed strict
  extraction. R02 and R03 returned only `Not run.` R04 proposed filtering
  the ticket for “Zenith” to answer a question about appliance brand. This
  SQL passes the release check but invents a relationship between ticket
  and brand. **The benchmark's known-gap list prevented the read.** This
  is not evidence that a production semantic check would have caught it.
  No unsupported proposal was executed.
- Every path gave wrong inspection counts on A07 and A11. A pattern
  ending in `$` classified a lone line feed as blank. The same issue
  appeared on the later [ticket substitutions](definitions.md#what-the-boundary-checks-caught).
  Six accepted repair drafts matched only 24 of 36 extra checks. Fresh
  native A11 matched 4/6, LangChain 12/18 and LlamaIndex 8/12. Batch
  native declined all three affected questions. A refused answer
  supplies no evidence of correct character handling.
- The late inspection replay logged repeated garbage collection and
  slower statement completions on the 3 GiB checker. The timing comparisons
  above preceded that replay. We have no causal diagnosis or sustained
  load result. A separate fresh instance verified the packaged setup and
  all 80 reverse-order preparations, 24 reads per series. Those four
  unpaired batches were slower at 2.782–4.135 s. They had no fresh-profile
  comparator and are excluded from the eight pairs above.

## How to verify

[Recorded measurements](profiles.json) include the 16 timing series,
exact native system text, rendered contexts, message digests, parsed
proposals, usage and checker observations. From `packages/engine` run
`python -m trial.profile_comparison` and
`python -m pytest tests/test_frozen_profiles.py tests/test_profile_comparison.py`.
The [offline checker](../../../../packages/engine/trial/profile_comparison.py)
reconstructs the native messages, verifies series membership, timing and
read counts, checks scope and recomputes labels from reference generator
values. These checks cannot reproduce a live model call, prove provider
billing or establish a live isolation boundary.

To repeat a preparation pass on a disposable Trino 484, use only a
loopback instance with an empty `memory.ops` schema. The helper
`trial.frozen_profiles.view_body(name, seed)` returns a literal SELECT
for the four populations above. Validate that SELECT before creating the
corresponding invoker-rights view under `memory.ops`, using `repairs`
or `inspections` as its name. Compare every row ordered by the first
column against the generator before the run. The helper
`trial.frozen_profiles.measure(name, seed, port, reuse=True, reverse=False)`
runs a single 20-question preparation pass without connecting to a provider.
Changing either boolean selects the comparator or order. It refuses to use
an unfamiliar view or catalog fingerprint. The source digests are specific
to the observed rendering on this version.

## Research and limits

Sources checked 20 December 2026. [Databricks Genie evaluation](https://docs.databricks.com/gcp/en/genie-agents/monitor)
uses question benchmarks and can include a reference SQL answer and grading
guidance. We used the independently checked Python values and a separate
named-gap rule. Genie was not tested. Trino documents
[view execution](https://trino.io/docs/current/sql/create-view.html)
and [statement validation](https://trino.io/docs/current/sql/explain.html).
The local verification applies only to literal data in this closed setup.
It does not establish a safe cache lifetime for an application or change
the T-001 discovery, federation, load or confinement verdicts.
