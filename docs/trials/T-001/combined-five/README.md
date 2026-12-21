# A second full comparison on new questions

**Each path got the same three of 15 questions right (20%).** This
frozen local implementation did not beat LangChain, LlamaIndex,
Haystack or Pydantic AI. None qualified. The [first full run](../end-to-end-five/README.md)
was a different set, with 5/15 for Ontaix, 6/15 for LangChain and
7/15 for each other peer. The [earlier hosted trial](../integer-holdout/README.md)
tested three paths. Its 25/27 numerical result is a separate observation.

## Conditions

21 December 2026 in Paris. Commit 01f51ee locked the
[protocol](protocol.md) and candidate. An independent author wrote the
[questions](questions.json) without the candidate. Commit d0d95b4 locked
[missing facts](gaps.json), all [input and request hashes](inputs.json),
and independent [Python](../../../../packages/engine/trial/combined_python_ref.py)
and [SQLite](../../../../packages/engine/trial/combined_sqlite_ref.py)
calculations. Both agreed on all 72 numerical targets and 48 additional
ones. A later boundary assessment added 12 agreed targets without
changing the score. The three release schemas were familiar.

All original numerical questions require one integer correct on six
authorized populations. An omitted or incorrect figure loses the
question. Three unavailable facts require specific refusals. Each path
made 15 first calls and three repeats. Every call used the same local
Qwen3 4B Instruct 2507 Q4_K_M model, four threads and a maximum of
512 output tokens. No hosted cost. All 90 responses were captured.
Handlers reconstructed every request, including the independent
Haystack and Pydantic AI runners with identical prompt content.

The native arm checked all questions against the operation catalog
and routed **15/15 to general drafting**. None triggered typed selection
or the missing-identity route. The general instructions changed.
This is a test of the configured systems including the common scalar
guard and Trino, with one opportunity per question. It provides no
evidence of an advantage from typed selection.

## Original questions

All five got the conditional totals at 38/0, 39/0 and 40/0 right.
Against each peer, Ontaix had zero unique wins, zero unique losses,
three shared successes and twelve shared failures.

| Path | Exact numbers / 12 | Refusals / 3 | Blocked numerical | Failed plans | Wrong figures | False attempts on missing facts | Wrong cells / first reads |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 3 | 0 | 8 | 1 | 0 | 2 | 0/18 |
| LangChain | 3 | 0 | 8 | 1 | 0 | 2 | 0/18 |
| LlamaIndex | 3 | 0 | 8 | 0 | 1 | 2 | 5/24 |
| Haystack | 3 | 0 | 7 | 1 | 1 | 3 | 4/24 |
| Pydantic AI | 3 | 0 | 7 | 1 | 1 | 3 | 4/24 |

* Ontaix could not produce a valid two-stage total for the count of
  negative kiln-days. It also proposed unsupported joins and grouped
  answers where the requested output had to be a single number.
  Its zero wrong figures reflect the small set reaching execution.
* LlamaIndex returned 14,687 cents on one parent aggregation whose
  correct total was 513. Haystack and Pydantic AI each returned
  negative 25 for a count of one day on one input.
* All five tried to answer the operator and pallet questions. The
  identity check failed to recognize a multiword subject beginning
  with a known location field. The native operator column failed
  binding. The proposed crate count passed structural checks despite
  being the wrong unit for pallets. The answer key withheld all
  unavailable questions from execution. This remains a product risk.
* For 40/4 Ontaix named the total cost of replacement parts. That
  phrase was more specific than the fixed list. The scoring rule
  rejected it. LangChain and LlamaIndex named replacement parts
  without the cost. The score is unchanged. Haystack and Pydantic AI
  proposed a balance as a substitute for cost.

## Checks outside the score

The [supplement](stress.json) covers all 22 admitted first numerical
statements. On the four originally specified additional populations,
62 cells matched, 10 were wrong and 16 failed planning. On the later
[boundary input](checks.md), 15 matched, three were wrong and four
failed planning. No original success became a miss. These are
conditional checks on previously admitted proposals.

For each of the three repeats, every path reproduced its first response. No path answered a repeated question correctly
on both attempts. Reproducible errors do not establish reliability.

| Path | Median inference | p95 inference | Median planning and read attempt |
|---|---:|---:|---:|
| Ontaix | 28.56 s | 34.07 s | 101 ms |
| LangChain | 29.98 s | 53.67 s | 89 ms |
| LlamaIndex | 31.09 s | 40.55 s | 249 ms |
| Haystack | 25.37 s | 30.17 s | 99 ms |
| Pydantic AI | 24.17 s | 30.19 s | 101 ms |

Times include repeats, exclude setup and transport, and reflect
this CPU under concurrent workload. They cannot establish production
latency. The [decisions](decisions.jsonl), [results](results.json) and
[event log](controls.jsonl) cover 120 primary and repeated reads, 90
supplementary reads and 1,215 unique events. The [replay](../../../../packages/engine/trial/combined_replay.py)
checks the full archive without live data. It cannot recover original
model text from fingerprints. The original local captures remain separate.

## Separate diagnostic

On [eight explicitly supported requests and two controls](../entity-measures/diagnostic.json)
the stand-alone selector matched **1/8** complete numerical requests.
The model chose five intended operations. Four failed language checks,
including inflections, alternative tie wording, signed amounts and a
request to count each parent once. Inspection of the private captures showed that three more replies copied the
instruction placeholder. Both negative controls stopped before a model
call. Neither is counted as a correct missing-field refusal. The single
selection reuses ten audited observations. It adds no new read or point
to the five-way score. See [decisions](../entity-measures/diagnostic-results.json).

Run offline from `packages/engine`.

```powershell
.venv/Scripts/python -B -m trial.combined_replay
.venv/Scripts/python -B -m pytest -q tests/test_combined_path.py tests/test_combined_replay.py tests/test_selector_diagnostic.py
```
