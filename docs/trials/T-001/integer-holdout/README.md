# Integer comparison preparation

21 December 2026 in Paris. Candidate and [rules](../precise-integers/prospective.md)
frozen at **bd6c00a** before question writing. No provider dispatch,
execution of proposals or accuracy result for this study yet.

Three independent writers received one release each and wrote
[33 questions](questions.json). Two further independent authors
implemented [Python](../../../../packages/engine/trial/integer_reference.py)
and [SQLite](references.json) references. A separate data author built
[18 deterministic inputs](../../../../packages/engine/trial/integer_population.py).
The authors of the data and references saw only the task rules, releases
and questions. Independent review found no material ambiguity. All 162
numerical reference pairs agreed. Each numerical answer had at least
four distinct values over the six populations.

| Release | Empty | Sparse | Boundaries | Signed dates and ties | Dense | Further stress |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 38 Kiln steps | 0 | 4 | 11 | 17 | 360 | 237 |
| 39 Consignments / entries | 0 / 0 | 3 / 3 | 8 / 36 | 7 / 10 | 54 / 360 | 70 / 237 |
| 40 Bicycle sessions | 0 | 4 | 17 | 20 | 360 | 237 |

These are projected counts. The raw populations include excluded
locations and, for consignments, inaccessible parents, their entries
and orphans. Verify the complete projected rows on the isolated source
before dispatch and again when reading.

The same 33 opportunities per path yield 31 initial request templates
and two zero-call prechecks per path. Cobalt and Calder should be scored
by kiln and quay respectively. Museum has no explicit location field
in the question and must reach the provider. The
[reference module](../../../../packages/engine/trial/integer_truth.py)
fixes the exact refusal terms, including plural forms, and verifies
the full fixture and answer fingerprint. Test the
terms only on a validated refusal after excluding any attempted proposal.
The three repeats per path are 38-05, 39-01 and 40-01.

All 102 real templates were regenerated offline and matched the pinned
digest. Serialized lengths were 5,522 to 6,692 bytes. This is a byte
check only. Preserve the registered token, price and reservation limits.

From packages/engine, run the following in the trial environment.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_integer_holdout.py
.venv/Scripts/python -B -c "from trial.integer_truth import verify_inputs; verify_inputs()"
.venv/Scripts/python -B -c "from trial.integer_requests import verify_templates, schedule; verify_templates(schedule())"
```

Before paid calls the comparison still needs strict shared capture
and replay for both SQL and window responses, cost reservations,
verified source setup and a pinned dispatch manifest. No assumption
about a future score follows from the reference agreement.
