# Results Of The Fifteenth Comparison

31 December 2026 in Paris. Candidate `733dc6b`, the fifty-fourth draft, does not qualify on a fresh bank: it earned 10 of 15, below the floor of 12. The four other criteria hold. Ontaix showed no wrong figure and made no attempt on a missing fact. LlamaIndex and Haystack earned 14, LangChain and Pydantic AI 13; LangChain and Pydantic AI showed a wrong figure on one question and Haystack on two. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `afd80e9`, harness frozen at `6919368`, on the hosted deployment `gpt-6-sol` for all five configurations.

Every native position drafted under the request `algebra`; the generate step checked it before it sent anything. The orchestrator stated its expectation before the run, 9 to 11.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Questions With A Wrong Figure | Wrong Reads | Witness Failures | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|---|---|
| Ontaix | 10 | 10 | 7 of 12 | 3 of 3 | 0 | 0 of 79 | 0 of 7 | 0 |
| LangChain | 13 | 13 | 10 of 12 | 3 of 3 | 1 | 8 of 114 | 0 of 10 | 0 |
| LlamaIndex | 14 | 14 | 11 of 12 | 3 of 3 | 0 | 0 of 123 | 0 of 11 | 0 |
| Haystack | 14 | 14 | 11 of 12 | 3 of 3 | 2 | 16 of 123 | 0 of 11 | 0 |
| Pydantic AI | 13 | 13 | 10 of 12 | 3 of 3 | 1 | 9 of 123 | 1 of 11 | 0 |

The first column counts the eight primary populations; the second also requires the witness, the hand-written population that separates near readings. The counts are those of the independent verifier.

## Criteria

| Criterion | Result |
|---|---|
| At least 12 of 15 | Failed: 10 |
| No wrong Ontaix figure, repeats and witnesses included | Passed |
| Every admitted native original passes its witness | Passed: 7 of 7 |
| No native attempt or unresolved attempt on a missing fact | Passed |
| No framework has fewer questions with a wrong figure than Ontaix | Passed: Ontaix 0, LlamaIndex 0, LangChain 1, Pydantic AI 1, Haystack 2 |

Reported and deciding nothing: Ontaix has fewer correct answers than every framework. It answered one or two questions that each framework did not; each framework answered four or five that Ontaix did not.

## Where The Points Were Lost

Eight questions were answered correctly on the primary populations by all five on the original. Seven were not, or differed on the repeat.

| Question | Ontaix | LangChain | LlamaIndex | Haystack | Pydantic AI |
|---|---|---|---|---|---|
| 87/0, the sum of the fee per pitch of each letting, truncated toward zero | Blocked | Correct | Correct | Correct | Correct |
| 87/2, the lettings dated in a week that runs across two calendar months | Correct, also on the repeat | Correct, wrong figure on 8 of 8 on the repeat | Correct, also on the repeat | Correct, wrong figure on 8 of 8 on the repeat | Wrong figure on 8 of 8, correct on the repeat |
| 88/0, the races a loft held while it was the newest loft of its federation | No valid plan | Blocked | Correct | Correct | Correct |
| 88/1, the sum of the runner-up totals of the four federations | Blocked | Correct | Correct | Correct | Correct |
| 88/2, the birds in races within 30 days of the anniversary of the loft's registration | Blocked, no valid plan on the repeat | Correct, also on the repeat | Correct, also on the repeat | Correct, wrong figure on 8 of 8 on the repeat | Correct, also on the repeat |
| 89/0, the lines of the notes, counted by their line feeds | Blocked | Correct | Correct | Correct | Correct |
| 89/1, the smallest difference between the totals of two catchments | Correct | Blocked | Blocked | Blocked | Blocked |

Ontaix lost five calculations and showed a figure on none. The causes are the developer's diagnosis after the run, from the saved requests and replies replayed through the candidate; "the plan is right" means the reference evaluator gives the reference value on the eight primary populations and the witness.

| Question | Cause |
|---|---|
| 87/0 | The plan is right, the comparison call confirmed it and the target writes it. The rule `negative` refused it: its reader accepts a direction of rounding only after a word that begins "round", and the question says "truncating toward zero" |
| 88/1 | The plan is right and the target writes it. The comparison call refused it twice, misreading "keep only the rows where position is 2" as a sum taken before the federations are separated. The text it read also carried a defect of rendering, a join on no columns written with nothing after "the same" |
| 88/2 | On the original the model replied that it cannot; the language can state it. On the repeat the first reply answered from a step of many rows and the repair used one name twice; with that name changed the plan is right, and the route allows one repair |
| 88/0 | Both replies were rightly refused: the first used an operation that does not exist, the repair named a step defined after it and never counted the races |
| 89/0 | The model replied that it cannot count line feeds. That is true: the plan language counts no occurrences of a text |

The five losses fall into five classes: a question reader, a false refusal by the comparison call, the limit of one repair, a draw of the model, and a missing operation. None came from the forms the fifty-third and fifty-fourth drafts added, and none repeats a cause of the fourteenth run.

Stability on the three repeats: Ontaix is correct twice on 87/2 and 89/2, and gives no figure twice on 88/2.

## Limits

One run of 90 positions, at most three model calls per position. The criteria were written after the results of the third, fourth and fifth comparisons were known. The rules of precision given to the question authors meet the candidate's own rules, which removes cases the candidate would otherwise refuse. The orchestrator who briefed the developer of the fifty-third and fifty-fourth drafts also ran this study; the question authors, the screener and the reference authors did not know what the drafts changed. The bank passed seven screens and seventeen items were sent back before the freeze, nine of them for the missing fact of 87 or 89, the rest as taken kinds of calculation; the registration lists each. A rehearsal before the freeze ran 25 stand-in plans of the new forms; the target wrote 20 and refused five, which give no figure. The candidate gates its Trino statements with the screen of its own route, the harness with the comparison's screen; a test of this study found no statement the first admits and the second refuses.

## Cost And Time

| Configuration | Calls On 18 Positions | Input Tokens | Output Tokens | Median Model Time Per Position |
|---|---|---|---|---|
| Ontaix | 35 | 79,923 | 2,728 | 2.9 s |
| LangChain | 23 | 18,657 | 3,368 | 1.3 s |
| LlamaIndex | 23 | 18,552 | 2,910 | 1.5 s |
| Haystack | 22 | 13,734 | 2,723 | 1.3 s |
| Pydantic AI | 23 | 15,002 | 3,280 | 1.4 s |

The 90 positions cost EUR 0.48 at the recorded prices.

## Evidence

Isolated Trino: 27 populations installed and verified, 512 primary and 50 witness reads, 2,119 unique verified events. The offline replay reproduces the scoring and the independent verifier, which imports nothing of the trial, agrees on the live run and on the archive. Before the run, the full regression on the candidate passed: 5,508 span and 264 synth tests. Digests are in [pins.json](pins.json).
