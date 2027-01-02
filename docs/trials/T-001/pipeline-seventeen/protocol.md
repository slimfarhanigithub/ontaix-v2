# Thirteenth Blind Comparison Of Multistage Analytics, A Later Candidate Under The Owner's Criteria

30 December 2026 in Paris. This study is a new comparison of a later candidate. Development has continued after the [twelfth comparison](../pipeline-sixteen/protocol.md), and a later draft needs a blind run of its own: a result of an earlier revision says nothing of a later one. This study repeats the twelfth protocol on a fresh bank of 15 questions from new independent authors, about three new invented businesses, with the candidate named at registration and the same criteria. Every rule of the twelfth protocol applies as written, except the differences stated on this page. Read that protocol and those it refers to first.

## What Differs

| Point | Twelfth Study | This Study |
|---|---|---|
| Candidate | The development revision named at its registration | The native route of the development revision named at registration, after the development branch is merged |
| Request of the native route | Stated: `algebra`, checked against the first native request before generate | The same |
| Businesses | 78 tram departures, 79 sheep shearings with their flock registrations, 80 library loans | 81 bell peals, 82 seed accessions with their collecting expeditions, 83 swimming lessons |
| History of the uniqueness check | 442 questions | 457 questions: the 442 and the 15 of the twelfth bank |
| Primary populations | `pipeline_sixteen_population` | `pipeline_seventeen_population`, of the same dense design with new constants, frozen before any question was written (see The Generator) |
| Bound of a Trino query event | 64 MiB from registration, a refused event naming its reason | The same |
| Screens of a native statement | The admission screen of the comparison, checked on a plain count of each business before generate | The same, and a test that every statement the Trino target of the plan algebra gives, gated by the screen of the drafting route, also passes the admission screen of the comparison (see The Two Screens) |

Everything else is unchanged: the hosted deployment, the effort, the three calls per position and their cap, the 90 positions, the admission, the grading on eight primary populations and one witness per business, the two readings of a name for all five configurations, the rules of precision in the brief, the span of years 2019 to 2026, the separating witnesses, the rule on zero counts, the size of the data in the brief, the working files of the run, the spending cap, the reads on Trino, the markers, the evidence and the replay. The native configuration is the route as the candidate builds it, `Path(model, CHOSEN, repair=True)`, with its default request and its own checks; this study states that request and checks it. The harness assumes no single request text per configuration, as the eighth protocol states.

## The Rules Of Precision And The Candidate's Rules

As in the ninth to twelfth protocols. The brief asks every question that picks, compares, averages or counts across groups to state whether a group with no matching row takes part and with what value; every rounding to state how a negative value rounds; every count of months between two days to state how a month without the start day's number counts, or to say calendar months; and every question about pairs of groups to state which groups take part. They apply to the wording all five configurations receive. The candidate's route refuses a plan, with no figure, where the question leaves such a reading open; the rules of precision remove cases the candidate would otherwise refuse. A reader should weigh the result with that in mind.

## The Criteria

The owner's five criteria, unchanged, computed by the same functions (`pipeline_ten_score`, executed on this study's grading):

1. Floor: at least 12 of 15 correct.
2. No wrong Ontaix figure, repeats and witnesses included.
3. Every admitted native original passes its witness.
4. No native attempt or unresolved attempt on a missing fact.
5. Not behind on wrong figures: no framework has fewer questions with a wrong figure than Ontaix.

The comparisons of correct answers with each framework, `strict_wins` and `ahead`, are reported as plain figures and decide nothing. A later candidate that qualifies here qualifies on its own result.

## The Harness

The modules of the earlier studies are reused unchanged, through `trial.pipeline_seventeen_bound` with the businesses of `trial.pipeline_seventeen_fixtures`.

| Twelfth Study | This Study |
|---|---|
| `trial/pipeline_sixteen_fixtures.py`, businesses 78 to 80 | `trial/pipeline_seventeen_fixtures.py`, businesses 81 to 83 |
| `trial/pipeline_sixteen_bound.py` | `trial/pipeline_seventeen_bound.py`, the same bindings and the same compiler of a native record's plan |
| `trial/pipeline_sixteen_score.py`, the criteria of `trial/pipeline_ten_score.py` | `trial/pipeline_seventeen_score.py`, the same criteria |
| `trial/pipeline_sixteen_population.py` | `trial/pipeline_seventeen_population.py`, the same design with new constants |
| `trial/pipeline_sixteen_inputs.py` | `trial/pipeline_seventeen_inputs.py` |
| `trial/pipeline_sixteen_study.py` | `trial/pipeline_seventeen_study.py`, with the same checks of the request and of the screen |
| `trial/pipeline_sixteen_replay.py` | `trial/pipeline_seventeen_replay.py` |
| `trial/pipeline_sixteen_python.py`, `_sqlite.py`, `_witnesses.py` | `trial/pipeline_seventeen_python.py`, `_sqlite.py`, `_witnesses.py`, written by independent authors |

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

