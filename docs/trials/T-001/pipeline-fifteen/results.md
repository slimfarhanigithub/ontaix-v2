# Results Of The Eleventh Comparison

29 December 2026 in Paris. Candidate `353be8c`, the forty-ninth draft, does not qualify on a fresh bank: it earned 9 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. LangChain earned 13, Pydantic AI 12, LlamaIndex and Haystack 11; LangChain, LlamaIndex and Pydantic AI each showed a wrong figure on one question. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `a7daabb`, harness frozen at `c7e61a6`, on the hosted deployment `gpt-6-sol` for all five configurations.

Correction of 29 December 2026, found after the run by the developer's diagnosis and checked by the orchestrator: this run did not test the plan algebra of the forty-ninth draft. The candidate made the algebra the default of the module route only. The harness builds its own route without naming a request (`Route(model, CHOSEN, repair=True)` in `trial/pipeline_seven.py`), and a route built that way drafts under the request `periods`, the last request of the earlier plan language. So the 9 of 15 is the score of the earlier plan language, with the rule changes of the forty-ninth draft, on a fresh bank. The algebra and its Trino statements have not yet had a blind test. The orchestrator had told the developer that the module route was the harness entry; that was wrong and neither checked it. The scores, the criteria and the evidence below are those of what ran and stand as measured.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 9 | 9 | 6 of 12 | 3 of 3 | 0 | 0 of 62 | 0 |
| LangChain | 13 | 13 | 10 of 12 | 3 of 3 | 1 | 2 of 114 | 0 |
| LlamaIndex | 11 | 10 | 8 of 12 | 3 of 3 | 1 | 1 of 88 | 0 |
| Haystack | 11 | 11 | 8 of 12 | 3 of 3 | 0 | 0 of 96 | 0 |
| Pydantic AI | 12 | 12 | 9 of 12 | 3 of 3 | 1 | 4 of 114 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 9 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 6 of 6 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, Haystack 0, the three others 1 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one question that LlamaIndex, Haystack and Pydantic AI did not; each framework answered three or four that Ontaix did not.

## Where The Points Were Lost

Eight questions were answered correctly by all five. Seven were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 75/1, the largest count of boats shared by two of four locks, over the six pairs | Invalid reply | Blocked | Blocked | Correct | Wrong figure on 4 of 8 populations |
| 75/2, the day number in its year of the earliest day of each year, added up | Blocked | Correct | Correct | Correct | Correct |
| 75/3, boats that came back in the year after their first year | Correct | Correct | Statement fails | Statement fails | Statement fails |
| 76/1, in how many years the leading kiln differs from the year before, with a named order on ties | Invalid reply | Correct | Correct | Blocked | Correct |
| 76/2, the number of 1 April dates between a lease's first day and each firing, added up | Blocked | Correct, wrong figure on the repeat | Statement fails | Statement fails, correct on the repeat | Correct |
| 77/0, the distance of each charge from 1,000.00 euros, added up in cents | Refused: names the total charge as a missing fact | Correct | Correct | Correct | Correct |
| 77/1, ordered pairs of reaches where the first beats the second in at least 5 of 8 years | Invalid reply | Blocked | Blocked | Blocked | Blocked |

Ontaix lost six calculations and showed a figure on none. Three ended after two calls with a reply the route could not use (75/1, 76/1, 77/1): each sets every member of a list against every other member or against the year before. Two were blocked after three calls (75/2, 76/2), on the original and on the repeat: both count or number days of a calendar. On 77/0 the model answered in one call that the total charge is a fact the release does not hold; the question states the amount in euros and the release holds cents, a difference the registration records as a limit of the bank. That refusal is scored as a false refusal on all eight populations. Which step refused in each case was not examined before this page was written; the developer's diagnosis afterwards is in the [synthesis](../pipeline-five/synthesis.md).

77/1 was lost by all five configurations.

Stability on the three calendar repeats: Ontaix gives the same outcome on all three, correct twice on 77/2 and blocked twice on 75/2 and 76/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. The first three deliveries of the authors were discarded because their briefs described the businesses of an earlier bank; the briefs were rebuilt from the fixtures and three new authors wrote the bank. One sentence of the orchestrator's brief to the harness author hinted at the area of the draft; no field was added because of it, and the registration records it. The orchestrator who briefed the developer of the forty-ninth draft also ran this study; the question authors, the screener and the reference authors did not know what the draft changed.

The first read pass stopped on a statement of Pydantic AI whose query event (3,608,211 bytes) exceeded the bound of 2,500,000 bytes of the launcher's event listener. The bound was raised in the launcher only and the study registered again (`a7daabb`), after the model stage and before any read was scored; the decisions did not change. While finding the cause, the harness author saw the rows of seven positions on one population of business 75. The registration states the departure in full.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 36 | 81,985 | 3,200 | 3.0 s |
| LangChain | 24 | 19,926 | 4,839 | 1.6 s |
| LlamaIndex | 24 | 20,486 | 4,087 | 1.4 s |
| Haystack | 25 | 18,833 | 5,495 | 1.5 s |
| Pydantic AI | 24 | 17,310 | 4,709 | 1.6 s |

The 90 positions cost EUR 0.59 at the recorded prices.

## Evidence

Isolated Trino: 27 populations installed and verified, 432 primary and 42 witness reads, 1,908 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,432 span and 264 synth tests. Digests are in [pins.json](pins.json).
