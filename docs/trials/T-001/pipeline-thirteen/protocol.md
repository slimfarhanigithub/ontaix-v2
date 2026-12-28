# Ninth Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

28 December 2026 in Paris. This study is a new comparison of a later candidate. The candidate `e309e55` qualified under the owner's criteria in the [eighth comparison](../pipeline-twelve/results.md). Development has continued, and a later draft needs a blind run of its own: a result of `e309e55` says nothing of a later revision. This study repeats the [eighth protocol](../pipeline-twelve/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the eighth protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Eighth Study | This Study |
|---|---|---|
| Candidate | `e309e55` | The native route of the development revision named at registration, after the development branch is merged |
| Businesses | 66 cask fills, 67 climb sessions with their memberships, 68 gritting runs | 69 balloon flights, 70 plot harvests with their tenancies, 71 document scans |
| Rules of precision in the brief | Which groups take part in a pick or a comparison; the rounding and the degenerate cases of an average, a share or a quotient | Those two, with averages and counts across groups and the rounding of a negative value named, and two more: how a month counts between two days, and which groups take part in pairs of groups |
| Days of the release | No stated span; the eighth bank asked for a year no primary population held, and one of its questions was 0 on all eight | Every day falls in 2019 to 2026, every primary population holds rows in each of those years, and the brief states the span |
| Witnesses | A plausible wrong reading gives another number | Also, where it can, the natural wrong statement: another usual rounding, a group with no matching row, another convention for counting days or months |
| History of the uniqueness check | 382 questions | 397 questions: the 382 and the 15 of the eighth bank |
| Primary populations | `pipeline_twelve_population` | `pipeline_thirteen_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the 90 positions, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks. The harness assumes no single request text per configuration, as the eighth protocol states.

## The Rules Of Precision And The Candidate's Rules

The brief asks every question that picks, compares, averages or counts across groups to state whether a group with no matching row takes part and with what value; every rounding to state how a negative value rounds; every count of months between two days to state how a month without the start day's number counts, or to say calendar months; and every question about pairs of groups to state which groups take part. These rules were added because development found that questions silent on those points have two defensible answers. They apply to the wording all five configurations receive.

The candidate's route refuses a plan, with no figure, where the question leaves such a reading open. The rules of precision remove cases the candidate would otherwise refuse: a question written under them gives the candidate what its rules ask for. A reader should weigh the result with that in mind.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result.

## The Harness

The modules of the earlier studies are reused unchanged, through `trial.pipeline_thirteen_bound` with the businesses of `trial.pipeline_thirteen_fixtures`.

| Eighth Study | This Study |
|---|---|
| `trial/pipeline_twelve_fixtures.py`, businesses 66 to 68 | `trial/pipeline_thirteen_fixtures.py`, businesses 69 to 71 |
| `trial/pipeline_twelve_bound.py` | `trial/pipeline_thirteen_bound.py`, the same bindings |
| `trial/pipeline_twelve_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_thirteen_score.py`, the same criteria |
| `trial/pipeline_twelve_population.py` | `trial/pipeline_thirteen_population.py`, with the span of years |
| `trial/pipeline_twelve_inputs.py` | `trial/pipeline_thirteen_inputs.py` |
| `trial/pipeline_twelve_study.py` | `trial/pipeline_thirteen_study.py` |
| `trial/pipeline_twelve_replay.py` | `trial/pipeline_thirteen_replay.py` |
| `trial/pipeline_twelve_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_thirteen_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The primary populations come from `trial.pipeline_thirteen_population`, which takes the business and the seed only and has the richness of the earlier generators: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, tenancies without harvest rows, rows outside the listed places and regions, and every status at every place of its business. In addition, each population holds one entity with a row on one day of each year from 2019 to 2026, so that every year of the span the brief states holds rows in every population; no day falls outside the span. The digest of the 24 primary populations is `2a6c7fd4b25682e0067f3eb2885a7a5f98c321867895256746d02e8e9524c65b`; the digest of the source file of the generator is `9fc89f0cc1fc11dc72ff16d85d2765f281a1521488603ba7a4e2b7706b22aca6`. The test of the generator holds the first digest and checks the span.

## Freezing And Registration

As in the eighth protocol. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the eight multistage banks included.

## Report

The report of the eighth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
