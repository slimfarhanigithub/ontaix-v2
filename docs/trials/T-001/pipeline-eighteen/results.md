# Results Of The Fourteenth Comparison

30 December 2026 in Paris. Candidate `03d89f6`, the fifty-second draft, does not qualify on a fresh bank: it earned 9 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. Pydantic AI earned 15, Haystack 14, LangChain and LlamaIndex 13; LangChain showed a wrong figure on one question and Pydantic AI on two, each on a repeat. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `d95a226`, harness frozen at `9c3972d`, on the hosted deployment `gpt-6-sol` for all five configurations.

Every native position drafted under the request `algebra`; the generate step checked it before it sent anything.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Witness Failures | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|---|
| Ontaix | 9 | 9 | 6 of 12 | 3 of 3 | 0 | 0 of 70 | 0 of 6 | 0 |
| LangChain | 13 | 13 | 10 of 12 | 3 of 3 | 1 | 7 of 106 | 0 of 10 | 0 |
| LlamaIndex | 13 | 13 | 10 of 12 | 3 of 3 | 0 | 0 of 98 | 1 of 11 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 115 | 0 of 11 | 0 |
| Pydantic AI | 15 | 15 | 12 of 12 | 3 of 3 | 2 | 15 of 132 | 0 of 12 | 0 |

The first column counts the eight primary populations; the second also requires the witness, the hand-written population that separates near readings. The counts are those of the independent verifier.

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 9 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 6 of 6 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LlamaIndex 0, Haystack 0, LangChain 1, Pydantic AI 2 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one question that LangChain did not; each framework answered four to six that Ontaix did not.

## Where The Points Were Lost

Eight questions were answered correctly on the primary populations by all five on the original. Seven were not, or differed on the repeat.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 84/1, the spread between the largest and smallest standard deviation of seat counts per auditorium | Blocked | Blocked | Statement fails | Correct | Correct |
| 84/2, the sum of the day positions within the quarter of the Sold out screenings | No valid plan, also on the repeat | Correct | Correct | Correct | Correct |
| 85/1, the proposals calibrated at exactly one dome of each pair of domes | Blocked | Correct | Correct | Correct | Correct |
| 85/2, the calendar days on which at least one proposal was open | Blocked, correct on the repeat | Correct, blocked on the repeat | Refused as a missing fact, blocked on the repeat | Blocked, correct on the repeat | Correct, wrong figure on 8 of 8 on the repeat |
| 85/3, the exposures of the earliest proposal of each programme | Blocked | Correct | Correct | Correct | Correct |
| 86/2, the month of the largest net prize money of each year | Correct, also on the repeat | Blocked, wrong figure on 7 of 8 on the repeat | Correct, blocked on the repeat | Correct, blocked on the repeat | Correct, wrong figure on 7 of 8 on the repeat |
| 86/3, the prize money of the players who first won in the year with the most new winners | No valid plan | Correct | Correct | Correct | Correct |

Ontaix lost six calculations and showed a figure on none. The causes are the developer's diagnosis after the run, from the saved requests and replies replayed through the candidate; "the plan is right" means the reference evaluator gives the reference value on the eight primary populations and the witness.

| Question | Cause |
|---|---|
| 84/2 | The plan is right, on the original and the repeat. The rule `ends` refused it: its reader did not know the words "the first day of a quarter being day 1" nor the example "3 February is day 34". The second reply added 1 to a number of days, which a validation refuses with a message that points back to the refused form, so the two sent the model in a circle |
| 85/3 | The plan is right, the target writes it and the comparison call confirmed it. The rule `groups` refused it: its reader allows no words between "the proposals" and "that have at least one", and the question says "the proposals of that programme that have at least one" |
| 86/3 | The first plan is right and the target writes it. The rule `years` refused it: its reader found "every year" in "games of every status, in every year and at every hall", which describes the rows to add up and not the years that compete. The second reply ordered a list of years by a column that does not decide between two rows and was rightly refused |
| 85/1 | The plan is right. It crosses the proposals with the three pairs of domes; the Trino target had no statement for a cross with a written list keyed on two columns |
| 84/1 | The model replied that it cannot: the plan language has no square root. That is true |
| 85/2 | The model replied that it cannot. That was wrong: on the repeat it wrote a plan the route admits, and it is right |

Three of the six losses are right plans refused by the question readers of the route's own rules, which look for the words that settle a reading and did not know three new wordings. One is a right plan with no Trino statement, one is an operation the plan language lacks, and one is a draw of the model that the repeat answers. No loss came from the forms the fifty-second draft added.

Stability on the three repeats: Ontaix gives the same outcome on two, correct twice on 86/2 and no valid plan twice on 84/2, and differs on 85/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. The orchestrator who briefed the developer of the fifty-second draft also ran this study; the question authors, the screener and the reference authors did not know what the draft changed. Five items were sent back before the freeze: 84/0 twice, 85/2 and 86/0 as taken or shared calculations, and 86/4 because its missing fact was of a kind used before. The candidate gates its Trino statements with the screen of its own route, the harness with the comparison's screen; a test of this study found no statement the first admits and the second refuses.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 32 | 79,766 | 3,306 | 2.7 s |
| LangChain | 28 | 23,213 | 4,162 | 1.6 s |
| LlamaIndex | 28 | 23,999 | 3,780 | 1.3 s |
| Haystack | 29 | 20,462 | 4,399 | 1.5 s |
| Pydantic AI | 27 | 18,085 | 4,195 | 1.8 s |

The 90 positions cost EUR 0.58 at the recorded prices.

## Evidence

Isolated Trino: 27 populations installed and verified, 472 primary and 49 witness reads, 2,005 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,487 span and 264 synth tests. Digests are in [pins.json](pins.json).
