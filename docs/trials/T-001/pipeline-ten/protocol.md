# Sixth Blind Comparison Of Multistage Analytics, Under The Owner's Criteria

28 December 2026 in Paris. This study repeats the [fifth protocol](../pipeline-nine/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with a new candidate and new criteria. Every rule of the fifth protocol applies as written, its reading of the name of a missing fact included, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Fifth Study | This Study |
|---|---|---|
| Criteria | At least 14 of 15; `ahead` of each framework; no wrong Ontaix figure; witnesses; missing facts | The owner's five below. The comparisons of correct answers with each framework are reported and decide nothing |
| Candidate | The native route of `302827d` | The native route of the development revision named at registration, the forty-third draft |
| Businesses | 57 laundry loads, 58 removal trips with their jobs, 59 alterations | 60 oven bakes, 61 kennel visits with their stays, 62 cleaning rounds |
| History of the uniqueness check | 337 questions | 352 questions: the 337 and the 15 of the fifth bank |
| Primary populations | `pipeline_nine_population` | `pipeline_ten_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks, whatever they are at the candidate. The route's calls of one position, its second look after a refused comparison included, are counted and capped as every configuration's calls are: at most three, each request saved before it is sent and none sent twice.

## The Criteria

The owner's criteria, registered here before the bank of this study is written or opened:

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

A question with a wrong figure is counted as in the fourth and fifth studies. Whether Ontaix has strictly more correct answers than each framework (`strict_wins`), and whether it has more, or as many and fewer questions with a wrong figure (`ahead`), are reported as plain figures and decide nothing.

| Case | Result |
|---|---|
| 12 of 15 correct | Floor passed |
| 11 of 15 correct | Floor failed |
| One wrong Ontaix figure | Criterion 2 failed, and criterion 5 too when a framework has no question with a wrong figure |
| No wrong figure for Ontaix nor for any framework | Criterion 5 passed |

## Where These Criteria Come From

The owner wrote these criteria after the results of the third, fourth and fifth comparisons were known. Those three comparisons stay recorded as "does not qualify" under the criteria they were registered with; nothing of them is graded again. Their figures would meet the new criteria: Ontaix earned 14, 12 and 13 of 15 with no wrong figure, and no framework had fewer questions with a wrong figure. Criteria written after a result is known cannot fairly judge that result. This run is the first one the new criteria can fairly judge: they are registered before its bank is written, and its candidate, its businesses and its authors are new.

If the candidate qualifies, the trial shows that the route answers at least 12 of 15 such questions with no wrong figure, says what it cannot answer instead of guessing, and is not behind any framework on wrong figures. It does not show that the route answers more questions than a framework that lets the model write SQL: three blind runs say it does not, and this study does not compare that.

## The Harness

The modules of the earlier studies are reused unchanged. Those that read the businesses from `trial.portable_fixtures`, the criteria of the fourth study from which the count of questions with a wrong figure comes, and the reading of names of the fifth, are executed again from their own unchanged source files by `trial.pipeline_ten_bound`, with the businesses of `trial.pipeline_ten_fixtures`. The criteria are in `trial.pipeline_ten_score`.

| Fifth Study | This Study |
|---|---|
| `trial/pipeline_nine_fixtures.py`, businesses 57 to 59 | `trial/pipeline_ten_fixtures.py`, businesses 60 to 62 |
| `trial/pipeline_nine_bound.py` | `trial/pipeline_ten_bound.py`, the same bindings and the same reading of names (`trial/pipeline_nine_names.py`) |
| `trial/pipeline_nine_score.py`, the criteria of the fourth study | `trial/pipeline_ten_score.py`, the owner's criteria |
| `trial/pipeline_nine_population.py` | `trial/pipeline_ten_population.py` |
| `trial/pipeline_nine_inputs.py`, with a fixed candidate | `trial/pipeline_ten_inputs.py`, with the candidate named at registration |
| `trial/pipeline_nine_study.py` | `trial/pipeline_ten_study.py` |
| `trial/pipeline_nine_replay.py` | `trial/pipeline_ten_replay.py` |
| `trial/pipeline_nine_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_ten_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

```mermaid
flowchart LR
    A[Frozen revision: protocol, brief, harness, generator, candidate] --> B[Authors write the bank, the references and the witnesses]
    B --> C[Registration: targets, first requests, manifest]
    C --> D[Dispatch on the hosted deployment]
    D --> E[Reads on Trino]
    E --> F[Replay and independent verification]
    F --> G[Verdict on the owner's five criteria]
```

## The Generator

The primary populations come from `trial.pipeline_ten_population`, which takes the business and the seed only and has the richness of the earlier generators: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, stays without visits, rows outside the listed places and regions, and every status at every place of its business. The digest of the 24 primary populations is `703aa21173cdeb9f318dca8eb53f2e5ca8f5342fe5855700a3b96fc9a19403ef`; the digest of the source file of the generator is `b56330c8305b581a080c757d5396bad870bb7ebf6336cbb3a447b8cc0f1011ed`. The test of the generator holds the first digest.

## Freezing And Registration

This page, the [authoring brief](authoring.md), the harness, the generator and the candidate are frozen in one revision before any author is briefed. In the frozen revision every file of the native route, and every file of `ontaix_engine`, is the file of the candidate. The authors receive the brief and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the five multistage banks included. Registration names the candidate in the [first requests](requests.json), adds only the files the brief names on top of the frozen revision, and `registration.md` names the frozen revision beside the candidate. The launcher of the reviewer refuses a registration whose checkout differs from the frozen revision in any other file, or whose native route differs from the candidate.

## Report

The report of the fifth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
