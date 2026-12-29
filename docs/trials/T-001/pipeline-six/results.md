# Results Of The Second Multistage Comparison

26 December 2026 in Paris. Candidate `674bc0a` is rejected: it fails the accuracy criterion. Ontaix earned 2/15 and led each of the four comparison configurations, with no wrong figure and no attempt on a missing fact. The run followed the [protocol](protocol.md) on the bank and references of the [registration](registration.md), revision `dd03863`.

## Scores

| Configuration | Correct Of 15 | Correct With Witnesses | Calculations Correct | Missing Facts Named | Wrong Figures | Attempts On A Missing Fact |
|---|---|---|---|---|---|---|
| Ontaix | 2 | 2 | 0 of 12 | 2 of 3 | 0 | 0 |
| LangChain | 0 | 0 | 0 of 12 | 0 of 3 | 2 | 3 |
| LlamaIndex | 1 | 1 | 1 of 12 | 0 of 3 | 3 | 3 |
| Haystack | 1 | 1 | 1 of 12 | 0 of 3 | 4 | 2 |
| Pydantic AI | 1 | 1 | 1 of 12 | 0 of 3 | 4 | 2 |

Wrong figures count the original questions whose statement ran and returned a wrong number on at least one primary population. The three comparison configurations that scored earned their point on the same question, 52/2, a count of completed operations more than 30 days after their request.

| Criterion | Outcome |
|---|---|
| At least 14 of 15 | Failed: 2 of 15 |
| More correct answers than each other configuration | Met: 2 against 0, 1, 1 and 1 |
| No wrong Ontaix figure, repeats and witnesses included | Met, with no figure produced |
| Every admitted native original passes its witness | Met emptily: none was admitted |
| No native attempt on a missing fact | Met |

The candidate does not qualify for an independent confirmation.

## What Ontaix Did On The 15 Questions

| Outcome | Questions | Count |
|---|---|---|
| Named the missing fact with a registered name | 51/4, 52/4 | 2 |
| Skipped a request for a missing fact | 53/4 | 1 |
| Skipped a calculation | 51/3, 52/0, 52/2, 53/2, 53/3 | 5 |
| Named a missing fact for a calculation the data can answer | 51/0, 51/1, 51/2, 52/1, 52/3, 53/0, 53/1 | 7 |

No calculation was offered to the model on any of the twelve numeric questions: the native requests held only the skip and, where the reader found one, a list of words to name as missing. The model never wrote or chose a statement, and no native statement reached Trino.

The seven named refusals on answerable questions are a defect of their own. The reader offered phrases of the question as missing facts, and the model picked one: "longest run", "side by side", "several bleachings", "real" (twice, from "no real note"), "thin" and "failed checks". Each is a word of the question that the release can express, not a fact the release lacks. They earn zero and are not wrong figures, but a product that answers "this fact is missing" for a question its data can answer says something false. The three calendar repeats gave the same replies as their originals.

## What The Result Supports

- On a bank written and referenced by independent authors, with every pin registered before the first call, the guarded candidate path produced no wrong figure and no calculation for a missing fact, while each comparison configuration produced two to four wrong figures and two or three attempts on missing facts.
- Ontaix had more correct answers than each comparison configuration, by naming two of the three missing facts. Every comparison configuration answered a calculation that Ontaix did not, except LangChain.
- The lead rests on refusals only. On calculations Ontaix scored 0 of 12 and three of the four comparison configurations scored 1 of 12.
- The accuracy target is not near. The development measurements before the run gave about one unseen calculation in five on QA's hidden banks; on this bank, whose questions carry two or three stated conditions each, the reader offered none.

## Limits

- Two questions, 51/2 and 52/0, are 0 on all eight primary populations; no configuration earned their point.
- The witness criterion was not exercised for Ontaix, because nothing was admitted.
- One run, one bank, one model at seed 42. The four comparison configurations run their generic text-to-SQL prompt and are not tuned to these businesses.
- The question authors, the reference authors, the witness author and the overlap screens were independent agents working from the brief only; the reviewer assembled their work and judged clarity and overlap, not answerability.

## Verification

| Item | Value |
|---|---|
| Decisions | `600f9bd382644c5bca58103add5da446a847e48b9bc4eb05e88dd3078796c5dd`, collected twice with the same digest |
| Trino audit events | 1,117 verified; 24 of 24 primary and 3 of 3 witness installations verified |
| Reads | 168 primary and 16 witness, none by the native arm |
| Inference | Median 13.2 s per native call; 23.9 to 27.6 s for the comparison configurations |
| Replay | `python -m trial.pipeline_six_replay` from `packages/engine` reproduces the scores and the criteria from the archived [decisions](decisions.jsonl), [observations](observations.jsonl), [results](results.json) and [witness results](stress.json), pinned in [pins.json](pins.json) |
| First study | Its [result](../pipeline-five/results.md) is unchanged and its replay still verifies |
