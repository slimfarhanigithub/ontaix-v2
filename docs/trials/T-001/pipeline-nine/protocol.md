# Fifth Blind Comparison Of Multistage Analytics, A New Candidate On A Fresh Bank

28 December 2026 in Paris. This study repeats the [fourth protocol](../pipeline-eight/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with a new candidate. Every rule of the fourth protocol applies as written, its five criteria included, except the differences stated on this page. Read that protocol, the [third protocol](../pipeline-seven/protocol.md) and the [first protocol](../pipeline-five/protocol.md) first.

## What Differs

| Point | Fourth Study | This Study |
|---|---|---|
| Candidate | `47bf2bf`, the candidate of the third study | The native route of development revision `302827d`, the forty-first draft |
| Businesses | 54 hive inspections, 55 catering services with their bookings, 56 ferry crossings | 57 laundry loads, 58 removal trips with their jobs, 59 alterations |
| Request of the native route | The route's default of `47bf2bf` | The route's default of `302827d`, the request "facts" |
| Name of a missing fact | One reading for all five: the words of the question it stands for (`span_draft_name.phrase`) | Two readings for all five: the fact it names (`span_draft_name.fact`) and the words of the question (`span_draft_name.phrase`); credited when one of them is registered |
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

One rule reads the names of a refusal, the same function for all five configurations. Each name a configuration gives is read with underscores as spaces. It is then read two ways with the functions of the candidate's route, with the same arguments for every configuration, and with no model and no data: as the business fact it names (`span_draft_name.fact`), and as the words of the question it stands for (`span_draft_name.phrase`). A reading that finds nothing gives the name as written. A refusal is credited when, for every name it gives, at least one of its two readings is a registered name, by the exact matcher of the first study. A record holds the names as given and both readings of each, and the grading computes the readings again and refuses a record whose readings differ. Every other rule of the grading of a refusal is unchanged: an attempt, an unknown attempt and an admitted statement on a missing fact are counted as before.

This differs from the third and fourth studies, which applied one reading, `phrase`, to every name. The reason is the candidate. Its route does not swap the name of a fact for words of the question, as the route of `47bf2bf` did: it names the fact itself, so that a fact the question only describes keeps the words that name it, and reading its names only as words of the question would undo that. Reading the names of every configuration both ways favours none: a framework name gets the reading the earlier studies gave it and one more, and the native name gets the same two.

## The Harness

The modules of the earlier studies are reused unchanged. Those that read the businesses from `trial.portable_fixtures`, and the criteria of the fourth study, are executed again from their own unchanged source files by `trial.pipeline_nine_bound`, with the businesses of `trial.pipeline_nine_fixtures`. The one rule set there is the reading of the names above, in `trial/pipeline_nine_names.py`.

| Fourth Study | This Study |
|---|---|
| `trial/pipeline_eight_fixtures.py`, businesses 54 to 56 | `trial/pipeline_nine_fixtures.py`, businesses 57 to 59 |
| `trial/pipeline_eight_bound.py` | `trial/pipeline_nine_bound.py`, which also binds `trial/pipeline_eight_score.py` |
| `trial/pipeline_eight_score.py` | The same file, bound, through `trial/pipeline_nine_score.py` |
| One reading of a name, in `trial/pipeline_seven.py` | `trial/pipeline_nine_names.py`, two readings for all five |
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
