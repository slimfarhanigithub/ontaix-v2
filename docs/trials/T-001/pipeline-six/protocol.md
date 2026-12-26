# Second Blind Comparison Of Multistage Analytics

26 December 2026 in Paris. This study repeats the [first protocol](../pipeline-five/protocol.md) on a fresh independent bank. Every rule of that protocol applies as written: the primary outcome, the 90 positions, the scoring, the independent inputs, the model conditions, the Trino controls, the witness rule, the registration before any model dispatch, the private dispatch marker and the ban on resending. Read that protocol first. This page states the one difference and names the files of this study.

## The One Difference

The native arm calls the span candidate path, [span_evidence_choice_path](../../../../packages/engine/trial/span_evidence_choice_path.py), where the first study called the staged path. Nothing else differs between the two studies.

The meaning of each native check is the one of the first study:

- The request of a position is the one request the candidate path builds from the question and the release. It carries no other question, no row and no target.
- A calculation is admitted only when the candidate path decides the reply as a calculation and its typed program reproduces the same statement. The audit recompiles the stored typed plan with the staged compiler of the trial and requires the same statement that Trino reads.
- A named missing fact counts as a named refusal, with one name and no attempt.
- Every other reply earns zero: a skip, a reply outside the offered grammar, a written statement, an incomplete reply.
- A position is outside the release only when two things hold: the question has a word in the position of a place that the release does not list, and the candidate path offers only the skip for it. Such a position is kept, admits neither a calculation nor a named refusal, and earns zero.
- A question about the whole of the released places, such as "the whole network" or "the entire network", is not outside the release. The candidate path offers its calculation, and the position is decided, audited and scored as any other.

## What The First Protocol Requires Of A New Study

These points apply the first protocol to this study. They change none of its rules.

- The bank is fresh. The uniqueness check rejects every question of every earlier bank, the [first multistage bank](../pipeline-five/questions.json) included.
- The eight primary populations per business are new. They come from the [generator of this study](../../../../packages/engine/trial/pipeline_six_population.py).
- This page, the native path, the [comparison](../../../../packages/engine/trial/pipeline_six.py), the generator and the [eligibility criteria](../../../../packages/engine/trial/paired_screen.py) are frozen in one clean commit before any author is briefed.
- The authors receive the [authoring brief](authoring.md) and nothing else.
- The [previous result](../pipeline-five/results.md) is preserved and its replay keeps passing.

## Files Of This Study

| First study | This study |
|---|---|
| `trial/pipeline_five.py` | `trial/pipeline_six.py` |
| `trial/pipeline_inputs.py` | `trial/pipeline_six_inputs.py` |
| `trial/pipeline_study.py` | `trial/pipeline_six_study.py` |
| `trial/pipeline_audit.py` | `trial/pipeline_six_audit.py` |
| `trial/pipeline_replay.py` | `trial/pipeline_six_replay.py` |
| `trial/pipeline_population.py` | `trial/pipeline_six_population.py` |
| `trial/pipeline_python.py` | `trial/pipeline_six_python.py`, written by an author |
| `trial/pipeline_sqlite.py` | `trial/pipeline_six_sqlite.py`, written by another author |
| `trial/pipeline_counterexamples.py` | `trial/pipeline_six_witnesses.py`, written by a third author |
| `trial/stage_path.py` as the native path | `trial/span_evidence_choice_path.py` as the native path |
