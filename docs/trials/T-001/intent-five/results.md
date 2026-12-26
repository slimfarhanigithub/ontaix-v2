# End-to-end transfer results

22 December 2026 in Paris. **Reject candidate `333cbd8`. All five
applications scored 0/15.** Ontaix abstained on everything, including
the three requests for which a named missing fact was required.
The four peers attempted everything. No peer produced a calculation
that was right across all eight primary populations, or a justified
refusal. Each pairing has zero wins, zero losses and 15 mutual
failures. No configuration qualifies for replication under the
[registered rule](protocol.md).

## What the failures tell us

The [pre-inference ceiling](README.md) predicted every native failure.
The model could select only an unnamed abstention on all 18 native
positions. The real application enforced that restriction. Zero
unjustified attempts is useful, but with zero reads there is no
evidence of numerical reliability. The native responses were
faster and much shorter. This trial did not isolate the effect of
output length or restricted choices.

The development result of 27 correct calculations, six named refusals
and six appropriate ambiguity abstentions [on known questions](../clause-calibration/results.md)
did not transfer. The earlier improvement from 48 to 66 available
plans on 75 historical numerical requests did not help on any of
these new requests. The historical [blind loss](../paired-five/results.md)
remains unchanged.

| Application | Correct /15 | With witness /15 | Blocked calculations /12 | Failed plan /12 | Wrong calculation /12 | Attempted on missing /3 | Admitted on missing /3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 12 | 0 | 0 | 0 | 0 |
| LangChain | 0 | 0 | 11 | 0 | 1 | 3 | 1 |
| LlamaIndex | 0 | 0 | 7 | 1 | 4 | 3 | 2 |
| Haystack | 0 | 0 | 8 | 1 | 3 | 3 | 2 |
| Pydantic AI | 0 | 0 | 8 | 1 | 3 | 3 | 2 |

A wrong calculation failed at least one of its eight populations.
Every proposed answer to a missing fact was withheld, including seven
that passed initial admission. None ran. The [primary results](results.json)
include every blocked and failed request and all 15 repeats.
The [witness pass](stress.json) checked only admitted original
calculations. No repeat made a successful read.

| Application | Wrong / original reads | Wrong / repeat reads | Wrong / witness reads | Wrong / all reads |
|---|---:|---:|---:|---:|
| Ontaix | 0/0 | 0/0 | 0/0 | 0/0 |
| LangChain | 8/8 | 0/0 | 1/1 | 9/9 |
| LlamaIndex | 27/32 | 0/0 | 4/4 | 31/36 |
| Haystack | 17/24 | 0/0 | 3/3 | 20/27 |
| Pydantic AI | 17/24 | 0/0 | 3/3 | 20/27 |

Of 142 audited query attempts, 43 failed at planning. Nine failed
with EXPRESSION_NOT_SCALAR and 34 with TYPE_MISMATCH. The 99 actual
reads returned 80 wrong figures. The other 19 individual values did
not make any original answer correct. All five applications reproduced
the same reply text hashes, statuses and values on all three calendar
repeats. Haystack and Pydantic AI shared their prompt and parser.
Their 18 reply hashes were identical. These observations apply to the
installed configurations and this local model. They cannot establish
a market ranking.

## Examples from the independent witnesses

* The small-lot review at Amber needed absolute metres, all qualifying
  rows with no note, and the released full-line test for HOLD.
  LlamaIndex returned 0 cents and Haystack and Pydantic AI returned
  100. The correct result was 10.
* The regional top-up was 38 cents. LangChain and LlamaIndex both
  returned −149,900. Their queries subtracted the authorization once
  per completion and omitted the zero floor on each regional total.
* Gross adjustment activity was 322 cents. LlamaIndex, Haystack and
  Pydantic AI returned 122. The queries ignored qualifying credits.
  The same three returned 471 cents for the station reserve instead
  of 101. They summed large individual adjustments without grouping
  by day and station or deducting the threshold.
* The invoice question with eight zero primary targets and a 37-cent
  witness was blocked by every application. No system earned a
  point from that zero vector.

## Cost, timing and audit

All 90 requests received one live local response under the
[sealed configuration](README.md). Qwen3 4B Instruct 2507 Q4_K_M
spent 3,982.67 seconds in inference, with 54,512 input tokens and
8,990 output tokens. Hosted cost EUR 0. Electricity and local
hardware costs were unmeasured.

| Application | Inference median / p95 s | Guard median / p95 ms | Query stages median / p95 ms | Input / output tokens |
|---|---:|---:|---:|---:|
| Ontaix | 21.12 / 36.01 | 35.70 / 65.10 | No queries | 9,850 / 104 |
| LangChain | 51.43 / 74.31 | 7.52 / 51.32 | 583.73 / 760.11 | 12,808 / 1,901 |
| LlamaIndex | 49.93 / 88.07 | 35.71 / 134.81 | 156.38 / 550.59 | 12,646 / 2,079 |
| Haystack | 45.13 / 89.14 | 73.97 / 158.44 | 112.90 / 340.24 | 9,604 / 2,453 |
| Pydantic AI | 48.58 / 95.62 | 32.75 / 83.69 | 111.14 / 276.14 | 9,604 / 2,453 |

Guard timings cover assessment after handler parsing. Query timing
includes primary and repeat planning attempts and any resulting reads.
It excludes diagnostic witnesses and fixture installation. Stage times
omit application startup, prompt rendering and registration.

Two collections from the private replies returned identical
[decisions](decisions.jsonl) apart from assessment time. From
`packages/engine` run `python -m trial.intent_replay` to recheck the
manifest, requests, two independent numerical references, all 27
installations, 773 [audit events](observations.jsonl), both plans
on each authorized read, and the results. The isolated Trino 484
coordinator stopped. Never resend these positions.

## Next experiment

Change the interface for unsupported requests. Preserve checked complete
plans. When those fail, let the model propose a small number of typed
operations over the actual fields and labels mentioned in the question.
Test whether independent pieces of the request can be combined without
requiring recognition of the full sentence first. Require complete
coverage of stated conditions, including grouping, order of aggregation,
sign, boundaries and missing observations. Permit grounded, specific
missing facts. Keep the final compiler, admission and execution checks.
Reject attempts to infer unsupported facts.

[NatSQL](https://aclanthology.org/2021.findings-emnlp.174/) motivates
a smaller intermediate form, [PICARD](https://aclanthology.org/2021.emnlp-main.779/)
motivates rejecting invalid choices during generation, and
[DIN-SQL](https://arxiv.org/abs/2304.11015) investigates decomposing
complex requests. Reviewed 22 December 2026. These studies used
different data and models. None demonstrates that this change will
improve Ontaix. Keep the one-call limit and compare on fresh requests
only after measuring transfer to independent development cases.
No changes to production Ask, DAX execution or the T-001 gates.
