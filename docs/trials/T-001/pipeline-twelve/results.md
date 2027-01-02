# Results Of The Eighth Comparison

28 December 2026 in Paris. Candidate `e309e55`, the forty-fifth draft, qualifies on a fresh bank: all five of the owner's criteria hold. Ontaix earned 13 of 15, showed no wrong figure and made no attempt on a missing fact. LlamaIndex earned 15, Haystack and Pydantic AI 14, LangChain 13. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `2eb805d`, harness frozen at `ee6f85d`, on the hosted deployment `gpt-6-sol` for all five configurations.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 13 | 13 | 10 of 12 | 3 of 3 | 0 | 0 of 96 | 0 |
| LangChain | 13 | 13 | 10 of 12 | 3 of 3 | 0 | 0 of 104 | 0 |
| LlamaIndex | 15 | 15 | 12 of 12 | 3 of 3 | 0 | 0 of 120 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 5 of 120 | 0 |
| Pydantic AI | 14 | 14 | 11 of 12 | 3 of 3 | 1 | 5 of 120 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Passed: 13 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 10 of 10 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LangChain 0, LlamaIndex 0, Haystack 1, Pydantic AI 1 |

Reported and deciding nothing: Ontaix has fewer correct answers than LlamaIndex, Haystack and Pydantic AI, and as many as LangChain. Under the criterion of the fourth and fifth studies, and under the first protocol's, this run would fail.

## Where The Points Were Lost

Ten questions were answered correctly by all five. Five were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 67/2, whole calendar months between a join day and each session, summed | Blocked | Correct | Correct | Correct | Correct |
| 67/3, a running total per membership, then the sessions after the first that reaches the fee | Blocked | Correct | Correct | Correct | Correct |
| 68/0, an average that can be negative, rounded half away from zero | Correct | Correct | Correct | Wrong figure | Wrong figure |
| 68/1, a difference of two totals per zone, then the largest in absolute size | Correct | Blocked | Correct | Correct | Correct |
| 68/2, the days with no row between a first and a last day | Correct | Blocked | Correct | Correct | Correct |

Ontaix lost two calculations and showed a figure on neither. On 67/2 the model refused in its first call, on the original and on the repeat: the plan language has no count of whole months. On 67/3 the route used its three calls and admitted nothing; which step refused was not examined before this page was written. So 67/2 is a gap of the plan language, and for 67/3 it is not known whether a rule, the comparison call or the plan language refused.

Stability on the three calendar repeats: Ontaix gives the same outcome on all three, correct twice on two and refused twice on 67/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules: every question that picks or compares groups says which groups take part, and every rounding of a value that can be negative says how negatives round. That removes cases the candidate would otherwise refuse. 68/0 is such a question: Ontaix answered it and two frameworks showed a wrong figure. Question 66/2 is 0 on all eight primary populations, because the frozen generator produces no day of 2025; only its witness, value 11, separates a right statement from a wrong one. The witness is run for all five configurations. The witness of 68/0, -12.5, does not separate rounding half away from zero from flooring. Two bank questions were replaced before registration: one filtered on the length of a note, a construct the candidate was thought to lack, and one broke the rule of a single changed filter. A bank of 15 deliberately difficult questions cannot establish an accuracy for a population of questions.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 33 | 76,468 | 2,779 | 2.6 s |
| LangChain | 26 | 20,695 | 3,306 | 1.8 s |
| LlamaIndex | 25 | 19,399 | 2,956 | 1.8 s |
| Haystack | 26 | 16,331 | 3,206 | 1.8 s |
| Pydantic AI | 26 | 16,867 | 3,358 | 1.7 s |

The 90 positions cost EUR 0.50 at the recorded prices. Ontaix uses about four to five times the input tokens of a framework and about one and a half times the model time.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 560 primary and 56 witness reads, 2,281 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,307 span and 264 synth tests. Digests are in [pins.json](pins.json).
