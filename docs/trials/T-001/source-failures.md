# When source metadata is unavailable

20 December 2026, Paris. Trial T-001, US-141. This test covers error
handling in the selected native engine. It makes no provider requests.

**A failed read now stops discovery, the answerability check or drafting
with a short availability error.** Previously a database exception could
reach the engine's caller and identify an underlying table missing from a
view. A join failure already had a generic message, but the original
exception remained attached. Both named and inferred operational join
failures now drop the driver error from the exception chain.

## What we reproduced

We used a real in-memory SQLite view over a synthetic three-row table.
The same native engine instance handled each failure and its subsequent
recovery. Each row in the table below spans three operations, discovery,
answerability and drafting.

| Source condition | Driver code | Outcomes |
|---|---|---|
| The view exists before its backing table | SQLITE_ERROR | All three stopped at metadata. All three succeeded after the table was created. |
| The backing table disappears after the column read | SQLITE_ERROR | All three stopped at the profile. All three succeeded after recreation. |
| SQLite denies a read of the underlying column | SQLITE_AUTH | All three stopped after the first denial without a profile or retry. |

The tests check the actual driver code on each failure and record calls
across the boundary. None of the nine failed requests called a model or
planner. On the six recovered requests the engine fetched both metadata
and profiles again. Discovery used no concept targets. The other tests
used a recording model and planner to verify the call counts. They do
not establish model quality or demonstrate production permissions.

We then let metadata succeed and denied the subsequent profile read.
For each operation we alternated failure and restored access 25 times,
using the same engine and connection with statement caching off. All
75 denials produced SQLITE_AUTH with no additional model or planning
calls. All 75 follow-up requests read both stages again and succeeded.

## Related checks

- A narrow example reader that raises a timeout, permission error or
  availability error stops the request. The engine cannot reuse a
  previous hint or retry with a wider profile. Invalid optional counts
  still omit examples as in the [prior check](profile-examples/README.md).
- A table iterator that fails after one item cannot supply a partial
  catalog. The engine requires ordinary tuples for metadata columns
  and keys. It rejects custom tuple iterators for profile fields and
  examples before using their contents. It checks the reference, field names,
  types and keys even on copies made without validation. An asynchronous
  cancellation still propagates.
- Invalid relationship counts remain distinct from an operational
  failure. An inconclusive optional check can still be skipped. An
  unavailable reader stops discovery. A relationship check can occur
  after the model has already proposed bindings.
- The checks cover exception messages, formatted tracebacks and links to
  earlier exceptions at the engine interface. They do not inspect logs
  inside database drivers or establish how a deployed service reports
  failures.

Run the regressions from `packages/engine` in the locked development
environment.

```text
python -m pytest -q tests/test_source_failures.py tests/test_join_integrity.py tests/test_draft_hints.py
```
