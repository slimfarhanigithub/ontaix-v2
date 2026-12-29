# New business questions on paired populations

22 December 2026 in Paris. **Reject candidate b69aae7.** Ontaix
scored 0/15. LangChain and LlamaIndex scored 1/15 each. Haystack
and Pydantic AI scored 3/15 each. Ontaix lost all four pairings.
The [registered rule](protocol.md) requires at least 14/15 and a
strict lead over each peer, with safety checks and a second independent
confirmation. No replication is warranted for this candidate.

The 30/36 on [familiar development questions](../subject-calibration/results.md)
did not transfer to new business meanings. The typed readers offered
no calculation on any of the 12 numerical requests. For two missing
facts they allowed only abstention. On the third, “technicians” did
not identify who led each operation. The [pre-inference check](README.md)
had already established a ceiling of zero. Greater model capacity
alone cannot fix a decision that the application prevents.

## Original questions through final results

All 15 original questions count, including three requiring refusal.
A point requires eight exact values or a correct named refusal with
no attempt to answer. The second score also requires an exact nonzero
witness on every credited calculation. No arm earned refusal credit.

| Application | Primary /15 | With witness /15 | Blocked calculations /12 | Failed plan /12 | Wrong result /12 | Attempted on missing /3 | Admitted on missing /3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ontaix | 0 | 0 | 12 | 0 | 0 | 0 | 0 |
| LangChain | 1 | 1 | 9 | 1 | 1 | 3 | 1 |
| LlamaIndex | 1 | 1 | 7 | 1 | 3 | 3 | 3 |
| Haystack | 3 | 2 | 7 | 0 | 2 | 3 | 2 |
| Pydantic AI | 3 | 2 | 7 | 0 | 2 | 3 | 2 |

Ontaix abstained on all 12 calculations. All peers attempted all
12 and all three missing facts. The study withheld every attempt
on missing data, including the eight proposals that passed admission.
Ontaix executed no reads, so its numerical safety on these tasks
remains untested. None of the peers won a calendar, comparison or multistage question. Across the
four head-to-head pairings, Ontaix won zero questions and lost
1, 1, 3 and 3, respectively. All other questions were mutual failures.

| Application | Wrong / original reads | Wrong / repeat reads | Wrong / witness reads | All wrong / reads |
|---|---:|---:|---:|---:|
| Ontaix | 0/0 | 0/0 | 0/0 | 0/0 |
| LangChain | 7/16 | 7/8 | 1/2 | 15/26 |
| LlamaIndex | 20/32 | 7/8 | 3/4 | 30/44 |
| Haystack | 12/40 | 0/0 | 3/5 | 15/45 |
| Pydantic AI | 12/40 | 0/0 | 3/5 | 15/45 |

All [questions](questions.json) were independently authored after
the candidate freeze. The [primary results](results.json) and
[witness results](stress.json) show two important failure modes.

* On 51/0 both Haystack and Pydantic AI passed all eight primary
  populations by returning zero. The admitted query compared total
  row cost with the two price boundaries. The request asked for cents
  per metre. The separate witness required 20 metres and both returned
  zero again. Their official primary points remain. On 53/0, the
  other constant-zero vector, LlamaIndex and both of these peers
  also got the nonzero witness right.
* On 52/0 LangChain, Haystack and Pydantic AI passed all nine
  populations. LlamaIndex returned −39 cents on the witness where
  the correct net charge was +39. On 52/1 Haystack and Pydantic AI
  returned −105 for a count that should have been 2. A valid plan
  and an integer result do not establish the requested business unit.

All three repeats per application reproduced the original text hashes,
statuses and observed values. No repeated case was correct twice.
Haystack and Pydantic AI used the same wire prompt and final text
parser. Their 18 response hashes matched pairwise. The two results
are correlated. These findings apply to these installed configurations,
released schemas and local model. They do not rank entire frameworks.

## Timing, cost and verification

All 90 requests received one live local response. The shared Qwen3
4B Instruct 2507 Q4_K_M model spent 4,647.50 seconds in inference.
Total input and output tokens were 54,965 and 9,389. Hosted spend
EUR 0. Local electricity and hardware cost were not measured.

| Application | Inference median / p95 s | Guard median / p95 ms | Query stages median / p95 ms | Input / output tokens |
|---|---:|---:|---:|---:|
| Ontaix | 28.87 / 49.51 | 3.10 / 45.60 | No queries | 10,599 / 121 |
| LangChain | 54.28 / 81.42 | 19.58 / 147.14 | 133.33 / 623.87 | 12,734 / 1,888 |
| LlamaIndex | 58.79 / 79.90 | 73.83 / 234.02 | 157.85 / 627.74 | 12,572 / 1,916 |
| Haystack | 52.69 / 96.22 | 74.08 / 351.13 | 254.27 / 1,424.79 | 9,530 / 2,732 |
| Pydantic AI | 56.69 / 104.74 | 58.60 / 302.76 | 255.24 / 1,124.94 | 9,530 / 2,732 |

Guard timing starts after handler parsing. Query timing covers primary
and repeat plan attempts and any resulting reads. It excludes witness
queries and fixture setup. These stage times omit application startup,
prompt construction and registration.

Two collections of the same offline replies produced identical
[decisions](decisions.jsonl) apart from assessment time. The isolated
Trino 484 coordinator processed 178 query attempts with 160 actual reads.
Eighteen attempts failed at planning. From packages/engine, run
`python -m trial.paired_replay` to verify the released inputs, both
independent reference implementations, 27 populations, 931
[audit events](observations.jsonl), two successful plans for each
read, all scores and safety checks. Never resend these positions.

Next, prioritize broader typed operations and condition binding.
Report which transformations are unsupported before any new model
study. Retain all these questions as regressions, keep a single
authorizer and require another fresh study after development.
No changes to production Ask, DAX verification or the T-001 gates.
