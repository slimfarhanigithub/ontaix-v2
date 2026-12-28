# Fifth Blind Comparison Of Multistage Analytics, A New Candidate On A Fresh Bank

28 December 2026 in Paris. This study repeats the [fourth protocol](../pipeline-eight/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with a new candidate. Every rule of the fourth protocol applies as written, its five criteria included, except the differences stated on this page. Read that protocol, the [third protocol](../pipeline-seven/protocol.md) and the [first protocol](../pipeline-five/protocol.md) first.

## What Differs

| Point | Fourth Study | This Study |
|---|---|---|
| Candidate | `47bf2bf`, the candidate of the third study | The native route of development revision `302827d`, the forty-first draft |
| Businesses | 54 hive inspections, 55 catering services with their bookings, 56 ferry crossings | 57 laundry loads, 58 removal trips with their jobs, 59 alterations |
| Request of the native route | The route's default of `47bf2bf` | The route's default of `302827d`, the request "facts" |
| Name of a missing fact, native configuration | The route's name, read again as words of the question (`span_draft_name.phrase`) | The name as the route gives it, read by the route's own name handling (`span_draft_name.fact`) and not read again |
| Name of a missing fact, frameworks | Read as words of the question (`span_draft_name.phrase`), with underscores as spaces | Unchanged |
| Names of an absent fact | Listed by the question authors | Listed by the question authors, under a brief that asks for every fair short name |
| History of the uniqueness check | 322 questions | 337 questions: the 322 and the 15 of the fourth bank |
| Primary populations | `pipeline_eight_population` | `pipeline_nine_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the admission, the grading on eight primary populations and one witness per business, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request.

## The Criteria

The five criteria of the fourth study, unchanged:

1. At least 14 of 15.
2. `ahead`: for each of the four frameworks, Ontaix has more correct answers, or as many correct answers and strictly fewer questions with a wrong figure.
3. No wrong Ontaix figure, repeats and witnesses included.
4. Every admitted native original passes its witness.
5. No native attempt or unresolved attempt on a missing fact.

A question with a wrong figure is counted as in the fourth study. Whether Ontaix has strictly more correct answers than each framework is reported as `strict_wins` and decides nothing.

## The Name Of A Missing Fact

In the earlier studies one rule read the name of a missing fact for all five configurations: the name was taken as the words of the question it stands for. The candidate of this study names a missing fact itself. Its request asks the model for the business fact as a noun phrase, and its own name handling trims that phrase of its qualifiers without putting words of the question in its place, so that a fact the question only describes keeps the words that name it. Reading that name again as words of the question would undo what the candidate does, so the harness keeps the native name as the route gives it. A framework name is read as before. Every name is then credited by the same exact matcher against the names the authors registered, for all five.

This is not the same rule for all five, and this page does not claim it is. The framework rule is the one of the earlier studies, unchanged, so a framework loses nothing it had. The native rule is part of the candidate under test.

## The Harness

The modules of the earlier studies are reused unchanged. Those that read the businesses from `trial.portable_fixtures`, and the criteria of the fourth study, are executed again from their own unchanged source files by `trial.pipeline_nine_bound`, with the businesses of `trial.pipeline_nine_fixtures`. The one rule set there is the native name above.

| Fourth Study | This Study |
|---|---|
| `trial/pipeline_eight_fixtures.py`, businesses 54 to 56 | `trial/pipeline_nine_fixtures.py`, businesses 57 to 59 |
| `trial/pipeline_eight_bound.py` | `trial/pipeline_nine_bound.py`, which also binds `trial/pipeline_eight_score.py` |
| `trial/pipeline_eight_score.py` | The same file, bound, through `trial/pipeline_nine_score.py` |
| `trial/pipeline_eight_population.py` | `trial/pipeline_nine_population.py` |
| `trial/pipeline_eight_inputs.py` | `trial/pipeline_nine_inputs.py` |
| `trial/pipeline_eight_study.py` | `trial/pipeline_nine_study.py` |
| `trial/pipeline_eight_replay.py` | `trial/pipeline_nine_replay.py` |
| `trial/pipeline_eight_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_nine_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

The development revision changed five files of the native route that the third and fourth studies registered: `span_draft_model.py`, `span_draft_name.py`, `span_draft_path.py`, `span_draft_plan.py` and `span_draft_prompt.py`. The offline replays of those two studies verify at their own archive, commit `7bb713e`, and not on this branch, as the replay of the second study did not verify on the branch of the third. The independent verifier, which imports nothing of the trial, verifies both archives on this branch. No file the two studies registered is changed back, and none is edited.

```mermaid
flowchart LR
    A[Frozen revision: protocol, brief, harness, generator] --> B[Authors write the bank, the references and the witnesses]
    B --> C[Registration: targets, first requests, manifest]
    C --> D[Dispatch on the hosted deployment]
    D --> E[Reads on Trino]
    E --> F[Replay and independent verification]
    F --> G[Verdict on the five criteria]
```

## The Generator

The primary populations come from `trial.pipeline_nine_population`, which takes the business and the seed only and has the richness of the fourth study's generator: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, jobs without trips, rows outside the listed places and regions, and every status at every place of its business. The digest of the 24 primary populations is `3b52ee8a2f002ff4acb98b00c7f97f901d7af294fbf651906cfb01a30c85fb6d`; the digest of the source file of the generator is `7f797d2151182d59c93ca2d246530fd3742329ba7a53f04b7384aeaa7eccb9cd`. The test of the generator holds the first digest.

## Freezing And Registration

This page, the [authoring brief](authoring.md), the harness and the generator are frozen in one commit before any author is briefed. In the frozen revision every file of the native route, and every file of `ontaix_engine`, is the file of `302827d`. The authors receive the brief and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the four multistage banks included. Registration adds only the files the brief names on top of the frozen revision, and `registration.md` names the frozen revision beside the candidate. The launcher of the reviewer refuses a registration whose checkout differs from the frozen revision in any other file, or whose native route differs from `302827d`.

## Report

The report of the fourth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the five criteria, and the strict comparison of correct answers as a plain figure.
