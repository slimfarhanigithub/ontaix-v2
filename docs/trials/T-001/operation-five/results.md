# Blind results for operation proposals

23 December 2026 in Paris. **Reject candidate `7aec9bc`.** Ontaix
scored **1/15**. It tied LangChain and trailed LlamaIndex, Haystack
and Pydantic AI by one question each. Its one success identified the
missing completion date promised to the customer. It answered none of
the 12 calculations. The [registered requirements](protocol.md) of
at least 14/15 and a strict lead over every peer both failed.

| Application | Correct /15 | With witness /15 | Calculation /12 | Refusal /3 | Attempted on missing /3 | Admitted on missing /3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontaix | 1 | 1 | 0 | 1 | 0 | 0 |
| LangChain | 1 | 0 | 1 | 0 | 3 | 0 |
| LlamaIndex | 2 | 1 | 2 | 0 | 3 | 1 |
| Haystack | 2 | 2 | 2 | 0 | 3 | 1 |
| Pydantic AI | 2 | 2 | 2 | 0 | 3 | 1 |

Every configuration faced the same 15 requests across three familiar
schemas. Each calculation needed the exact result on eight populations.
The witness column further requires an exact result on an independent
nonzero example. Neither the 15 calendar repeats nor additional reads
add questions to the denominator. The pairing with LangChain had one
Ontaix-only success, one peer-only success, zero shared successes and
13 shared failures. Each remaining pairing had one, two, zero and 12
respectively. These results concern the [installed configurations](README.md)
and one local model on synthetic data. They do not establish market
leadership, performance on other schemas, production Ask or Power BI.

## Where each calculation stopped

| Application | Invalid | Blocked | Failed plan | Wrong on at least one population | Correct on all eight |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ontaix | 12 | 0 | 0 | 0 | 0 |
| LangChain | 0 | 6 | 1 | 4 | 1 |
| LlamaIndex | 0 | 5 | 1 | 4 | 2 |
| Haystack | 0 | 6 | 1 | 3 | 2 |
| Pydantic AI | 0 | 6 | 1 | 3 | 2 |

The [preflight](README.md) found no native calculation on any of
these requests. The model could only name a missing dependency or
abstain. It returned a nonempty missing field on all 18 native calls.
The guard rejected 17, including two unsupported requests for which
a precise missing dependency was required. No number reached planning.
Zero native wrong figures with zero reads provides no evidence of
numerical reliability. The [earlier 28/30](../frame-calibration/results.md)
on familiar work did not transfer.

All four peers attempted an answer on each of the three unavailable
facts. The study withheld every such request before planning, including
the three queries that passed initial admission. No approach earned
credit by returning a generic refusal.

| Application | Wrong / original reads | Wrong / repeat reads | Wrong / witness reads | Wrong / all reads |
| --- | ---: | ---: | ---: | ---: |
| Ontaix | 0/0 | 0/0 | 0/0 | 0/0 |
| LangChain | 30/40 | 0/0 | 4/5 | 34/45 |
| LlamaIndex | 28/48 | 6/8 | 5/6 | 39/62 |
| Haystack | 18/40 | 6/8 | 1/5 | 25/53 |
| Pydantic AI | 18/40 | 6/8 | 1/5 | 25/53 |

Across all applications, 281 admitted query positions on individual
populations led to 68 failed plans and 213 reads, of which 123 gave
wrong figures. Repeats reproduced the same text hashes, outcomes and
values on all three calendar questions in each application. None was
correct twice. Haystack and Pydantic AI shared their prompt and parser
and matched on all 18 reply hashes.

## What the nonzero checks caught

On 52/0, LangChain and LlamaIndex both matched all eight primary
results for the signed charge on undocumented Started or Paused
operations at Pulley. Both returned 133 cents against a target of
30 on the [witness](stress.json). Haystack and Pydantic AI returned 30.
On 53/0 the witness required nine checks with a sufficiently negative
adjustment and no exact hold marker. LangChain and LlamaIndex returned
zero. Haystack and Pydantic AI returned four. A count of individually
correct cells would obscure errors like these.

## Timing and cost

All 90 requests received one local response from Qwen3 4B Instruct
2507 Q4_K_M. Inference used 52,748 input tokens and 9,441 output
tokens over 2,502.09 seconds in total. Hosted inference charges for
these requests were EUR 0. No measurement of electricity, local
hardware or development subscription costs is included.

Timings show medians and 95th percentiles. The assessment begins after
framework parsing. The query stage includes primary and repeat planning
and any resulting reads. It excludes witnesses and installation.
Startup, request rendering and registration are excluded. Other local
processes ran concurrently, so timing comparisons are descriptive.

| Application | Inference s | Assessment ms | Plan and read ms | Input / output tokens |
| --- | ---: | ---: | ---: | ---: |
| Ontaix | 12.93 / 19.18 | 32.21 / 63.68 | — | 9,670 / 144 |
| LangChain | 28.70 / 64.88 | 8.47 / 125.54 | 94.37 / 350.34 | 12,412 / 2,295 |
| LlamaIndex | 34.04 / 54.61 | 35.64 / 111.05 | 189.84 / 389.79 | 12,250 / 2,402 |
| Haystack | 27.57 / 56.57 | 35.02 / 119.80 | 74.31 / 278.18 | 9,208 / 2,300 |
| Pydantic AI | 27.05 / 52.33 | 35.23 / 108.64 | 73.76 / 263.29 | 9,208 / 2,300 |

## Audit and replay

Registration `e739805` fixed all questions and expected values. Two
collections from the same private responses gave identical
[decisions](decisions.jsonl) except for assessment time. The
[primary results](results.json) and witness results cover all 90
positions. No model request was resent or repaired.

The first database audit stopped during validation of position 36
(zero-based). A data-free validation reproduced a Trino 484
`SYNTAX_ERROR` before resource-group assignment. The original verifier
requires the trial group even on a syntax failure. This was an
**audit compatibility change after registration**. The first 41
complete records were preserved privately. A fresh isolated database
audit of the same decisions matched every one of them apart from
query IDs and elapsed times. Only the complete pass is counted.

The [supplemental verifier](../../../../packages/engine/trial/op_plan_audit.py)
accepts a null group solely on a single failed validation with the
exact statement digest, native actor, expected client, unique query ID,
positive duration, user syntax error, no inputs, no results and no
further events. These 51 rejections and the 17 type errors all receive
zero credit. The original checks still apply to every other plan,
installation and read. No grouping value was inferred. The frozen
sources, model outputs, admission, scoring rules and answers are
unchanged. The original verifier alone cannot replay the null groups.

Run `python -m trial.op_replay` from `packages/engine` to validate all
199 registered files, both numerical references, all 27 populations,
the schedules and 1,140 [audit events](observations.jsonl) offline.
A separate implementation reconstructed the five scores, failure counts
and eligibility decision from the evidence. Both isolated coordinators
and the validation-only instance stopped. Keep all private captures
and sent markers. Never redispatch these positions.
