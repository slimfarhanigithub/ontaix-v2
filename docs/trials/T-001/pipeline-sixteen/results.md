# Results Of The Twelfth Comparison

30 December 2026 in Paris. Candidate `b2b2dce`, the fiftieth draft, does not qualify on a fresh bank: it earned 9 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. Pydantic AI earned 15, LangChain and Haystack 14, LlamaIndex 13; LlamaIndex showed a wrong figure on one question. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `39c0828`, harness frozen at `f86858d`, on the hosted deployment `gpt-6-sol` for all five configurations.

This is the first blind test of the plan algebra. The registration checks that every native position drafts under the request `algebra`, and the generate step ran that check before it sent anything.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 9 | 9 | 6 of 12 | 3 of 3 | 0 | 0 of 62 | 0 |
| LangChain | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 115 | 0 |
| LlamaIndex | 13 | 13 | 10 of 12 | 3 of 3 | 1 | 9 of 115 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 123 | 0 |
| Pydantic AI | 15 | 15 | 12 of 12 | 3 of 3 | 0 | 0 of 132 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 9 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 6 of 6 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LangChain 0, Haystack 0, Pydantic AI 0, LlamaIndex 1 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one question that LangChain and LlamaIndex did not; each framework answered five or six that Ontaix did not.

## Where The Points Were Lost

Eight questions were answered correctly by all five. Seven were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 78/2, the riders of the last day with a departure in each month, per stop, added up | Blocked, also on the repeat | Correct | Correct | Correct | Correct |
| 78/3, the takings of each leading tramcar at the stops it does not lead | Blocked | Correct | Correct | Correct | Correct |
| 79/2, the largest number of flocks active on one same day | Blocked, also on the repeat | Correct | Wrong figure on 8 of 8 populations, blocked on the repeat | Blocked, correct on the repeat | Correct |
| 79/3, the wool value of the flocks whose grazing amount is at least half of the largest among flocks with an unchecked fleece | Invalid reply | Correct | Correct | Correct | Correct |
| 80/1, the sum of the differences between two rankings of the five branches | Blocked | Correct | Correct | Correct | Correct |
| 80/2, a calendar question, correct for Ontaix on the original and the repeat | Correct | Blocked, also on the repeat | Blocked, correct on the repeat | Correct | Correct |
| 80/3, the Overdue fines of other cards at the branches where the cards with the most Lost loans lost a book | Blocked | Correct | Correct | Correct | Correct |

Ontaix lost six calculations and showed a figure on none.

Four were blocked on the first call (78/2, 78/3, 79/2, 80/3). In each, the model returned a plan that reads as the question asks, and the Trino target refused to write it: the plan joins one step to another step (a semi join, an anti join, a left join or a join to a one-row step), and the compiler found no form of that join that the shared admission screen accepts. The frameworks wrote admitted statements for the same four questions, so such forms exist. On 80/1 the plan starts from the list of branches and joins the totals to it; the comparison call confirmed the plan and the target refused it in the same way. On 79/3 the plan read `grazing_cents`, a column of the flock registrations, from the shearings; the route answered "a bad column name" without naming the column or the table, and the second reply made the same mistake.

So five of the six losses are plans the compiler could not write for Trino within the read policy, and one is feedback that did not tell the model what to correct. None is a refusal of a missing fact and none is a wrong plan that the checks stopped. The loss is in the compile target, not in the plan language. This reading is the orchestrator's, from the saved requests and replies; the developer's diagnosis follows in the [synthesis](../pipeline-five/synthesis.md).

Stability on the three repeats: Ontaix gives the same outcome on all three, correct twice on 80/2 and blocked twice on 78/2 and 79/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. The orchestrator who briefed the developer of the fiftieth draft also ran this study; the question authors, the screener and the reference authors did not know what the draft changed. Before the freeze, the harness author changed how the harness recompiles a native record so that it reads a plan of the algebra; the check is as strict as before and the registration states it. The Trino reads, the event audit, the replay and the independent verifier met records of the algebra for the first time in this run; all passed.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 30 | 77,057 | 4,805 | 2.9 s |
| LangChain | 27 | 23,604 | 5,503 | 1.6 s |
| LlamaIndex | 28 | 25,240 | 5,435 | 1.7 s |
| Haystack | 28 | 21,391 | 5,452 | 2.1 s |
| Pydantic AI | 28 | 21,434 | 5,510 | 2.2 s |

The 90 positions cost EUR 0.66 at the recorded prices.

## Evidence

Isolated Trino: 27 populations installed and verified, 496 primary and 51 witness reads, 2,074 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,474 span and 264 synth tests. Digests are in [pins.json](pins.json).
