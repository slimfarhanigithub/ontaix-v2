# Eighth Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

28 December 2026 in Paris. This study is a new comparison of a later candidate. The candidate of the sixth comparison held the owner's five criteria twice, in the [sixth](../pipeline-ten/results.md) and the [seventh](../pipeline-eleven/results.md) comparisons. Development has continued, and a later draft needs a blind run of its own: a result of `238656f` says nothing of a later revision. This study repeats the [seventh protocol](../pipeline-eleven/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the seventh protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Seventh Study | This Study |
|---|---|---|
| Candidate | `238656f`, the candidate of the sixth study | The native route of the development revision named at registration, after the development branch is merged |
| Businesses | 63 ice sessions, 64 harbour calls with their mooring leases, 65 piano tunings | 66 cask fills, 67 climb sessions with their memberships, 68 gritting runs |
| Rules of precision | Given to the question authors with their briefing | Written in the brief: which groups take part in a pick or a comparison, and the rounding and the degenerate cases of an average, a share or a quotient |
| History of the uniqueness check | 367 questions | 382 questions: the 367 and the 15 of the seventh bank |
| Primary populations | `pipeline_eleven_population` | `pipeline_twelve_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks.

The request the candidate's route sends may depend on the wording of the question: a part of it may be sent only for some questions, such as the description of a window of days for a question that relates rows by days. The harness assumes no single request text per configuration. It records and pins the first request of each position from its own question and release, a repeat gives the request of its original because it holds the same question, every later request is bound when it is sent, and the replay requires the requests the saved calls hold.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result; the results of `238656f` are neither added to it nor replaced by it.

## The Harness

The modules of the earlier studies are reused unchanged. Those that read the businesses from `trial.portable_fixtures`, the criteria of the fourth and sixth studies, and the reading of names of the fifth, are executed again from their own unchanged source files by `trial.pipeline_twelve_bound`, with the businesses of `trial.pipeline_twelve_fixtures`.

| Seventh Study | This Study |
|---|---|
| `trial/pipeline_eleven_fixtures.py`, businesses 63 to 65 | `trial/pipeline_twelve_fixtures.py`, businesses 66 to 68 |
| `trial/pipeline_eleven_bound.py` | `trial/pipeline_twelve_bound.py`, the same bindings |
| `trial/pipeline_eleven_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_twelve_score.py`, the same criteria |
| `trial/pipeline_eleven_population.py` | `trial/pipeline_twelve_population.py` |
| `trial/pipeline_eleven_inputs.py`, with a fixed candidate | `trial/pipeline_twelve_inputs.py`, with the candidate named at registration |
| `trial/pipeline_eleven_study.py` | `trial/pipeline_twelve_study.py` |
| `trial/pipeline_eleven_replay.py` | `trial/pipeline_twelve_replay.py` |
| `trial/pipeline_eleven_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_twelve_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The primary populations come from `trial.pipeline_twelve_population`, which takes the business and the seed only and has the richness of the earlier generators: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, memberships without sessions, rows outside the listed places and regions, and every status at every place of its business. The digest of the 24 primary populations is `604ee2c01ae1d7c03c12b90952bd3a8a506248958cb3083d68687b613ba6a24d`; the digest of the source file of the generator is `1eeb0a6c9f13d3bd37e34a06b5fd5b25327ee4e75a42a9637f0913dffdacaf8f`. The test of the generator holds the first digest.

## Freezing And Registration

This page, the [authoring brief](authoring.md), the harness, the generator and the candidate are frozen in one revision before the bank is registered. In the frozen revision every file of the native route, and every file of `ontaix_engine`, is the file of the candidate. The authors receive the brief and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the seven multistage banks included. Registration names the candidate in the [first requests](requests.json), adds only the files the brief names on top of the frozen revision, and `registration.md` names the frozen revision beside the candidate. The launcher of the reviewer refuses a registration whose checkout differs from the frozen revision in any other file, or whose native route differs from the candidate.

## Report

The report of the seventh protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
