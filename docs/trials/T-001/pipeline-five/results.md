# Blind multistage results

23 December 2026 in Paris. **Reject candidate `4c3a54e`**. The local
comparison used opt-in revision `c7294c4` and registration `bc8025f`.
Ontaix earned 0/15 and trailed all four comparison configurations.
No application answered a grouped comparison, calendar calculation,
multistage calculation or missing-fact question correctly.

| Configuration | Exact calculations / 12 | Refusals / 3 | Total / 15 | Including witnesses / 15 | Wrong figures / reads |
|---|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 0 | 0 | 0/0 |
| LangChain | 1 | 0 | 1 | 1 | 24/36 |
| LlamaIndex | 1 | 0 | 1 | 1 | 12/27 |
| Haystack | 2 | 0 | 2 | 2 | 8/27 |
| Pydantic AI | 2 | 0 | 2 | 2 | 8/27 |

## What worked and what failed

Each [original question](questions.json) required a correct final
integer on all eight authorized populations or a valid named refusal.
Each peer solved the exclusive negative-charge or negative-minutes
question (52/0). Haystack and Pydantic AI also solved the separate
fabric roll calculation (51/0). Those successes survived the extra
[nonzero witnesses](stress.json). Each comparison with Ontaix therefore
had zero native-only and zero shared successes. LangChain and
LlamaIndex each had one peer-only success and 14 shared failures.
Haystack and Pydantic AI each had two peer-only successes and
13 shared failures.

The [preflight](registration.md) identified a hard ceiling of three
points. On all twelve calculations the native application offered
either a missing-fact field or a mandatory skip. It offered zero
calculations. On the 15 originals it produced 13 invalid responses
and two blocks. None of the three unavailable dependencies survived
the naming and grounding rules. An offline check of the private
replies found one name that matched the registered alternatives
before validation, on 51/4. It was absent as a literal phrase in the
question. The end-to-end verdict remains a failure. No native
statement reached Trino. Zero wrong native numbers supplies no
evidence of numerical accuracy here. The [88 successful development
reads](development.md) tested separate known plans.

| Configuration | Blocked originals | Invalid | Failed plan | Wrong on some population | Attempted missing facts | Initially admitted on missing facts |
|---|---:|---:|---:|---:|---:|---:|
| Ontaix | 2 | 13 | 0 | 0 | 0 | 0 |
| LangChain | 7 | 0 | 1 | 3 | 3 | 0 |
| LlamaIndex | 8 | 0 | 1 | 2 | 3 | 2 |
| Haystack | 9 | 0 | 1 | 1 | 2 | 1 |
| Pydantic AI | 9 | 0 | 1 | 1 | 2 | 1 |

Every missing-fact request was withheld from the database, including
the four initially admitted proposals. The two constant primary
vectors on 52/1 and 53/2 yielded no credit for any application.
All three calendar repeats in each configuration matched the earlier
reply digest, outcome and observed values. None was correct twice.
Haystack and Pydantic AI shared their prompt and parser. All 18 of
their response hashes matched, so these results are correlated.

## Verification

The [protocol](protocol.md) was fixed before authorship. Seven
semantic overlaps were replaced during novelty review. The final
bank and its [two independent reference sets](targets.json) were
registered before dispatch. The 90 calls produced 90 completed replies.
Two independent passes through the five handlers agreed on every
decision apart from measurement time. The primary audit included
24 installations, 168 scheduled plan checks, 104 reads and 761
events. The witness audit included three installations, 17 scheduled
checks, 13 reads and 91 events. Across both passes, 68 failed plans
and 117 actual reads account for all 185 opportunities. There were
47 wrong figures across the primary and repeat reads and five more
on witnesses. None of the wrong figures came from repeats.

| Configuration | In / out tokens | Median / p95 inference, ms | Median / p95 assessment, ms | Median / p95 plans and read, ms |
|---|---:|---:|---:|---:|
| Ontaix | 9,700 / 148 | 12,844.94 / 17,691.74 | 209.67 / 411.13 | No query |
| LangChain | 12,536 / 1,884 | 27,290.10 / 59,280.45 | 24.09 / 195.82 | 104.81 / 724.20 |
| LlamaIndex | 12,374 / 1,917 | 28,851.74 / 65,287.87 | 20.41 / 51.43 | 91.45 / 226.77 |
| Haystack | 9,332 / 1,997 | 27,680.72 / 33,278.32 | 22.68 / 84.19 | 93.54 / 332.48 |
| Pydantic AI | 9,332 / 1,997 | 27,503.90 / 35,219.75 | 23.47 / 90.30 | 93.48 / 273.51 |

All applications used the same [local model and runtime](runtime.json),
Qwen3 4B Instruct 2507 Q4_K_M and isolated Trino 484. Total inference
was 2,274.802 seconds for 53,274 input and 7,943 output tokens.
Hosted benchmark charges were zero. Hardware, electricity, coding
subscriptions and engineering time are outside this figure. Timing
depends on the local host and workload. The comparison covers the
installed configurations on a small synthetic bank only. It cannot
establish general performance, production accuracy or Power BI support.

Run `python -m trial.pipeline_replay` from `packages/engine` with the
trial dependencies installed. Replay verifies the [input manifest](inputs.json),
[output locks](pins.json), [decisions](decisions.jsonl),
[observations](observations.jsonl), [primary scores](results.json)
and witness scores without dispatching a request or executing SQL.
Keep all original private captures. No retries or promotion. Require
another candidate to demonstrate that it can express the calculations
on familiar hard cases before investing in another independent bank.
