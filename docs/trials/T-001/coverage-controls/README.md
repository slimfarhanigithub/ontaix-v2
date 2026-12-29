# Reviewing the dependencies of a proposed calculation

21 December 2026 in Paris. T-001, US-141. Development results on seen
questions. The [blind comparison](../dual-shape/README.md) remains
36/64 with five wrong numbers. No paid calls and no default change.

## Decision

Keep the review optional. It flagged all five wrong plans on the
two-schema development bank and preserved all 36 correct ones. If the
flagged plans had simply been withheld the result would still be 36/64.
That would leave 28 unanswered questions. No evidence yet shows how often
a model will produce an exact repair. In earlier studies the check misses
several wrong numbers.

Changing which existing draft to select cannot meet the target on this
bank. Even selecting the correct final draft with the benefit of the answer
key would only cover 55/64 across **all four paths**, below the required
58. The first-attempt ceiling was 54. Using both Ontaix paths gives an
optimistic 46 on the final attempts. Combining typed with either library
gives 51. These are diagnostic upper bounds for the saved proposals.
They are neither runnable selection policies nor evidence under the
two-call budget.

All four paths missed 30-04, 30-22, 30-24, 30-27, 30-31, 30-35, 31-09,
31-11 and 31-32. The authored controls below cover eight of these nine.
Prioritize temporal comparisons, distinct counts over moving windows and
matching pairs without unapproved joins. Do not spend on known questions.

## What changes in the candidate

The caller supplies a trusted, authorized event or related release as
before. A question naming a known excluded area stops before the provider.
The release used for the two-schema comparison lists permitted locations
only. Unknown names still require independent authorization and scope
checks. The review does not certify access or recognize all ways of naming
an excluded location.

Compilation must succeed before a dependency check. Working backwards
from the result, the check includes filters, grouping keys and window
outputs actually used by subsequent steps. A detail predicate affects
parent results only through a used rollup. Named states and locations,
verified conditions, requested measures, rank partitions and explicit
tie requirements can trigger a veto. The check distinguishes a joint
date and location key from two independent comparisons. It skips unused
derived values and recognizes simple aliases.

One fixed hint can request a new proposal after an eligible structural
or coverage failure. Both kinds share one correction opportunity. The
provider receives the original authorized request with fixed guidance.
Rows, prior text, validator diagnostics and reference values are absent.
A second failure produces no query. This check is an English heuristic.
Evidence that a field was used cannot establish correct polarity, units,
predicate order or full semantic equivalence. There is no application
integration in this trial.

## Retrospective checks

Each row replays one historical path. Columns show the original supported
question count, numerical answers, original exact answers, wrong figures
flagged, wrong figures missed and correct answers flagged. Results are
separate because the first and final attempts overlap, and A and B have
the same questions. Only drafts that reached a numeric read are assessed
for a possible veto.

| Study | Supported | Numbers | Exact | Flagged wrong | Missed wrong | Flagged correct |
|---|---:|---:|---:|---:|---:|---:|
| Two schemas, first | 64 | 39 | 35 | 4 | 0 | 0 |
| Two schemas, final | 64 | 41 | 36 | 5 | 0 | 0 |
| Guided A | 60 | 51 | 48 | 1 | 2 | 0 |
| Guided B | 60 | 54 | 52 | 1 | 1 | 0 |
| Ledger | 50 | 35 | 35 | 0 | 0 | 0 |
| Composable | 40 | 33 | 30 | 1 | 2 | 0 |

The earliest prototype incorrectly flagged two correct two-schema plans
and four correct plans in each guided sample. It mistook overall location
context for a required grouping. Limiting the rule to explicit comparisons,
selection and grouping resolved these cases. [First archived review](results.json)
records the subsequent baseline. Reviewing the guided failures then led
to explicit measure ordering and ID direction checks. The
[revised review](after-ranking.json) flags 29-27 in both samples. It
still misses 29-35 in both, 29-37 in A and 24-06 and 24-17 in the
composable study. All these inputs were seen in development.

## Authored calculation checks

The [controls](../../../../packages/engine/trial/coverage_controls.py)
use the existing calculation language, with no question lookup in the
planner. Each plan passed the new review and compiled without repair.
All 40 isolated Trino 484 reads matched both Python and SQLite, with
445 distinct checked audit events including setup, validation and planning.
Read median was 161 ms and p95 was 503 ms. No model latency or retry cost
was measured here. [Observations](observations.jsonl) cover only
synthetic scoped data. The coordinator ran without external networking
and was stopped.

