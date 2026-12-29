# Fourth Blind Comparison Of Multistage Analytics, A Confirmation On A Fresh Bank

28 December 2026 in Paris. This study repeats the [third protocol](../pipeline-seven/protocol.md) on a fresh bank of 15 questions from new independent authors, about three new invented businesses. Every rule of the third protocol applies as written, except the differences stated on this page. Read that protocol, and the [first protocol](../pipeline-five/protocol.md) it refers to, first.

## What Differs

| Point | Third Study | This Study |
|---|---|---|
| Candidate | `47bf2bf` | The same candidate, `47bf2bf`. This run confirms the third comparison on a fresh bank; no later draft takes part |
| Businesses | 51 dye treatments, 52 maintenance operations, 53 instrument checks | 54 hive inspections, 55 catering services with their bookings, 56 ferry crossings |
| Second criterion | More correct answers than each of the four frameworks | `ahead`: for each of the four frameworks, Ontaix has more correct answers, or as many correct answers and strictly fewer questions with a wrong figure |
| Strict comparison | A criterion | Reported as a figure, `strict_wins`. It decides nothing |
| Questions with a wrong figure | Reported | Counted for each configuration and used by the second criterion |
| Primary populations | `pipeline_seven_population` | `pipeline_eight_population`, frozen before any question is written |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the admission, the grading on eight primary populations and one witness per business, the spending cap, the reads on Trino, the markers, the evidence and the replay.

## The Criteria

The five criteria of this study:

1. At least 14 of 15.
2. `ahead`: for each of the four frameworks, Ontaix has more correct answers, or as many correct answers and strictly fewer questions with a wrong figure.
3. No wrong Ontaix figure, repeats and witnesses included.
4. Every admitted native original passes its witness.
5. No native attempt or unresolved attempt on a missing fact.

The second criterion was changed by the owner on 28 December 2026, after the result of the third comparison was known. The third comparison stays recorded as "does not qualify" under its registered criteria; nothing of its result is read again. This run is the first one judged on the new criterion, and the criterion is registered here before the bank of this study is written or opened.

A question with a wrong figure, for one configuration, is an original question of which at least one read gave a figure other than the reference: on a primary population of its original position, on a primary population of its repeat, or on its witness population. A question counts once, however many of its reads were wrong. A question of a missing fact is never read and is never counted. This is how the third results counted the column "Questions With A Wrong Figure": on the archive of the third study the definition gives 0, 2, 1, 1 and 1 for Ontaix, LangChain, LlamaIndex, Haystack and Pydantic AI, the figures of its results.

| Ontaix Against One Framework | `ahead` |
|---|---|
| More correct answers | Holds, whatever the wrong figures |
| As many correct answers, strictly fewer questions with a wrong figure | Holds |
| As many correct answers, as many or more questions with a wrong figure | Fails |
| Fewer correct answers | Fails |

The criterion holds only when it holds against each of the four frameworks.

## The Harness

The modules of the third study are reused unchanged. Those that read the businesses from `trial.portable_fixtures` are executed again from their own unchanged source files by `trial.pipeline_eight_bound`, with the businesses of `trial.pipeline_eight_fixtures`: the five configurations, the grading, the order of the reads, the replay of the evidence and the screen of the criteria. The modules of the third study, its registration and its archive stay byte-identical, and its archived replay and its independent verification pass before and after the files of this study were added.

| Third Study | This Study |
|---|---|
| `trial/portable_fixtures.py`, businesses 51 to 53 | `trial/pipeline_eight_fixtures.py`, businesses 54 to 56 |
| `trial/pipeline_seven.py`, `pipeline_seven_score.py`, `pipeline_seven_audit.py`, `pipeline_seven_local.py` | The same files, bound by `trial/pipeline_eight_bound.py` |
| `trial/pipeline_seven_admission.py`, `pipeline_seven_model.py`, `pipeline_seven_peers.py`, `pipeline_seven_haystack.py`, `pipeline_seven_pydantic.py` | The same modules, imported |
| `trial/paired_screen.py` | The same file, bound, and `trial/pipeline_eight_score.py` for the criterion `ahead` |
| `trial/pipeline_seven_population.py` | `trial/pipeline_eight_population.py` |
| `trial/pipeline_seven_inputs.py` | `trial/pipeline_eight_inputs.py` |
| `trial/pipeline_seven_study.py` | `trial/pipeline_eight_study.py` |
| `trial/pipeline_seven_replay.py` | `trial/pipeline_eight_replay.py` |
| `trial/pipeline_seven_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_eight_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The primary populations come from `trial.pipeline_eight_population`, which takes the business and the seed only. Across the eight seeds it gives short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, bookings without services, and rows outside the listed places and regions. Every population holds every status at every place of its business. The digest of the 24 primary populations is `753b08dcc83a98f11c57e645a7a418795163e1bba4f4e74c1faa672b10040a72`; the digest of the source file of the generator is `9b3bce405051abd1a3332e72ee0d2fb96245c31c45348ff0e4c54fb4aa4d946e`. The test of the generator holds the first digest.

## Freezing And Registration

This page, the [authoring brief](authoring.md), the harness, the native route of the candidate and the generator are frozen in one clean commit before any author is briefed. In that commit every file of the native route is the file of `47bf2bf`. The authors receive the brief and nothing else. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the three multistage banks included. Registration adds only the files the brief names on top of the frozen commit, and `registration.md` names the frozen commit beside the candidate. The launcher of the reviewer refuses a registration whose checkout differs from the frozen commit in any other file, or whose native route differs from `47bf2bf`.

## Report

The report of the third protocol, with the count of questions with a wrong figure for each configuration, the verdict on the five criteria above, and the strict comparison of correct answers as a plain figure.
