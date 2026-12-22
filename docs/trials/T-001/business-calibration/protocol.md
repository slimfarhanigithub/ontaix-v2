# Selection using released business measures

22 December 2026 in Paris. This native-only development pass keeps
the [earlier screen](../mention-calibration/protocol.md), the same
two known banks, every original calculation, missing fact and repeat
in the same order, and all prior scores. Freeze the [39 requests](requests.json)
and source identities before inference. No new blind or peer score.

## What changes

The last [native study](../mention-calibration/results.md) found the
model chose an event count in 30 of 39 positions. This time the
[adapter](../../../../packages/engine/trial/business_output.py)
shows all six business measures with their actual released names,
places the original question at the end in plain text and offers a
different decision when no supported typed interpretation exists.
The adapter gives the model no outcomes, formula examples or data.

Where the readers can bind every condition, ask the model to choose
one of the six possible measures independently. The prompt does not
identify which choice will pass. If a necessary fact is absent,
request its name. An empty name means abstention. With no unique typed
candidate, the response form allows only a name or abstention. This
changes routing, prompt and labels together. Differences cannot be
attributed to wording alone. Count any answer attempt on missing facts
even if invalid or blocked, and withhold the query. Verify a selected
measure through the original typed plan and authorization checks.
No model text enters a statement.

As observed before inference, 26 of 30 original calculations have a
candidate. The others are three multistage rankings and an unlinked
event synonym. None of the six missing facts has a candidate. The
decision form therefore limits the opportunity for false acceptance
on these questions. The original exact reason matcher and span guard
remain in force. Independent review found no shared accepted phrase for
the first repair-order approval question. The observed ceiling on these
known cases is 26 calculations and five named refusals.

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
