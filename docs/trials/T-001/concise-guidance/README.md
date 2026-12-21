# Shorter shared drafting guidance

21 December 2026 in Paris. The largest request template in the
[contributor exercise](../contributors/README.md) was 8,484 bytes
against the trial check of 8,500. The optional
[draft_concise_report](../../../../packages/engine/ontaix_engine/analytics/concise_draft.py)
reduced the largest template to **7,382 bytes** on the same questions.
All 102 requests were shorter, including the nine stability repeats.
No provider or source calls were made.

## What changed

We shortened the shared calculation instructions and combined rules
for grouping, exact percentages and structured plans. One-table
releases get the rolling-window instructions. Related releases get
the parent-winner instructions. Both retain ratios of totals and
the minimum contributor plan. The native wrapper checks the entire
expected system instruction before replacing the optional section.
An unexpected instruction stops the draft. It never searches the
question, glossary or catalog for text to replace.

The [request checks](../../../../packages/engine/trial/concise_preflight.py)
compare the full serialized request before and after the single
guidance substitution. The question, glossary, catalog, native
safety instructions, framework template and output format are preserved.
The original comparison adapter remains available with its default
settings. Its previous replay still matches the pinned summary.

## Measured sizes

These are bytes of the locally serialized templates, including JSON
escaping. The [results](results.json) record counts, sizes and digests.
Each path received the same 34 opportunities.

| Path | Full guidance | Shorter guidance | Bytes removed |
| --- | ---: | ---: | ---: |
| Native | 260,046 | 220,738 | 39,308 |
| LangChain | 241,006 | 201,698 | 39,308 |
| LlamaIndex | 239,408 | 200,100 | 39,308 |
| **Total** | **740,460** | **622,536** | **117,924** |

The 15.93% reduction does not measure token savings, model response
time, cost or accuracy. The four earlier domains also passed a
separate request-only check. We regenerated all 258 scheduled templates
there, with a maximum size of 7,213 bytes. The earlier grades were
unchanged.

## Response checks

Each installed handler received the same 142 scripted outcomes,
including the contributor plan. The three paths matched on the
recorded decision, final SQL and missing terms. Each had 66 valid
statements, three clean refusals, 52 blocked proposals and 21 invalid
responses. Scripted inputs test whether a plan can be expressed and
handled. They provide no estimate of whether a model will choose it.

The other 96 responses were reconstructed from the retained proposals
and refusals in the [adapter exercise](../candidate-adapter/README.md).
The trace digest covering the original 414 controls still matched.
The additional 108 contributor messages brought this run to **522**.
The installed peer handlers ran with fixed replies and a local
recorder. No external dispatch, row read or charge occurred.

The [last blind study](../integer-holdout/README.md) remains tied at
25/27. The guide could change model choices, including for questions
it previously answered correctly. Any adoption requires a funded,
matched study and fresh confirmation. The ordinary Ask path is unchanged.

Run from packages/engine. The last two commands require the installed
comparison libraries.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_concise_draft.py tests/test_candidate_adapter.py tests/test_contributors.py
.venv/Scripts/python -B -m trial.candidate_preflight
.venv/Scripts/python -B -m trial.concise_preflight
```
