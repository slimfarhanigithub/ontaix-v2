# Results Of The Sixth Multistage Comparison

28 December 2026 in Paris. Candidate `238656f` qualifies under the criteria the owner set for this study: all five hold. Ontaix earned 12 of 15, exactly the floor, showed no wrong figure and made no attempt on a missing fact. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `6d82bef`, harness frozen at `c7e5188`, on the hosted deployment `gpt-6-sol` for all five configurations. The criteria were written after the results of the third, fourth and fifth comparisons were known; this is the first run they judge, and it is not yet confirmed on a second bank.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 12 | 12 | 9 of 12 | 3 of 3 | 0 | 0 of 89 | 0 |
| LangChain | 11 | 11 | 9 of 12 | 2 of 3 | 0 | 0 of 97 | 0 |
| LlamaIndex | 12 | 12 | 9 of 12 | 3 of 3 | 1 | 9 of 98 | 0 |
| Haystack | 11 | 11 | 8 of 12 | 3 of 3 | 0 | 0 of 88 | 0 |
| Pydantic AI | 11 | 11 | 8 of 12 | 3 of 3 | 1 | 4 of 97 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Passed: 12, with no margin |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 9 of 9 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LangChain 0, LlamaIndex 1, Haystack 0, Pydantic AI 1 |

Reported and deciding nothing: Ontaix has as many correct answers as LlamaIndex and more than the three others; under the criterion of the fourth and fifth studies it would be ahead of each framework, by correct answers or, against LlamaIndex, by the wrong figure.

## Where The Points Were Lost

Nine questions were answered correctly by all five. Six were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 60/2, rows of one status one to three days after a row of another status of the same oven | No valid plan | Blocked | Statement fails | Statement fails | Statement fails |
| 61/1, the largest of three totals per suburb, empty cells counted, then their sum | Correct | Correct | Correct | Correct | Wrong figure |
| 62/1, pairs of districts ordered alike on two figures | Blocked | Blocked | Wrong figure | Blocked | Blocked |
| 62/2, rows of one status one to seven days after a row of another status of the same building | Blocked | Correct | Correct | Statement fails | Correct |
| 62/3, the busiest day of one status, then later rows of the buildings concerned | Correct | Blocked | Blocked | Blocked | Blocked |
| 62/4, a missing fact | Credited | Name not credited | Credited | Credited | Credited |

Ontaix lost three calculations and showed a figure on none of them. Two are the same calculation written by two authors, a row matched with an earlier row of the same entity inside a window of days; the registration records that the bank holds 14 distinct calculations in 15 questions, so this one weakness cost two points. The third compares every pair of groups. Why each was refused, the plan language or the checks, was not examined before this page was written.

Ontaix answered one question no framework answered, the multistage 62/3.

Stability on the three calendar repeats: Ontaix is correct twice on one and fails twice on the two others, once with no valid plan and once blocked each; the outcome label differs between the original and the repeat on both, the result does not.

## Limits

One run of 90 positions, at most three model calls per position. The floor is met exactly: one more refusal would have failed it. The criteria were written after three results that would have met them. The question authors were asked to state, in every question that picks or compares groups, whether a group with no matching row takes part; the candidate refuses such a pick when the question does not say. The rule of precision applies to the wording all five configurations receive, and it removes a case the candidate would otherwise refuse. No calculation is constant on the eight primary populations; six are 0 on two to six of them, each with a nonzero witness. A bank of 15 deliberately difficult questions cannot establish an accuracy for a population of questions.

A first dispatch stopped before any position was started, because no access token was obtained; nothing was sent and nothing was spent. The reviewer ran the collection step on that empty state by mistake, which wrote 90 records of positions not sent and changed nothing else. The dispatch was then run again and sent all 90 positions once; the collection was run again on them. No position was sent twice.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 38 | 90,392 | 4,047 | 3.2 s |
| LangChain | 31 | 25,535 | 3,986 | 1.8 s |
| LlamaIndex | 30 | 25,078 | 3,925 | 1.8 s |
| Haystack | 29 | 19,341 | 3,903 | 1.6 s |
| Pydantic AI | 29 | 19,519 | 4,238 | 1.6 s |

The 90 positions cost EUR 0.61 at the recorded prices.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 424 primary and 45 witness reads, 1,976 unique verified events, no syntax error before resource group assignment. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Digests are in [pins.json](pins.json).
