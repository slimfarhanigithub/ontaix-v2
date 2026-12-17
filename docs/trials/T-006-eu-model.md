# Trial T-006: The Model for the EU Data Zone

Question (trial T-006): which deployment that guarantees the EU data zone passes the capture and digest evaluations with no regression against the model of v1? The answer decides the model used for client content, or, if none passes, the owner's choice of another route (A-026).

Every figure below was measured on 2026-12-17 by the v1 evaluation harness (`apps/api/evals`) and is read from the JSON records in `docs/trials/T-006-results/` (decision D-093), except the lines marked **recorded**, which are read from v1's stored records in `docs/v1/evals/results/2026-09-30/` and were not run again.

## Answer

`gpt-6-sol` (version 2026-09-22), DataZoneStandard in France Central, at reasoning effort `none`, passes the capture evaluations with no regression against the model of v1:

- Typed text and speech: v1's live model, Claude Sonnet 5 at `none`, was run again on the same day, same cases, same prompts and same code. `gpt-6-sol` is equal or better on every total, and the paired comparison shows no loss (details below).
- Documents: `gpt-6-sol` was run today on every document gold set. v1's document model, Claude Fable 5.1 at `low`, was not run again (see Limits); against its recorded results on the one document it was measured on, `gpt-6-sol` scores inside the run-to-run spread of both models.
- Knowledge digest: the digest gold set does not exist yet (wave 2). **Not run.** T-006 closes for capture; the digest half is run when the set exists, against the same deployment.

No owner choice under A-026 is needed for capture: a deployment in the EU data zone passes.

## Setup

| Item | Value |
|---|---|
| Date | 2026-12-17 |
| Code | `main` at `f14a6bd` plus the harness changes of this branch (`backend-knowledge/t-006-eu-model`): the bake-off turns the dev identity header on for its in-process API, and `candidates.yaml` carries list and retail prices |
| Candidate, EU data zone | `gpt-6-sol`, model version 2026-09-22, deployment type DataZoneStandard, capacity 3,000, on `ais-ontaix-dev-frc-02a13` (France Central), provider `azure_foundry` |
| Model of v1, live profile (typed text, speech) | `claude-sonnet-5`, model version 2, GlobalStandard, capacity 50, on `ais-ontaix-dev-sdc-02a13` (Sweden Central), provider `anthropic_foundry`, effort `none`, as v1 decision 124 (amended) sets it |
| Model of v1, deep profile (documents) | `claude-fable-5-1`, model version 1, GlobalStandard, same resource, effort `low` |
| Authentication | Entra ID through the signed-in Azure CLI (`DefaultAzureCredential`); no key. Both resources answered; no data-plane role was missing |
| Harness | `teach_bakeoff`, its scoring and its paired comparison, unchanged; the API's own timeouts (15 s, 45 s for speech) |
| Prompts | The same for both models; none is model-specific |
| Prices (EUR per million input / output tokens) | `gpt-6-sol` Data Zone 2.19 / 10.94 (Azure Retail Prices API, 2026-12-17); Claude Sonnet 5 1.82 / 9.12 and Claude Fable 5.1 9.12 / 45.58 (Anthropic list prices of 2026-11-03 at 0.9115 EUR per USD) |

Deployments, versions, SKUs and capacities were read with `az cognitiveservices account deployment list` on 2026-12-17.

## Pass Rule

Set before any result was read. On each gold set, the EU candidate passes when the harness's paired comparison (concept F1 against groundable concepts, each case's mean over repeats) shows no significant loss against the model of v1 (the 95% confidence interval of EU minus v1 is not wholly below zero and the sign test is not significant at 0.05), and its totals of matched concepts, parent at depth, relations, invented and missed labels and errors are not worse beyond v1's recorded run-to-run noise (about 2 concepts on the speech sets, 4 to 8 invented labels on one document).

## Typed Text And Speech

Run: `uv run python -m evals.teach_bakeoff --budget-eur 40 --stage finals --finals claude-sonnet-5@none,gpt-6-sol@none --repeats 2 --origins dataset --concurrency 4 --out ../../docs/trials/T-006-results/capture-dataset.json`, from `apps/api`, started 2026-12-17 17:00 UTC. 101 cases of `evals/cases/` (47 typed, 54 speech recordings sent sentence by sentence), 2 repeats each. Totals below are the harness's per-case scores summed over both repeats; LEARN and TEST follow `app/ai/examples/split.json`. TEST is the held-out set; LEARN was used to tune the prompts in v1, on both models.

