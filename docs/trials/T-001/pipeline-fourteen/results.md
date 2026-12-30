# Results Of The Tenth Comparison

29 December 2026 in Paris. Candidate `2c19186`, the forty-eighth draft, does not qualify on a fresh bank: it earned 9 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. Haystack and Pydantic AI earned 14, LangChain 13 and LlamaIndex 11; no configuration showed a wrong figure. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `9016767`, harness frozen at `9860036`, on the hosted deployment `gpt-6-sol` for all five configurations.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|
| Ontaix | 9 | 9 | 6 of 12 | 3 of 3 | 0 | 0 of 62 | 0 |
| LangChain | 13 | 13 | 10 of 12 | 3 of 3 | 0 | 0 of 106 | 0 |
| LlamaIndex | 11 | 11 | 8 of 12 | 3 of 3 | 0 | 0 of 88 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 115 | 0 |
| Pydantic AI | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 107 | 0 |

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 9 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 6 of 6 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: all five at 0 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one question LangChain did not and two LlamaIndex did not; each framework answered four or five that Ontaix did not.

## Where The Points Were Lost

Seven questions were answered correctly by all five. Eight were not.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 72/0, a total over rows whose note is at most 15 characters long | Refused: names the note as a missing fact | Correct | Correct | Correct | Correct |
| 72/1, how many benches have a failure rate above one named bench's | Correct | Correct | Statement fails | Correct | Correct |
| 72/2, tests of one year on a month and day that also has a test the year before | Blocked | Blocked | Blocked | Blocked | Blocked |
| 73/1, per region the fewest halls, largest first, that reach half the region's total | Invalid reply | Correct | Correct | Correct | Correct |
| 73/2, working days from a pledge's day to each parcel's day, added up | Blocked | Correct | Correct | Correct | Correct, statement fails on the repeat |
| 74/0, a total over repairs on lamps with at most 2 visits in the year of the repair | Blocked | Correct | Blocked | Correct | Correct |
| 74/1, zones where at least a quarter of the lamps visited had a given repair | Blocked | Correct | Correct | Correct | Correct |
| 74/3, a count first, then the total of that many earliest rows | Correct | Statement fails | Statement fails | Correct | Correct |

Ontaix lost six calculations and showed a figure on none. On 72/0 the model answered in one call that the analyst note is a fact the release does not hold: the native route does not give the text of a note to the plan, a family its developer's inventory lists as left out. That refusal is scored as a false refusal on all eight populations. On 73/1 the route ended after two calls with a reply it could not use. On 72/2 and 74/0 it stopped after two calls, on 73/2 and 74/1 after three. Which step refused in each case was not examined before this page was written.

72/2 was blocked for all five configurations, on the original and on the repeat.

Stability on the three calendar repeats: Ontaix gives the same outcome on all three, correct twice on 74/2 and blocked twice on 72/2 and 73/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. Four questions were widened by their authors in a fourth round because they were 0 on most primary populations; the orchestrator asked for it knowing the zero counts only, and the registration records it. The widened questions were not screened again, their kinds being unchanged. Three of the four are questions Ontaix then lost (73/0 it answered; 72/2, 74/0 and 74/1 it did not), so the round did not favour the candidate. The orchestrator who briefed the developer of the forty-eighth draft also ran this study; the question authors, the screener and the reference authors did not know what the draft changed.

The forty-eighth draft was built on the ninth bank, which it then answered in full on fresh draws. This bank is the first unseen test of it.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 35 | 83,967 | 4,338 | 2.8 s |
| LangChain | 26 | 20,518 | 3,998 | 1.7 s |
| LlamaIndex | 28 | 22,775 | 4,130 | 1.6 s |
| Haystack | 27 | 17,830 | 4,163 | 1.7 s |
| Pydantic AI | 29 | 19,249 | 4,515 | 2.6 s |

The 90 positions cost EUR 0.59 at the recorded prices.

## Evidence

Isolated Trino 484: 24 of 24 primary and 3 of 3 witness installations verified, 432 primary and 46 witness reads, 1,910 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,376 span and 264 synth tests. Digests are in [pins.json](pins.json).
