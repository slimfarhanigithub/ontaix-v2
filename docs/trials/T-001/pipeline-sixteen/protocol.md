# Twelfth Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

30 December 2026 in Paris. This study is a new comparison of a later candidate. Development has continued after the [eleventh comparison](../pipeline-fifteen/protocol.md), and a later draft needs a blind run of its own: a result of an earlier revision says nothing of a later one. This study repeats the eleventh protocol on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the eleventh protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Eleventh Study | This Study |
|---|---|---|
| Candidate | The development revision named at its registration | The native route of the development revision named at registration, after the development branch is merged |
| Request of the native route | Not stated; the route drafted under its class default, which was not the request of the candidate | Stated: `algebra`. A test checks it against the first request the harness builds, and generate sends nothing otherwise (see The Request Of The Native Route) |
| Businesses | 75 lock passages, 76 kiln firings with their studio leases, 77 bridge surveys | 78 tram departures, 79 sheep shearings with their flock registrations, 80 library loans |
| History of the uniqueness check | 427 questions | 442 questions: the 427 and the 15 of the eleventh bank |
| Primary populations | `pipeline_fifteen_population` | `pipeline_sixteen_population`, of the same dense design with new constants, frozen before any question was written (see The Generator) |
| Bound of a Trino query event | 2,500,000 bytes at registration, raised to 64 MiB by a departure | 64 MiB from registration, a refused event naming its reason |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the 90 positions, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the rules of precision in the brief, the span of years 2019 to 2026, the separating witnesses, the rule on zero counts, the size of the data in the brief, the working files of the run, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks; this study states that request and checks it. The harness assumes no single request text per configuration, as the eighth protocol states.

## The Rules Of Precision And The Candidate's Rules

As in the ninth to eleventh protocols. The brief asks every question that picks, compares, averages or counts across groups to state whether a group with no matching row takes part and with what value; every rounding to state how a negative value rounds; every count of months between two days to state how a month without the start day's number counts, or to say calendar months; and every question about pairs of groups to state which groups take part. They apply to the wording all five configurations receive. The candidate's route refuses a plan, with no figure, where the question leaves such a reading open; the rules of precision remove cases the candidate would otherwise refuse. A reader should weigh the result with that in mind.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result.

## The Harness

The modules of the earlier studies are reused unchanged, through `trial.pipeline_sixteen_bound` with the businesses of `trial.pipeline_sixteen_fixtures`.

| Eleventh Study | This Study |
|---|---|
| `trial/pipeline_fifteen_fixtures.py`, businesses 75 to 77 | `trial/pipeline_sixteen_fixtures.py`, businesses 78 to 80 |
| `trial/pipeline_fifteen_bound.py` | `trial/pipeline_sixteen_bound.py`, the same bindings |
| `trial/pipeline_fifteen_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_sixteen_score.py`, the same criteria |
| `trial/pipeline_fifteen_population.py` | `trial/pipeline_sixteen_population.py`, the same design with new constants |
| `trial/pipeline_fifteen_inputs.py` | `trial/pipeline_sixteen_inputs.py` |
| `trial/pipeline_fifteen_study.py` | `trial/pipeline_sixteen_study.py`, which also checks the request of the native route |
| `trial/pipeline_fifteen_replay.py` | `trial/pipeline_sixteen_replay.py` |
| `trial/pipeline_fifteen_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_sixteen_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

```mermaid
flowchart LR
    A[Frozen revision: protocol, brief, harness, generator, candidate] --> B[Authors write the bank, the references and the witnesses]
    B --> C[Registration: targets, first requests, manifest]
    C --> D[Dispatch on the hosted deployment]
    D --> E[Reads on Trino]
    E --> F[Replay and independent verification]
    F --> G[Verdict on the owner's five criteria]
```

## The Request Of The Native Route

The native route drafts every plan under one request of its plan language. This study states the request, `algebra`, as `NATIVE_REQUEST` of `trial.pipeline_sixteen_study`. `drafted_under` names the requests of the route whose draft equals the first request the harness builds for a native position, and `require_native_request` refuses unless every native position of the bank drafts under `algebra` and none under `periods`. `generate` calls it before it sends anything. The tests of `tests/test_pipeline_sixteen_request.py` check, for each business, that the system text of the first native request equals that of the `algebra` draft and differs from that of the `periods` draft, and that generate sends nothing when the route drafts under another request. On a revision whose route drafts under `periods` by default those tests fail; they must pass on the merged candidate before registration.

The comparison's admission screen, the same for all five configurations, reads every statement before it is read on Trino. `require_native_screen` writes, with the route of the harness, the statement of a plain count of one status for each business and refuses unless the screen admits all three; `generate` calls it before it sends anything, and a test of the same file checks it. The screen itself is not changed by this study.

## The Generator

The primary populations come from `trial.pipeline_sixteen_population`, of the design of the ninth to eleventh studies with new constants: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, flock registrations without shearings, rows outside the listed places and regions, and every status at every place of its business. Every day falls in 2019 to 2026, and in every year each population holds one to three rows of every status at every place. A population holds 280 to 656 detail rows, and business 79 holds 25 to 62 flock registrations. The digest of the 24 primary populations is `a4562de91b35c122afcf0f4550ec203bbbc6daffab9510241d395cb6a7066e9a`; the digest of the source file of the generator is `cb30dc3e0c295ccaa868c0fba3b6e214525c522c15b2cd23b911c1f6c2e958b1`. The generator was frozen before any question was written, and the test of the generator holds the first digest.

### Density

A sparse question lets a statement that returns 0, or the same figure everywhere, for a wrong reason earn its points; each of the eight primary populations is a stricter test for every configuration when the answer varies. The witnesses are run and scored for all five configurations; they are one population per business and do not replace the eight. The brief states the size of the data and the rule: a question whose answer is 0 on more than two of the eight primary populations, or the same on all eight, with the two references, is sent back to its author, and the generator does not change. The harness author reports the zero counts of every question before registration.

## Working Files Of The Run

The capture folder of the run, `.engine/pipeline-sixteen-captures-<candidate>`, holds, as in every earlier study, the saved reply of every call of every configuration, bound by the digests of `captures.json`, and the decisions. It also holds two working files of this study. `sent-requests.jsonl` holds the body of every request, with its digest, written and flushed before the request is sent: a request whose body cannot be written is not sent. `transcripts.jsonl` is written at collection: one line per call, with its position, configuration, business, index and repeat, the number of the call, the digest and the body of its request, and the finish reason, the text and the tokens of its reply, or its error. The text of a reply is kept whatever its finish reason. A request body holds the deployment, the messages and the limits of the call, which the transport checks; the access token travels in a header and enters neither file.

The two working files are not capture files: the digests of `captures.json` do not cover them, and they are not part of the published archive, whose files and digests are those of the eleventh protocol. They let every loss be replayed and diagnosed after the run, from the text the model received and the text it returned. The messages of a request hold what the configuration showed the model; every row of the study is synthetic.

## Reads On Trino

As in the eleventh protocol after its departure: the listener of the read pass takes a query event of up to 64 MiB and refuses an empty event or a larger one with its reason; every other check of an event is the text of `trial/admission_run.py`. A statement whose plan or read Trino refuses is scored as a failed read for its position.

## Freezing And Registration

As in the eleventh protocol. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the eleven multistage banks included.

## Report

The report of the eleventh protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
