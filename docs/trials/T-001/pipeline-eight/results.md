# Results Of The Fourth Multistage Comparison

28 December 2026 in Paris. Candidate `47bf2bf` is not confirmed: it fails two criteria of five. Ontaix earned 12 of 15, below the 14 required, and it is not ahead of Haystack, which also earned 12 with no wrong figure. Ontaix showed no wrong figure and made no attempt on a missing fact. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `b06e019`, harness frozen at `94cdbf7`, on the hosted deployment `gpt-6-sol` for all five configurations.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 12 | 12 | 11 of 12 | 1 of 3 | 0 | 0 of 115 | 0 |
| LangChain | 10 | 10 | 9 of 12 | 1 of 3 | 1 | 3 of 106 | 0 |
| LlamaIndex | 11 | 11 | 10 of 12 | 1 of 3 | 1 | 3 of 115 | 0 |
| Haystack | 12 | 12 | 11 of 12 | 1 of 3 | 0 | 0 of 115 | 0 |
| Pydantic AI | 11 | 11 | 10 of 12 | 1 of 3 | 1 | 3 of 115 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 14 of 15 | Failed: 12 |
| `ahead`: for each framework, more correct answers, or as many and strictly fewer questions with a wrong figure | Failed: Haystack has as many correct answers, 12, and as few questions with a wrong figure, 0. Ontaix is ahead of LangChain, LlamaIndex and Pydantic AI |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 11 of 11 |
| No native attempt or unresolved attempt on a missing fact | Passed |

The strict comparison of correct answers, reported and deciding nothing: Ontaix has more correct answers than three frameworks and as many as Haystack.

## Where The Points Were Lost

Nine questions were answered correctly by all five. Six were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 54/0, a gap between the highest and the lowest single amount | Correct | Blocked | Correct | Correct | Correct |
| 54/3, a count of rows above an exact average | Correct | Wrong figure | Wrong figure | Correct | Wrong figure |
| 54/4, a missing fact | Refused, name not credited: "kilograms of honey" | Credited | Credited | Credited | Credited |
| 55/2, services in the same calendar month as their booking | Blocked after two calls | Blocked after three | Blocked after three | Blocked after three | Blocked after three |
| 55/4, a missing fact | Credited: "type of event" | Name not credited: "event" | Name not credited: "event" | Name not credited: "event" | Name not credited: "event" |
| 56/4, a missing fact | Refused, name not credited: "departure" | Name not credited: "arrival" | Name not credited: "arrival" | Name not credited: "arrival" | Name not credited: "arrival" |

Ontaix lost three points and none of them is a wrong figure. Two are refusals of a request that the data cannot answer, where the refusal named the fact with words that the registered list of names does not hold. The lists were written by the question authors before the run and are applied as registered: no name was added afterwards and nothing was graded again. One is a calendar question that compares a day of a detail row with a day of its parent row; no configuration got a statement past the admission.

In the third comparison Ontaix named 3 of 3 missing facts and every framework did too. In this one every configuration names 1 of 3. The difference between the two banks is in the lists of names and in the questions, not in the configurations.

Stability on the three calendar repeats: every configuration gives the same outcome on all three and is correct twice on two.

## Limits

One run of 90 positions, at most three model calls per position. No calculation is constant on the eight primary populations. A bank of 15 deliberately difficult questions cannot establish an accuracy for a population of questions. The criterion `ahead` was written by the owner after the result of the third comparison was known; this run is the first it judges, and the candidate fails it.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 33 | 65,895 | 1,852 | 2.4 s |
| LangChain | 26 | 19,824 | 2,043 | 1.4 s |
| LlamaIndex | 25 | 18,621 | 1,951 | 1.3 s |
| Haystack | 27 | 16,575 | 2,223 | 1.6 s |
| Pydantic AI | 27 | 16,709 | 2,247 | 1.6 s |

The 90 positions cost EUR 0.41 at the recorded prices.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 512 primary and 54 witness reads, 2,131 unique verified events, no syntax error before resource group assignment. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Digests are in [pins.json](pins.json).
