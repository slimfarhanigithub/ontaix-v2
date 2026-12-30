# Results Of The Thirteenth Comparison

30 December 2026 in Paris. Candidate `9e3749b`, the fifty-first draft, does not qualify on a fresh bank: it earned 10 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. Haystack earned 15, LlamaIndex and Pydantic AI 14, LangChain 13; every framework showed a wrong figure on one or two questions, each of them on a witness. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `d217d49`, harness frozen at `d45f065`, on the hosted deployment `gpt-6-sol` for all five configurations.

Every native position drafted under the request `algebra`; the generate step checked it before it sent anything.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Witness Failures | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|---|
| Ontaix | 10 | 10 | 7 of 12 | 3 of 3 | 0 | 0 of 71 | 0 of 7 | 0 |
| LangChain | 13 | 12 | 10 of 12 | 3 of 3 | 1 | 1 of 98 | 1 of 10 | 0 |
| LlamaIndex | 14 | 13 | 11 of 12 | 3 of 3 | 2 | 10 of 124 | 2 of 12 | 0 |
| Haystack | 15 | 14 | 12 of 12 | 3 of 3 | 2 | 9 of 132 | 1 of 12 | 0 |
| Pydantic AI | 14 | 13 | 11 of 12 | 3 of 3 | 1 | 1 of 115 | 2 of 12 | 0 |

The first column counts the eight primary populations; the second also requires the witness, the hand-written population that separates near readings. The counts are those of the independent verifier.

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 10 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 7 of 7 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LangChain 1, Pydantic AI 1, LlamaIndex 2, Haystack 2 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one question that LangChain did not; each framework answered four or five that Ontaix did not.

## Where The Points Were Lost

Nine questions were answered correctly on the primary populations by all five. Six were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 81/0, the peals above a share of their tower-and-year total | Correct | Blocked | Correct | Correct | Correct |
| 81/2, the changes rung in Advent, from the Sunday between 27 November and 3 December to 24 December | Blocked, also on the repeat | Correct, statement fails on the repeat | Wrong figure on 8 of 8, correct on the repeat | Correct, wrong figure on 8 of 8 on the repeat | Statement fails, also on the repeat |
| 82/1, the packets per expedition of each biome, rounded down, then the largest | Blocked | Correct | Correct | Correct | Correct |
| 82/2, the largest total of packets within any 30 consecutive days | Blocked, also on the repeat | Blocked, also on the repeat | Correct, blocked on the repeat | Correct | Correct |
| 82/3, the grant of the expeditions in both of two top-ten lists | Blocked | Correct | Correct | Correct | Correct |
| 83/3, the charges of the swimmers whose last lesson is Missed or Postponed | Blocked | Correct | Correct | Correct | Correct |

Ontaix lost five calculations and showed a figure on none. The causes are the developer's diagnosis after the run, from the saved requests and replies; it corrects the orchestrator's first reading on 81/2 and 82/1.

| Question | Cause |
|---|---|
| 82/3 | The plan is right. It matches the members of two top-ten lists of one step; the Trino target had no statement for it |
| 83/3 | The plan is right. It finds the latest row per swimmer by a chain of matches between derived steps; the target had no statement for it |
| 82/2 | The first reply joined a calendar of window starts to the daily totals by a condition; the route refused that join and advised a cross; the model wrote the cross, and the target had no statement for a cross of a calendar with data |
| 82/1 | The plan is right and the comparison call confirmed it. The rule `groups` refused it: the reader did not know the words "a biome with no expedition takes no part" |
| 81/2 | The plan is wrong and was rightly refused, on the original and on the repeat. On the original it reaches 1 November where it means 27 November, and is right on none of the nine populations; on the repeat it uses fixed day offsets that are a day off in leap years |

Three of the five losses are right plans that match derived steps with each other and get no statement from the Trino target, although the frameworks' statements for the same questions pass the same screen. The twelfth run lost the same way. One loss is a wording the question reader did not know, and one is a wrong plan that the checks stopped; two frameworks showed a wrong figure on that question.

Stability on the three repeats: Ontaix gives the same outcome on all three, correct twice on 83/2 and blocked twice on 81/2 and 82/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. The orchestrator who briefed the developer of the fifty-first draft also ran this study; the question authors, the screener and the reference authors did not know what the draft changed. Two items were sent back before the freeze: 81/1 twice (first as a taken calculation, then because it was 0 on three populations) and 83/4 (its missing fact was of a kind used before). The candidate gates its Trino statements with the screen of its own route, the harness with the comparison's screen; a test of this study found no statement the first admits and the second refuses.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 32 | 72,976 | 3,556 | 2.6 s |
| LangChain | 27 | 22,446 | 3,456 | 1.7 s |
| LlamaIndex | 27 | 22,652 | 3,612 | 1.7 s |
| Haystack | 26 | 17,836 | 3,242 | 1.5 s |
| Pydantic AI | 25 | 16,888 | 3,042 | 1.6 s |

The 90 positions cost EUR 0.52 at the recorded prices.

## Evidence

Isolated Trino: 27 populations installed and verified, 488 primary and 52 witness reads, 2,078 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,478 span and 264 synth tests. Digests are in [pins.json](pins.json).
