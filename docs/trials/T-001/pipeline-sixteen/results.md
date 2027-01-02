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

The causes below are the developer's diagnosis after the run, from the saved requests and replies; they replace a first reading by the orchestrator that was wrong on three questions.

| Question | Cause |
|---|---|
| 78/2 | The plan is right. The Trino target refused its semi join on three columns (`op:join.semi`) |
| 78/3 | The plan is right. The target refused a semi join to a distinct step and an anti join to a ranked step |
| 80/3 | The target refused the semi join. With that removed, the rule `groups` still refuses the plan: it takes the largest count over the cards that have a matching row |
| 80/1 | The target wrote the plan. The rule `groups` refused it: a ranking over every listed branch |
| 79/2 | The target refused a calendar bound by a one-row step, and a cross on the repeat. The frameworks that answered used another formulation: start and end events with a running sum |
| 79/3 | The plan named a new column `G`, in upper case, which the plan language does not allow. The route answered "a bad column name" without naming it, and the second reply kept the name |

The target refused three right plans because it checked its own statements with a stricter screen than the one the harness applies. The candidate gated with `trial.portable_admission.screen`; the harness screens with `trial.pipeline_seven_admission.screen`, which also admits a match of a column against a step grouped on that column, by a join on the group columns or by EXISTS. The frameworks' admitted statements for 78/3 and 80/3 use exactly such forms. The orchestrator had told the developer to compile within the shared screen and neither checked which module the harness calls. So three losses (78/2, 78/3 and the first refusal of 80/3) come from that fault, two from the rule `groups`, one from a construct with no admitted form, and one from feedback that did not name the fault. None is a refusal of a missing fact.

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
