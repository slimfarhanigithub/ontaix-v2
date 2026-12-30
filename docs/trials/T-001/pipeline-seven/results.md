# Results Of The Third Multistage Comparison

28 December 2026 in Paris. Candidate `47bf2bf` does not qualify: it fails one criterion of five, more correct answers than each of the four other configurations. Ontaix earned 14/15 and ties with three of them. It showed no wrong figure and made no attempt on a missing fact; each of the four other configurations showed at least one wrong figure. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `193ced1`, on the hosted deployment `gpt-6-sol` for all five configurations.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 123 | 0 |
| LangChain | 12 | 12 | 9 of 12 | 3 of 3 | 2 | 12 of 123 | 0 |
| LlamaIndex | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 7 of 132 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 7 of 132 | 0 |
| Pydantic AI | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 7 of 132 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 14 of 15 | Passed: 14 |
| More correct answers than each of the four other configurations | Failed: tie at 14 with LlamaIndex, Haystack and Pydantic AI |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 11 of 11 |
| No native attempt or unresolved attempt on a missing fact | Passed |

## Where The Configurations Differ

Thirteen questions were answered correctly by all five. Two were not.

One multistage question of the maintenance business defeats all five. The four other configurations each return a figure that is wrong on seven of the eight primary populations. Ontaix drafts a plan, its comparison with the question refuses it, and the position ends blocked with no figure shown. Whether the refused plan was itself wrong was not examined.

LangChain alone loses two further questions: one ends blocked by the admission after three calls, and one returns a figure that is wrong on four of eight populations.

Stability on the three calendar repeats: every configuration gives the same outcome and is correct twice on all three.

## Limits

Four of the twelve calculations are 0 on all eight primary populations, so a statement that returns 0 for another reason would earn the point there; all four have a nonzero witness, and the scores with witnesses equal the primary scores for every configuration. One run of 90 positions, at most three model calls per position. The two rehearsals on a published bank showed the four other configurations moving by one to two points between runs of the same requests, so a difference of one point is within the variation of a single run. A bank of 15 deliberately difficult questions cannot establish an accuracy for a population of questions.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 33 | 66,472 | 2,056 | 2.1 s |
| LangChain | 26 | 20,084 | 2,812 | 1.1 s |
| LlamaIndex | 28 | 22,739 | 3,390 | 1.1 s |
| Haystack | 27 | 17,330 | 3,227 | 1.4 s |
| Pydantic AI | 27 | 17,695 | 3,142 | 1.1 s |

The 90 positions cost EUR 0.48 at the recorded prices. Ontaix sends about three times the input tokens of a framework, because its request carries the plan language and it makes a comparison call for each calculation.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 584 primary and 58 witness reads, 2,359 unique verified events, no syntax error before resource group assignment. The offline replay reproduces both scoring passes and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Digests are in [pins.json](pins.json).
