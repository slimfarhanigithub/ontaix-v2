# Tenth Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

29 December 2026 in Paris. This study is a new comparison of a later candidate. Development has continued after the [ninth comparison](../pipeline-thirteen/protocol.md), and a later draft needs a blind run of its own: a result of an earlier revision says nothing of a later one. This study repeats the ninth protocol on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the ninth protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Ninth Study | This Study |
|---|---|---|
| Candidate | The development revision named at its registration | The native route of the development revision named at registration, after the development branch is merged |
| Businesses | 69 balloon flights, 70 plot harvests with their tenancies, 71 document scans | 72 sample tests, 73 food parcels with their donor pledges, 74 lamp repairs |
| History of the uniqueness check | 397 questions | 412 questions: the 397 and the 15 of the ninth bank |
| Primary populations | `pipeline_thirteen_population`, frozen before authorship and made denser after the bank was final, a departure | `pipeline_fourteen_population`, of the same dense design, frozen before any question was written (see The Generator) |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the 90 positions, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the rules of precision in the brief, the span of years 2019 to 2026, the separating witnesses, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks. The harness assumes no single request text per configuration, as the eighth protocol states.

## The Rules Of Precision And The Candidate's Rules

As in the ninth protocol. The brief asks every question that picks, compares, averages or counts across groups to state whether a group with no matching row takes part and with what value; every rounding to state how a negative value rounds; every count of months between two days to state how a month without the start day's number counts, or to say calendar months; and every question about pairs of groups to state which groups take part. They apply to the wording all five configurations receive. The candidate's route refuses a plan, with no figure, where the question leaves such a reading open; the rules of precision remove cases the candidate would otherwise refuse. A reader should weigh the result with that in mind.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result.

## The Harness

The modules of the earlier studies are reused unchanged, through `trial.pipeline_fourteen_bound` with the businesses of `trial.pipeline_fourteen_fixtures`.

| Ninth Study | This Study |
|---|---|
| `trial/pipeline_thirteen_fixtures.py`, businesses 69 to 71 | `trial/pipeline_fourteen_fixtures.py`, businesses 72 to 74 |
| `trial/pipeline_thirteen_bound.py` | `trial/pipeline_fourteen_bound.py`, the same bindings |
| `trial/pipeline_thirteen_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_fourteen_score.py`, the same criteria |
| `trial/pipeline_thirteen_population.py` | `trial/pipeline_fourteen_population.py`, the same design with new constants |
| `trial/pipeline_thirteen_inputs.py` | `trial/pipeline_fourteen_inputs.py` |
| `trial/pipeline_thirteen_study.py` | `trial/pipeline_fourteen_study.py` |
| `trial/pipeline_thirteen_replay.py` | `trial/pipeline_fourteen_replay.py` |
| `trial/pipeline_thirteen_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_fourteen_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The primary populations come from `trial.pipeline_fourteen_population`, which takes the business and the seed only and has the richness of the earlier generators: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, pledges without parcel rows, rows outside the listed places and regions, and every status at every place of its business. Every day falls in 2019 to 2026. In every year of that span, each population holds one to three rows of every status at every place, each on a day of the year and of an entity drawn from a group of yearly entities, whose parent amounts spread over a wide range with ties; so a filter on a year, a place and a status meets rows in every population, and counts and totals differ from place to place. The digest of the 24 primary populations is `d77d94f2f0a1f6cbee2686adde9200a32cb95ac82508859c98827c7ae9e27193`; the digest of the source file of the generator is `c9bce2472b9775d23913a876d49598f7718b8472223e21d59fd83cacc173b9a4`. The test of the generator holds the first digest and checks the span and the yearly coverage.

### Why The Generator Is Dense

A sparse generator lets a statement that returns 0, or the same figure everywhere, for a wrong reason earn the points of a question; a denser generator makes each of the eight primary populations a stricter test for every configuration. The witnesses are run and scored for all five configurations; they are one population per business and do not replace the eight. The ninth study made its generator denser after its bank was final, a departure recorded in its protocol. This study uses the same dense design from the start: the generator was frozen before any question was written, as the rule asks, and is no departure. Once the bank is final, the harness author reports for each question how many of the eight primary populations give 0 with the two references, against the requirement of the ninth study: no question constant on the eight and none at 0 on more than two. A question that fails the requirement is reported to the orchestrator; the generator does not change.

## Freezing And Registration

As in the ninth protocol. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the nine multistage banks included.

## Report

The report of the ninth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
