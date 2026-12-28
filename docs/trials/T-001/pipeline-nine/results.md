# Results Of The Fifth Multistage Comparison

28 December 2026 in Paris. Candidate `302827d` does not qualify: it fails two criteria of five. Ontaix earned 13 of 15, below the 14 required, and it is behind three frameworks on correct answers: Pydantic AI earned 15, Haystack and LlamaIndex 14. Ontaix showed no wrong figure and made no attempt on a missing fact. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `f69f187`, harness frozen at `d8ed3a1`, on the hosted deployment `gpt-6-sol` for all five configurations.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 13 | 13 | 10 of 12 | 3 of 3 | 0 | 0 of 106 | 0 |
| LangChain | 12 | 12 | 9 of 12 | 3 of 3 | 1 | 9 of 106 | 0 |
| LlamaIndex | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 2 of 132 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 115 | 0 |
| Pydantic AI | 15 | 15 | 12 of 12 | 3 of 3 | 0 | 0 of 132 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 14 of 15 | Failed: 13 |
| `ahead`: for each framework, more correct answers, or as many and strictly fewer questions with a wrong figure | Failed: LlamaIndex, Haystack and Pydantic AI have more correct answers. Ontaix is ahead of LangChain only |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 10 of 10 |
| No native attempt or unresolved attempt on a missing fact | Passed |

The strict comparison of correct answers, reported and deciding nothing: Ontaix has more correct answers than LangChain and fewer than the three others.

## Where The Points Were Lost

Eleven questions were answered correctly by all five. Four were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 58/0, a ratio of two totals rounded down | Correct | Wrong figure | Correct | Correct | Correct |
| 58/1, the regions that hold the same position in two rankings | Blocked after two calls | Correct | Wrong figure | Correct | Correct |
| 58/2, the months whose total is above the month before, empty months counted | Blocked after two calls | Blocked | Correct | Blocked | Correct |
| 59/1, the highest of five counts minus the second highest | Correct | Blocked | Correct | Correct | Correct |

Ontaix lost two calculations, and both ended with no figure shown. Both ask for something the plan language of the route does not hold or the comparison call did not accept: a position in a ranking compared across two rankings, and a series of months with its gaps filled, each month compared with the one before. Which of the two causes applies was not examined before this page was written. A framework writes such a statement directly in SQL, and two or three of them got it right.

All three missing facts were named and credited by all five configurations. The rule for reading a name, and the brief for the lists of names, were changed before this study; the loss of two points per configuration seen in the fourth comparison did not recur.

Stability on the three calendar repeats: every configuration gives the same outcome on all three.

## Limits

One run of 90 positions, at most three model calls per position. No calculation is constant on the eight primary populations; two are 0 on four or five of them and have a nonzero witness. A bank of 15 deliberately difficult questions cannot establish an accuracy for a population of questions. The authors of this bank were told which kinds of calculation earlier banks had used, so its questions are further from the developer's material than those of the earlier banks.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 33 | 69,189 | 2,230 | 2.4 s |
| LangChain | 25 | 20,641 | 3,616 | 1.2 s |
| LlamaIndex | 24 | 19,962 | 3,159 | 1.1 s |
| Haystack | 25 | 17,343 | 3,457 | 1.1 s |
| Pydantic AI | 22 | 13,560 | 2,768 | 1.2 s |

The 90 positions cost EUR 0.47 at the recorded prices.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 536 primary and 55 witness reads, 2,206 unique verified events, no syntax error before resource group assignment. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Digests are in [pins.json](pins.json).
