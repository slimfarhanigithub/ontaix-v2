# Eleventh Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

29 December 2026 in Paris. This study is a new comparison of a later candidate. Development has continued after the [tenth comparison](../pipeline-fourteen/protocol.md), and a later draft needs a blind run of its own: a result of an earlier revision says nothing of a later one. This study repeats the tenth protocol on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the tenth protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Tenth Study | This Study |
|---|---|---|
| Candidate | The development revision named at its registration | The native route of the development revision named at registration, after the development branch is merged |
| Businesses | 72 sample tests, 73 food parcels with their donor pledges, 74 lamp repairs | 75 lock passages, 76 kiln firings with their studio leases, 77 bridge surveys |
| History of the uniqueness check | 412 questions | 427 questions: the 412 and the 15 of the tenth bank |
| Primary populations | `pipeline_fourteen_population` | `pipeline_fifteen_population`, of the same dense design with new constants, frozen before any question was written (see The Generator) |
| Size of the data in the brief | Not stated; four questions were sent back for density after the bank was final | The brief states the size of a population, its places and its statuses, and that a question 0 on more than two of the eight populations, or the same on all eight, is sent back |
| Working files of the run | The replies of every call in the capture files; the requests by their digests | Also the body of every request, written before it is sent, and a transcript of every call with the text of its request and its reply (see Working Files Of The Run) |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the 90 positions, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the rules of precision in the brief, the span of years 2019 to 2026, the separating witnesses, the rule on zero counts, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks. The harness assumes no single request text per configuration, as the eighth protocol states.

## The Rules Of Precision And The Candidate's Rules

As in the ninth and tenth protocols. The brief asks every question that picks, compares, averages or counts across groups to state whether a group with no matching row takes part and with what value; every rounding to state how a negative value rounds; every count of months between two days to state how a month without the start day's number counts, or to say calendar months; and every question about pairs of groups to state which groups take part. They apply to the wording all five configurations receive. The candidate's route refuses a plan, with no figure, where the question leaves such a reading open; the rules of precision remove cases the candidate would otherwise refuse. A reader should weigh the result with that in mind.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result.

## The Harness

The modules of the earlier studies are reused unchanged, through `trial.pipeline_fifteen_bound` with the businesses of `trial.pipeline_fifteen_fixtures`.

| Tenth Study | This Study |
|---|---|
| `trial/pipeline_fourteen_fixtures.py`, businesses 72 to 74 | `trial/pipeline_fifteen_fixtures.py`, businesses 75 to 77 |
| `trial/pipeline_fourteen_bound.py` | `trial/pipeline_fifteen_bound.py`, the same bindings |
| `trial/pipeline_fourteen_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_fifteen_score.py`, the same criteria |
| `trial/pipeline_fourteen_population.py` | `trial/pipeline_fifteen_population.py`, the same design with new constants |
| `trial/pipeline_fourteen_inputs.py` | `trial/pipeline_fifteen_inputs.py` |
| `trial/pipeline_fourteen_study.py` | `trial/pipeline_fifteen_study.py`, which also keeps the working files of the run |
| `trial/pipeline_fourteen_replay.py` | `trial/pipeline_fifteen_replay.py` |
| `trial/pipeline_fourteen_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_fifteen_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The primary populations come from `trial.pipeline_fifteen_population`, of the design of the ninth and tenth studies with new constants: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, studio leases without firings, rows outside the listed places and regions, and every status at every place of its business. Every day falls in 2019 to 2026, and in every year each population holds one to three rows of every status at every place. A population holds 276 to 615 detail rows, and business 76 holds 25 to 61 studio leases. The digest of the 24 primary populations is `82eb6b825675bf16c905fd1085ba7c815909aebf4d7019dc687019974a36188c`; the digest of the source file of the generator is `6b3aa8c7276771a133e9f09baf8b9de4dfd5b47e7bcf5adf00e01959c8d895e2`. The generator was frozen before any question was written, and the test of the generator holds the first digest.

### Density

A sparse question lets a statement that returns 0, or the same figure everywhere, for a wrong reason earn its points; each of the eight primary populations is a stricter test for every configuration when the answer varies. The witnesses are run and scored for all five configurations; they are one population per business and do not replace the eight. The brief states the size of the data and the rule: a question whose answer is 0 on more than two of the eight primary populations, or the same on all eight, with the two references, is sent back to its author, and the generator does not change. The harness author reports the zero counts of every question before registration.

## Working Files Of The Run

The capture folder of the run, `.engine/pipeline-fifteen-captures-<candidate>`, holds, as in every earlier study, the saved reply of every call of every configuration, bound by the digests of `captures.json`, and the decisions. It also holds two working files of this study. `sent-requests.jsonl` holds the body of every request, with its digest, written and flushed before the request is sent: a request whose body cannot be written is not sent. `transcripts.jsonl` is written at collection: one line per call, with its position, configuration, business, index and repeat, the number of the call, the digest and the body of its request, and the finish reason, the text and the tokens of its reply, or its error. The text of a reply is kept whatever its finish reason. A request body holds the deployment, the messages and the limits of the call, which the transport checks; the access token travels in a header and enters neither file.

The two working files are not capture files: the digests of `captures.json` do not cover them, and they are not part of the published archive, whose files and digests are those of the tenth protocol. They let every loss be replayed and diagnosed after the run, from the text the model received and the text it returned. The messages of a request hold what the configuration showed the model; every row of the study is synthetic.

## Freezing And Registration

As in the tenth protocol. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the ten multistage banks included.

## Report

The report of the tenth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
