# Transfer check for the English operation selector

21 December 2026 in Paris. **Two of eight numerical requests passed.**
Both choices were correct across eleven inputs. Six legitimate requests
stopped before the model ran. This version should remain outside Ask.

The [protocol](protocol.md) and selector were frozen at 7c52956. The
author knew the available operations and had no access to the candidate.
Commit 5976962 fixed the [bank](questions.json) before inference.
Python and SQLite agreed on all 88 target values. These calculations
verify each operation. The author supplied its English interpretation.
This targeted test cannot improve or replace the
[combined five-way score](../combined-five/README.md).

## Results

| Request | Recorded outcome |
|---|---|
| Minimum rework quantity per lot | Correct on all eleven populations |
| Maximum loading quantity per consignment | Withheld |
| Longest relocation per bike | Withheld |
| Minimum inspected quantity per consignment | Withheld |
| Lots across multiple kilns | Incorrectly identified “lots went” as missing |
| Maximum station-day minutes | Correct on all eleven populations |
| Held entries after booking | Withheld |
| Parents without visible details | Incorrectly identified “are missing” as a subject |
| Missing energy consumption | Withheld without a named fact |
| Missing rider IDs | Correctly identified the missing subject |
| Two unsupported restrictions | Both withheld without an answer |

The two eligible requests each made one constrained call to the pinned
4B model, taking 11.70 and 9.42 seconds. Both were followed by
authorized reads. All 22 reads matched. No hidden target was used for
routing. The [decisions](decisions.json), [event log](controls.jsonl)
and [results](results.json) account for all twelve questions and 331
unique events. The local coordinator stopped. No hosted cost.
A reporting script failed when printing the digest after saving the
decisions. An offline reconstruction from the captured requests
confirmed every entry and the hash. There were no repeat calls.

## What changed

The [optional English path](../../../../packages/engine/ontaix_engine/analytics/entity_terms.py)
checks compound subjects, status forms, ranking fields and explicit
sign instructions. Output is limited to release-specific keys or skip.
In regressions it caught the prior rider, kiln operator and pallet
substitutions without flagging any of 24 answerable questions. It also
accepted all five previously correct model choices in a fixed replay.
These gains did not generalize to the new phrasing.

Independent review found residual risks including mixed status labels,
ambiguous waiting time, month restrictions, ten or more entries and
relative week offsets. The selector can omit a qualification even when
the SQL is structurally safe. Keep all of these as development problems.
Future work should distinguish an unparsed question from evidence of
a missing field, check the operation against explicit catalog facts,
and preserve the ability to seek clarification when evidence is weak.

Run the exact replay and negative tests from `packages/engine`.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_term_study.py tests/test_entity_terms.py
```

## Scope regressions

After the study, independent review found requests where a valid
operation would lose a restriction. The active selector checks
thresholds against each operation. A two-location condition cannot
authorize an unrestricted daily total. Mixed status codes, the
tested dates and time offsets, and qualified units such as repair
minutes now stop the proposal. Two incomplete count phrases now
lead to clarification without naming a fictitious missing field.

The [70 scope tests](../../../../packages/engine/tests/test_measure_scope.py)
include positive controls. In particular, both previously accepted
choices survive with fixed responses. The original study still
uses its frozen selection rules and reproduces all 12 decisions.
These are offline regressions. The stored questions, outcomes and
reads have no new credit. No model or database was called for
this change.

The checks cover a limited English vocabulary. They can refuse a
valid paraphrase and miss an unrecognized restriction. A proposal
still requires review. This code is outside the default Ask path
and has no authority to read data.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_measure_scope.py tests/test_term_study.py tests/test_entity_terms.py
```