| Split | Suite | Model | Expected | Matched | Parent at depth | Verb | Relations | Invented | Missed | Mean F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| TEST | speech | v1: claude-sonnet-5@none | 290 | 255 | 230 | 235 | 29/32 | 10 | 35 | 0.910 |
| TEST | speech | EU: gpt-6-sol@none | 290 | 284 | 284 | 278 | 30/32 | 10 | 6 | 0.925 |
| TEST | typed | v1: claude-sonnet-5@none | 128 | 128 | 126 | 128 | 12/12 | 0 | 0 | 1.000 |
| TEST | typed | EU: gpt-6-sol@none | 128 | 128 | 126 | 128 | 12/12 | 0 | 0 | 1.000 |
| LEARN | speech | v1: claude-sonnet-5@none | 446 | 360 | 334 | 353 | 42/46 | 2 | 86 | 0.937 |
| LEARN | speech | EU: gpt-6-sol@none | 446 | 430 | 400 | 413 | 41/46 | 0 | 16 | 0.958 |
| LEARN | typed | v1: claude-sonnet-5@none | 198 | 164 | 164 | 164 | 2/32 | 0 | 34 | 0.917 |
| LEARN | typed | EU: gpt-6-sol@none | 198 | 188 | 188 | 188 | 32/32 | 0 | 10 | 0.979 |

Paired comparison, concept F1 against groundable concepts, EU minus v1 (positive favours the EU deployment):

| Split | Suite | Cases | Mean difference | 95% CI | Wins / ties / losses | Sign test p |
|---|---|---|---|---|---|---|
| TEST | speech | 25 | +0.015 | -0.102 to +0.132 | 8 / 15 / 2 | 0.109 |
| TEST | typed | 23 | +0.000 | +0.000 to +0.000 | 0 / 23 / 0 | 1.000 |
| LEARN | speech | 29 | +0.021 | -0.070 to +0.112 | 6 / 20 / 3 | 0.508 |
| LEARN | typed | 24 | +0.062 | -0.060 to +0.185 | 2 / 21 / 1 | 1.000 |
| All | both | 101 | +0.025 | -0.024 to +0.073 | 16 / 79 / 6 | 0.052 |

The last row is the harness's own "Finals Against The Baseline" table (`capture-dataset.md`), sign reversed; the split rows apply the harness's `evals.composite.paired` to each split. The speech TEST set has 25 cases here against 21 in v1's report of 2026-09-30, because four TEST recordings were added in v1 after that report.

