# Seventh Blind Comparison Of Multistage Analytics, The Confirmation Of The Sixth

28 December 2026 in Paris. This study is the independent confirmation that the first protocol asks for, of the candidate that qualified in the [sixth comparison](../pipeline-ten/results.md). It repeats the [sixth protocol](../pipeline-ten/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the same candidate and the same criteria. Every rule of the sixth protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Sixth Study | This Study |
|---|---|---|
| Candidate | The native route of `238656f`, the forty-third draft | The same candidate, `238656f`. No later draft takes part |
| Businesses | 60 oven bakes, 61 kennel visits with their stays, 62 cleaning rounds | 63 ice sessions, 64 harbour calls with their mooring leases, 65 piano tunings |
| History of the uniqueness check | 352 questions | 367 questions: the 352 and the 15 of the sixth bank |
| Primary populations | `pipeline_ten_population` | `pipeline_eleven_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks.

## The Criteria

The owner's five criteria of the sixth study, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing.

The candidate is confirmed only if all five criteria hold again on this bank. If one fails, the sixth comparison stays recorded as qualified and this one as not confirmed, and the trial has no confirmed result; nothing is graded again and no criterion is read again.

## The Harness

The modules of the earlier studies are reused unchanged. Those that read the businesses from `trial.portable_fixtures`, the criteria of the fourth and sixth studies, and the reading of names of the fifth, are executed again from their own unchanged source files by `trial.pipeline_eleven_bound`, with the businesses of `trial.pipeline_eleven_fixtures`.

| Sixth Study | This Study |
|---|---|
| `trial/pipeline_ten_fixtures.py`, businesses 60 to 62 | `trial/pipeline_eleven_fixtures.py`, businesses 63 to 65 |
| `trial/pipeline_ten_bound.py` | `trial/pipeline_eleven_bound.py`, the same bindings and also `trial/pipeline_ten_score.py` |
| `trial/pipeline_ten_score.py` | The same file, bound, through `trial/pipeline_eleven_score.py` |
| `trial/pipeline_ten_population.py` | `trial/pipeline_eleven_population.py` |
| `trial/pipeline_ten_inputs.py`, with the candidate named at registration | `trial/pipeline_eleven_inputs.py`, with the candidate of the sixth study fixed |
| `trial/pipeline_ten_study.py` | `trial/pipeline_eleven_study.py` |
| `trial/pipeline_ten_replay.py` | `trial/pipeline_eleven_replay.py` |
| `trial/pipeline_ten_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_eleven_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

On this branch every file of the native route and of `ontaix_engine` is the file of `238656f`, and the offline replay of the sixth study verifies here.

```mermaid
flowchart LR
    A[Frozen revision: protocol, brief, harness, generator] --> B[Authors write the bank, the references and the witnesses]
    B --> C[Registration: targets, first requests, manifest]
    C --> D[Dispatch on the hosted deployment]
    D --> E[Reads on Trino]
    E --> F[Replay and independent verification]
    F --> G[Verdict on the owner's five criteria, the confirmation of the sixth]
```

## The Generator

The primary populations come from `trial.pipeline_eleven_population`, which takes the business and the seed only and has the richness of the earlier generators: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, leases without calls, rows outside the listed places and regions, and every status at every place of its business. The digest of the 24 primary populations is `766b08625a982aadcdf8db7c009a36a2d95cd9fd77d6a5aa800a94e2150763d8`; the digest of the source file of the generator is `11e985a43d7b3916d5bf6ddc2c2f41260d7084abfa236394794b947a9650c8c5`. The test of the generator holds the first digest.

## Freezing And Registration

This page, the [authoring brief](authoring.md), the harness and the generator are frozen in one revision before any author is briefed. In the frozen revision every file of the native route, and every file of `ontaix_engine`, is the file of `238656f`. The authors receive the brief and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the six multistage banks included. Registration adds only the files the brief names on top of the frozen revision, and `registration.md` names the frozen revision beside the candidate. The launcher of the reviewer refuses a registration whose candidate is not `238656f`, whose checkout differs from the frozen revision in any other file, or whose native route differs from the candidate.

## Report

The report of the sixth protocol, and whether the candidate is confirmed.