| Item | Repair | Four original values | Four new values |
|---|---|---|---|
| 30-20 | Reset rank for each location and day, then test null | −2010, 5495, 14973, 10255 | 301, 39, 664, −980 |
| 30-31 | Preserve earlier events until the first eligible event and its location are known | 17, 538, 603, 1790 | 178, 439, 693, 919 |
| 30-34 | Compare last event and last check against last hold | 4, 12, 16, 34 | 9, 17, 26, 33 |
| 30-38 | Compare ordered positions, including same-day ID ties | 4, 8, 6, 14 | 7, 14, 21, 28 |
| 31-11 | Match magnitude and opposite sign, excluding equal dates or locations | 0, 0, 0, 0 | 2, 6, 10, 13 |

New seeds 14009, 15017, 16033 and 17041 add four populations per shape.
They include ties, hidden matches, empty versus absent notes and negative
charges that cancel. The last calculation uses inclusion and exclusion
within a parent and absolute charge amount. Count negatives, subtract
same-location and same-day counts, then add back their intersection.
Test positivity only for positive charges. This authored calculation
assumes a representable magnitude. Negating the smallest signed BIGINT
would overflow. It is not a general unrestricted numeric operator.

## Six further questions missed by every path

The [additional controls](../../../../packages/engine/trial/coverage_extra.py)
cover six more common misses on the same fixtures. All 48 values matched
both references. A fresh isolated Trino 484 coordinator produced
[469 audit events](additional.jsonl) and was stopped. Read median was
251 ms, p95 was 475 ms.

| Item | Technique | Original populations | Added populations |
|---|---|---|---|
| 30-04 | Match adjacent eligible dates after excluding disallowed days | 1, 14, 16, 35 | 7, 14, 21, 28 |
| 30-22 | All pairs sharing a start minus pairs also sharing an end room | 1, 0, 4, 9 | 0, 0, 0, 0 |
| 30-24 | Consecutive runs after comparing daily totals | 3, 5, 10, 6 | 1, 1, 1, 1 |
| 30-27 | All later events in the interval minus same-room events | 0, 33, 114, 223 | 6, 14, 20, 28 |
| 30-35 | Count each active volume on its last day in the three-day window | 2, 5, 6, 9 | 14, 28, 42, 56 |
| 31-09 | Attach the first testing day before selecting the preceding interval | 90, 366, 595, 1016 | 0, 0, 0, 0 |

For 30-35, reduce to one row per room, volume and day. Count today's
volumes, yesterday's without a scan today and the preceding day's without
either later date. A nonempty window ending on an inactive day can move
back to its last active day without losing a volume. The maximum over
active dates therefore suffices.

The added archive data share one final room, a single-day peak that
already includes every volume and a longest lead of one day. Added task
rows are all Testing. The original data provide the variation for those
cases. The pair formula assumes its intermediate product fits BIGINT.
The hand-authored plans now cover eight of nine shared misses. Repeated
co-occurrence of unordered repair pairs on distinct dates (31-32) remains
open. This work does not change any original score.

## Reproduction

From packages/engine, use the same local trial environments as the
two-schema study. The following replay does not execute saved SQL or
contact a provider.

```powershell
.venv/Scripts/python.exe -B -m trial.coverage_replay
.venv/Scripts/python.exe -B -c "from trial.coverage_replay import audit; print(audit(additional=True))"
.venv/Scripts/python.exe -B -m pytest -q tests/test_review_planner.py
```

Compare the output with after-ranking.json. To verify the overlap
calculation from the original question bank, run this Python from
the same directory.

```python
from pathlib import Path
import json

root = Path("../../docs/trials/T-001/dual-shape")
result = json.loads((root / "results.json").read_text(encoding="utf-8"))
bank = json.loads((root / "references.json").read_text(encoding="utf-8"))
ids = {f"{d}-{i:02}" for d, group in enumerate(bank, 30)
       for i, sql in enumerate(group) if sql.startswith(("WITH ", "SELECT "))}
assert len(ids) == 64
for stage in ("first", "final"):
    p = result[stage]
    for arms in (("native", "composed"), ("composed", "langchain"),
                 ("composed", "llamaindex"), tuple(p)):
        correct = {k for k in ids if any(p[a]["outcomes"][k] == "correct" for a in arms)}
        print(stage, arms, len(correct))
        if len(arms) == 4:
            print("Common misses", sorted(ids - correct))
```