Failures, both repeats: Claude Sonnet 5 returned output the pipeline refused as invalid on 13 of 362 model parses, and the deployment refused 10 calls with 429 (retried by the harness); `gpt-6-sol` timed out on 5 of 362 parses (the API's 15 s or 45 s limit; the grammar took over, as in the product) and had no invalid output. Claude's missed labels and relations on LEARN typed text come mostly from those refused parses.

Result: **pass**. No loss on any set; the EU deployment is ahead on speech and on LEARN typed text, equal on TEST typed text.

## Documents

Run: `uv run python -m evals.teach_bakeoff --budget-eur 15 --stage finals --finals gpt-6-sol@none --repeats 1 --origins documents,benchmarks --document-modes whole --concurrency 4 --out ../../docs/trials/T-006-results/documents-whole-gpt.json`, from `apps/api`, started 2026-12-17 22:26 UTC. Whole-document mode, the product's document path; one repeat.

`gpt-6-sol@none`, today:

| Set | Case runs | Scored | Expected | Matched | Parent at depth | Invented | Missed | Mean F1 |
|---|---|---|---|---|---|---|---|---|
| Business documents, TEST | 10 | 10 | 715 | 690 | 592 | 80 | 25 | 0.948 |
| Business documents, LEARN | 9 | 8 | 818 | 741 | 620 | 82 | 77 | 0.899 |
| Ontology benchmarks, all seven | 7 | 7 | 173 | 68 | 3 | 564 | 105 | 0.225 |

The unscored case is `hospital_eastmere.pdf`, a scanned PDF: no OCR deployment exists, so the harness records it as an error for any model. The benchmarks score low for the reason v1 recorded: their gold is a short flat class list and the specification prose names hundreds of things the gold does not hold.

Against the model of v1, on the one document v1 measured its deep model on (`structure_ostrava_mutual_claims`, LEARN, 74 expected concepts):

| Model | Run | Matched | Parent at depth | Invented | Missed | F1 | Source |
|---|---|---|---|---|---|---|---|
| v1: claude-fable-5-1@low | `whole-base`, 2026-09-30 | 69 | 69 | 3 | 5 | 0.945 | **recorded** |
| v1: claude-fable-5-1@low | `whole-after`, 2026-09-30 | 73 | 73 | 11 | 1 | 0.924 | **recorded** |
| EU: gpt-6-sol@none | five runs, 2026-09-30 (`whole-base`, `whole-after`, `whole-final-gpt1` to `3`) | 69 to 72 | 61 to 72 | 4 to 11 | 2 to 5 | 0.910 to 0.953 | **recorded** |
| EU: gpt-6-sol@none | today | 71 | 71 | 8 | 3 | 0.928 | measured |

Today's F1 of 0.928 lies between the two recorded Fable runs (0.924 and 0.945) and inside the range of the five recorded `gpt-6-sol` runs. Result: **no regression found**, within the limits below.

## Limits

- The document baseline is **recorded, not rerun**: the v1 deep model's results of 2026-09-30 on one LEARN document, from the code of that date. The Claude deployments have a capacity of 50, and the rerun of v1's live model alone took 5 hours 25 minutes; the orchestrator stopped a document rerun of Claude Fable 5.1. So the document comparison rests on one document and two Fable runs. It cannot show a difference smaller than the run-to-run spread (about 0.03 F1 on that document), and it does not cover the other 17 business documents, on which v1's deep model has no record.
- One repeat on documents; two on typed text and speech.
- No document was read sentence by sentence: whole-document mode is the product's document path, and v1 recorded sentence mode as far worse for every model.
- No audio: speech cases are transcripts sent sentence by sentence, as the harness supports. Speech recognition itself is trial T-003.
- The knowledge digest gold set does not exist yet; the digest half of the trial is not run.
- Wall-clock times per document are not model latency: whole-document jobs run one at a time in the harness while four cases wait, so only call latency is reported.

## Cost And Latency

| Run | Model | Model calls | Call p50 | Call p90 | EUR |
|---|---|---|---|---|---|
| Typed text, both repeats | claude-sonnet-5@none | 118 | 3.0 s | 4.8 s | 1.04 |
| Typed text, both repeats | gpt-6-sol@none | 118 | 1.8 s | 2.9 s | 2.47 |
| Speech, both repeats | claude-sonnet-5@none | 254 | 3.3 s | 7.4 s | 2.55 |
| Speech, both repeats | gpt-6-sol@none | 244 | 2.0 s | 4.2 s | 5.36 |
| Business documents, whole | gpt-6-sol@none | 78 | 7.4 s | 14.0 s | 2.37 |
| Benchmarks, whole | gpt-6-sol@none | 106 | 4.3 s | 7.7 s | 2.48 |

Latency is the provider call as the harness's recording client measured it, successful calls only. `gpt-6-sol` answers about 40% faster per call than Claude Sonnet 5 and costs about twice as much per case at these prices. The harness's composite score, which weights cost and latency at 20%, ranks Claude Sonnet 5 slightly ahead (0.900 against 0.885) for that reason alone; its quality blocks favour `gpt-6-sol` (precision 0.988 against 0.978, recall 0.936 against 0.772). The trial question is quality with no regression, so the composite does not decide it.

Spend of the trial: EUR 16.50 (two smoke runs 0.23, typed text and speech 11.42, documents 4.85), against a budget of about EUR 150. Each run's estimate was printed before it ran (`estimate` in each JSON record).

## Decision

Client content in the EU data zone is served by `gpt-6-sol` (2026-09-22), DataZoneStandard, France Central, effort `none`, for capture (typed text, speech transcripts and documents). The global deployments of v1 decision 124 stay out of client organizations (D-019). The digest half of T-006 runs on this deployment when the digest gold set exists in wave 2; if it regresses there, the A-026 route opens for the digest only.

## Results Files

`docs/trials/T-006-results/`: `capture-dataset.json` and `.md` (typed text and speech, both models); `documents-whole-gpt.json` and `.md` (documents and benchmarks, `gpt-6-sol`). The recorded v1 baseline is in `docs/v1/evals/results/2026-09-30/` (`whole-base`, `whole-after`, `whole-final-gpt1` to `3`).
