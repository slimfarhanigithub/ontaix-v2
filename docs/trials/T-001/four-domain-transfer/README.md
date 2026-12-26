# Four-domain transfer on additional rows

21 December 2026 in Paris. This is a regression on previously seen
questions. Native remains at 46/64 on the extra inputs. There is
**no new blind result**. The first-pass decisions reproduced the
pattern in the [original trial](../scoped-holdout/README.md).
The [protocol](protocol.md) was frozen before the transfer reads.

## Full denominator

Each path has 64 supported first attempts, 16 unavailable requests
and eight supported repeats. A supported attempt must give the right
integer on all three populations. These are row-level tests of the
same questions. The 192 numerical checks per path are dependent.

| Path | Correct of 64 | Wrong number | Blocked | False refusal | Plan failed | Correct gaps | False acceptances |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 46 | 1 | 16 | 1 | 0 | 16 | 0 |
| LangChain | 38 | 1 | 23 | 0 | 2 | 16 | 0 |
| LlamaIndex | 37 | 1 | 26 | 0 | 0 | 16 | 0 |

All first-pass outcomes are identical with the older compiler and
the optional concise compiler with entity ranking. All 78 vetoes
including repeats remain vetoes. Discarded drafts were unavailable.
No authored substitute was scored. All 48 gap outcomes come from the
original model responses or prechecks. There were no new model calls.
The latest guide and possible new proposal choices were untested.

| Path | Correct first checks of 192 | Wrong figures | Blocked | Refused | Planning failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 140 | 1 | 48 | 3 | 0 |
| LangChain | 115 | 2 | 69 | 0 | 6 |
| LlamaIndex | 113 | 1 | 78 | 0 | 0 |

## Repeats and stability

| Path | Correct repeats of 8, archived → candidate | Wrong repeats | Blocked repeats | Identical verdict and rows in candidate | Both numeric | Same numbers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | 3 → 4 | 1 → 0 | 4 | 5 | 3 | 3 |
| LangChain | 3 → 3 | 1 → 1 | 4 | 5 | 3 | 2 |
| LlamaIndex | 3 → 3 | 0 → 0 | 5 | 8 | 3 | 3 |

An unchanged veto can inflate apparent stability. Two native, three
LangChain and five LlamaIndex pairs were blocked twice. No path
returned figures twice for more than three of the eight pairs.

## Where the numbers fail

* **34-05.** The expected three-day totals are 0, −73 and −36 cents.
  Native and LlamaIndex returned 0, −73 and 0. LangChain returned
  three zeros. The archived statements restrict eligibility by
  activity or score. The task requires every observed end date,
  including those with no qualifying volume. The existing typed
  [window operation](../precise-integers/README.md) represents that
  distinction. This run gave it no credit for a free-form SQL draft.
* **34-04.** The expected whole percentages are 0, 11 and 0.
  Two repeat statements returned 10 on the middle input.
  The candidate corrected the native repeat with exact counts.
  The LangChain repeat still averaged a decimal indicator before
  scaling inside a zero fallback. Test an exact, null-preserving
  rewrite for this pattern. Never silently remove a real filter.
* **34-00 and 36-10.** Trino returned NOT_SUPPORTED on both LangChain
  plans for each population. Neither went to execution.
* **36-14.** The native refusal remains a miss. All three targets
  happen to be zero. Substituting a zero for a refusal is unsafe.

## Evidence and limits

The [independent references](../../../../packages/engine/trial/transfer_reference.py)
agreed across all 240 inputs including unsupported questions.
The historical SQLite calculation for 36-19 promoted an overflowing
integer product to [floating point](https://www.sqlite.org/lang_expr.html)
and returned 200.5 on input 8. The corrected calculation compares
all depot pairs with exact integer division and remainder. Python
computes the spread with rational extrema. Both give 200. All four
domains also matched the original answers on five prior populations
each. The old references and grades are unchanged.

The [attempt register](../../../../packages/engine/trial/transfer_study.py)
retains 264 opportunities, 137 available SQL drafts and two changed
statements. All reads used isolated Trino 484, synthetic data and
the scoped identity. There were 417 evaluations across 12 populations.
The [archive](controls.jsonl) contains 1,456 distinct events including
setup and planning. There were 405 correct figures, six wrong figures
and six failed plans. No nulls, invalid cells or execution errors.
The isolated coordinator stopped. Incremental model spend was zero.

Across the 411 executed statements the median read was 100 ms and p95
was 228 ms. Candidate read medians and p95 were 100 and 210 ms for
native, 102 and 238 ms for LangChain, and 98 and 233 ms for LlamaIndex.
The shared execution path excludes model, framework, setup and planning
time. These figures cannot rank end-to-end speed. See the [complete
results](results.json) for the per-attempt cells and both versions.

From packages/engine, replay offline with the following commands.

```powershell
.venv/Scripts/python -B -m pytest -q tests/test_transfer_study.py tests/test_transfer_replay.py
.venv/Scripts/python -B -m trial.transfer_replay
```
