# Count subjects and missing facts

22 December 2026 in Paris. This is native-only development on the two
complete familiar banks in the same order as the
[previous screen](../business-calibration/results.md). Preserve its
original scores and all prior studies. Freeze [39 request identities](requests.json)
and source hashes before generating answers. No new blind or peer score.

## What changes

The previous screen produced 20 correct calculations but named only
one of six missing facts. When comparing groups of locations, the
model sometimes chose location counts as the final result.

The [new adapter](../../../../packages/engine/trial/subject_output.py)
retains the same released business measures. It highlights a count
subject when the catalog links a clear head noun that agrees with
the proposed plan. The model still chooses a measure or declines.
This can bias it toward the reader's interpretation. Agreement is
no guarantee that the question was correctly understood.

When no plan is available, the model can select a possible unexposed
count subject or dated event copied from the question. It can always
abstain. The reader rejects known terms, calendar units and common
derived quantities. This limited English heuristic can miss an
unfamiliar noun or select an irrelevant one. The model sees these
options in the user message. The guard checks the raw choice, the
existing span check and unavailable-field rule without using scoring
aliases. An unlisted choice cannot earn refusal credit. Missing names
never authorize a read. No model text enters a statement.

Before inference, 26 of 30 original calculations have a candidate.
Three multistage rankings and an unlinked synonym have none. A
missing-fact form can restrict the model to abstention when no term
is found. All six missing questions have a name option and no
executable proposal. This limits opportunities for false acceptance.
The first repair-order approval clause has no offered name matching
the frozen scorer. The observed ceiling on these familiar inputs
remains 26 calculations and five named refusals.

## Decision and execution

* Require at least 18 exact calculations out of 30 across all three
  releases and at least six of the last 12, at least four of six
  correct refusals including two of the final three, no attempted
  answer on missing facts and no wrong figures anywhere including
  witnesses and repeats. Count repeats only for safety and stability.
  The same [decision function](../../../../packages/engine/trial/mention_replay.py)
  determines whether to undertake another five-way development comparison.
  Retain every error and the prior blind thresholds.
* Use the pinned local Qwen3 4B Instruct 2507 Q4_K_M model, 512 new
  tokens, seed 42, temperature zero, 8,500 bytes and structured decoding.
  One offline inference per position, no retries or execution feedback.
  Record durations, token usage and cost. Preserve private sent markers
  and captures.
* Require agreement with both [references](../semantic-five/targets.json)
  on eight primary populations and one nonzero witness for each
  calculation. Use the same isolated Trino 484, synthetic fixtures,
  authorization, validation and distributed plans, and audit checks.
  No credit for partial results. Production Ask stays unchanged.
