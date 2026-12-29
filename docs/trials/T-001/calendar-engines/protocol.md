# Protocol for the additional SQL engines

21 December 2026 in Paris. Freeze before any answer reads. Compare
execution portability only. Use DuckDB 2.0.1 and PostgreSQL 16.10
as independent implementations against the single archived Trino
484 pass. Reuse the complete [calendar registration](../calendar-eligibility/protocol.md).
No provider calls, model changes, translation, dropped statement,
answer repair or retry.

## Inputs and comparison

Match all 63 populations, 4,722 visible rows, 36 distinct statements
and 513 assigned cases. Require the exact archived SQL, views of the
same visible fields and data and both independent reference answers.
Use the same catalog and schema names. Check every ordered input row
after loading, including nulls, dates, control characters, signed
amounts, empty sets and values beyond exact floating point integers.
One execution per case per pass. The second pass starts a fresh
database and reverses the insertion order of every population.

Keep only previously approved synthetic rows in each test database.
Disable external access on the embedded engine. Isolate PostgreSQL
from the network with no host volumes, create a restricted reader and
check its role and visible data. Neither tests authorization against
hidden rows. Reject setup discrepancies. Preserve all earlier data.

## Outcome

Report each engine separately. Count every assigned case in each
pass, including invalid shape, null, syntax or runtime error and wrong
number. Only one exact integer matching the target passes. Never
round a floating point result. Require all 513 first observations,
all 513 repeats and stable exact answers before reporting a pass.
Show differences and unsupported statements. The archived Trino
run has no repeat. No missing or refused language requests exist
in these authored controls. Keep the 81 earlier model answers and
seven mistakes separate.

Measure time around the client execution and fetch of one answer.
Exclude setup and input verification. Report median and p95 without
ranking speed across clients. Retain the query and source digests,
outcomes, exact integer results, timings and engine versions.
No deployment, model credit, leadership claim or release decision.

Pinned setup, statements, input and answer digest

`f691db6db71bdc94e57cb49f59cc67d3471a3a5e2842fb718048efcd22d7aefc`

Pinned Trino observations

`57a5e719b422b95ea6aab13f033bcc3f0a9093a538fa52d2cf9eee49e60f5c99`
