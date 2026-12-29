# Validating profile examples once per observation

20 December 2026, Paris. T-001, US-141. This change is in the selected
native implementation. It does not change the deployment or the prompt
instructions.

## The defect

A reader can supply an invalid in-memory profile, for instance through
a model copy that skipped validation. The draft and answerability paths
could then convert a single string containing ABC into three separate
examples. A list nested in an example could raise a type error. A Boolean
count could pass as the integer one. Discovery also accepted some
malformed example collections. This was reproduced locally. We found no
evidence that a connector supplied such a profile in an archived run.

The native engine now checks the original count types, range,
sample container, individual values and uniqueness before a value can appear in the model
context. A field with ambiguous casing or inconsistent evidence supplies
no examples. Other valid fields in that observation remain available.
If the table cannot be identified or a column has no reliable identity,
the whole observation is omitted from the question. Discovery still
requires a complete inventory and stops before the model on invalid
evidence. The index lives for the current observation only. No examples
are carried between questions.

In the initial regression run 20 of 21 new tests failed. The unchanged
case concerned a Boolean table size. Review found six additional failing cases involving blank names and
padded aliases in profiles and four failures involving live metadata,
including a join endpoint. An alias alone cannot grant an exact
binding. All 32 cases now pass. An independent
review also checked 500 generated valid inventories and 500 variants
with colliding names. Valid outputs agreed and the ambiguous examples
were withheld. These are boundary tests, separate from connector tests
and independent of the historical discovery and drafting scores.

## Cost of collecting examples

The earlier implementation searched the full field list once per requested
column. The selected engine now indexes fields by case-folded name and
still requires exact metadata for inclusion. We measured only the time
to collect the hints from an already available in-memory profile. The
clock excludes the database, provider, construction of the profile and
formatting the catalog. No client data or model calls were used.

| Fields | Previous median / maximum ms | Indexed median / maximum ms | Faster pairs /32 |
|---:|---:|---:|---:|
| 4 | 0.02925 / 0.0601 | 0.0356 / 0.1039 | 3 |
| 48 | 0.1735 / 0.2403 | 0.17055 / 0.2288 | 27 |
| 384 | 5.34835 / 9.9192 | 1.3156 / 3.8686 | 32 |
| 1,536 | 118.0964 / 159.0030 | 5.43115 / 8.5522 | 32 |

The four-field median and maximum both increased. The improvement on the wide cases does not establish an
end-to-end latency improvement. A separate preliminary run in different
processes gave medians of 0.0183 to 0.0207 ms for four fields and 116.4786
to 5.5125 ms for 1,536 fields. Use the paired run for the comparison.

[Final pairs](final.jsonl) are in nanoseconds, previous implementation
then current. We measured the method from `d21a8b9` and the revised
one in the same Python 3.12 process with `perf_counter_ns`. Execution
order alternated, starting with the previous method. Two warm-up pairs
preceded 32 recorded pairs per width. The [first paired run](lookup.jsonl)
predated the extra checks for blank and padded names. Four fields were
also slower there, and at 48 fields the maximum rose to 1.5209 ms.

The input was one table of 1,000 filled rows with one bound property
per VARCHAR field. Each field had two examples, its zero-based index
as decimal text and the string 000. Python's Random with seed 7731
shuffled each profile before both methods saw it. Every result was
checked against the expected values. The rendered catalog texts matched
byte for byte at each width. The archive stores their sizes and hashes.
Run `python -m pytest -q tests/test_profile_examples.py tests/test_draft_hints.py`
from `packages/engine` for the functional regressions.