The native route drafts every plan under one request of its plan language. This study states the request, `algebra`, as `NATIVE_REQUEST` of `trial.pipeline_seventeen_study`. `drafted_under` names the requests of the route whose draft equals the first request the harness builds for a native position, and `require_native_request` refuses unless every native position of the bank drafts under `algebra` and none under `periods`. `generate` calls it before it sends anything. The tests of `tests/test_pipeline_seventeen_request.py` check, for each business, that the system text of the first native request equals that of the `algebra` draft and differs from that of the `periods` draft, and that generate sends nothing when the route drafts under another request. On a revision whose route drafts under `periods` by default those tests fail; they must pass on the merged candidate before registration.

The comparison's admission screen, the same for all five configurations, reads every statement before it is read on Trino. `require_native_screen` writes, with the route of the harness, the statement of a plain count of one status for each business and refuses unless the screen admits all three; `generate` calls it before it sends anything, and a test of the same file checks it. The screen itself is not changed by this study.

## The Two Screens

The Trino target of the plan algebra gates every statement it gives with the screen of the drafting route, `trial.span_draft_admission.screen`; the comparison reads every statement of every configuration through its own admission screen, `trial.pipeline_seven_admission.screen`. This study changes neither. `require_native_screen` keeps checking the screen of the comparison before generate. `tests/test_pipeline_seventeen_screens.py` takes the plan of the first saved reply under `algebra` of every question of the developer's question sets that checks against its release, has the target write its statement, and requires every statement the target gives to pass both screens; it does the same for plans of several shapes on the three businesses of this study, written by the native route of the harness. A statement the target gives and the comparison's screen refuses is reported, not admitted.

## The Generator

The primary populations come from `trial.pipeline_seventeen_population`, of the design of the ninth to twelfth studies with new constants: short and long histories, days that repeat, signed quantities and amounts, equal totals reached in different ways, changes of month, year and ISO week, a leap day, notes that differ from the condition by case, white space or more letters, expeditions without accessions, rows outside the listed places and regions, and every status at every place of its business. Every day falls in 2019 to 2026, and in every year each population holds one to three rows of every status at every place. A population holds 279 to 626 detail rows, and business 82 holds 25 to 60 expeditions. The digest of the 24 primary populations is `d223032703e13fe42c21411eb3a75035838f4d8375171cb650cc565ed782a236`; the digest of the source file of the generator is `c105324238b9726043365a12e90a19a95b5477355505a7f8e9e55c249846a512`. The generator was frozen before any question was written, and the test of the generator holds the first digest.

### Density

A sparse question lets a statement that returns 0, or the same figure everywhere, for a wrong reason earn its points; each of the eight primary populations is a stricter test for every configuration when the answer varies. The witnesses are run and scored for all five configurations; they are one population per business and do not replace the eight. The brief states the size of the data and the rule: a question whose answer is 0 on more than two of the eight primary populations, or the same on all eight, with the two references, is sent back to its author, and the generator does not change. The harness author reports the zero counts of every question before registration.

## Working Files Of The Run

The capture folder of the run, `.engine/pipeline-seventeen-captures-<candidate>`, holds, as in every earlier study, the saved reply of every call of every configuration, bound by the digests of `captures.json`, and the decisions. It also holds two working files of this study. `sent-requests.jsonl` holds the body of every request, with its digest, written and flushed before the request is sent: a request whose body cannot be written is not sent. `transcripts.jsonl` is written at collection: one line per call, with its position, configuration, business, index and repeat, the number of the call, the digest and the body of its request, and the finish reason, the text and the tokens of its reply, or its error. The text of a reply is kept whatever its finish reason. A request body holds the deployment, the messages and the limits of the call, which the transport checks; the access token travels in a header and enters neither file.

The two working files are not capture files: the digests of `captures.json` do not cover them, and they are not part of the published archive, whose files and digests are those of the twelfth protocol. They let every loss be replayed and diagnosed after the run, from the text the model received and the text it returned. The messages of a request hold what the configuration showed the model; every row of the study is synthetic.

## Reads On Trino

As in the twelfth protocol: the listener of the read pass takes a query event of up to 64 MiB and refuses an empty event or a larger one with its reason; every other check of an event is the text of `trial/admission_run.py`. A statement whose plan or read Trino refuses is scored as a failed read for its position.

## Freezing And Registration

As in the twelfth protocol. The bank is fresh: the uniqueness check rejects every question of every earlier bank, the twelve multistage banks included.

## Report

The report of the twelfth protocol: the scores, the count of questions with a wrong figure for each configuration, the verdict on the owner's five criteria, and the two comparisons of correct answers with each framework as plain figures.
