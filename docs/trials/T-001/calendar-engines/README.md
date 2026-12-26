# SQL execution across three engines

21 December 2026 in Paris. [Registered before execution](protocol.md).
We gave each client the same 513 previously tested Trino queries.
The PostgreSQL client adds a statement terminator. **All 1,026 new first reads and 1,026 reversed
repeats matched both independent references.** This is a portability
test of 36 authored SQL statements across 63 input populations.
It cannot measure how a framework interprets a question.

| Engine | First correct | Reverse order correct | Wrong / errors | First median / p95 | Reverse median / p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Trino 484, prior archive | 513 | Unmeasured | 0 / 0 | 72 / 191 ms | Unmeasured |
| DuckDB 2.0.1 | 513 | 513 | 0 / 0 | 5.74 / 10.07 ms | 5.87 / 10.57 ms |
| PostgreSQL 16.10 | 513 | 513 | 0 / 0 | 2.19 / 3.23 ms | 2.18 / 3.53 ms |

All new observations were valid single integers. All 513 results
per additional engine were stable in a fresh database after reversing
insertion order. The [original archive](../calendar-eligibility/README.md)
was never overwritten. There were no unanswerable requests or
provider calls in this study. Additional provider spend was zero.

We selected [DuckDB](https://duckdb.org/2025/02/10/window-catchup)
for embedded analytics and [PostgreSQL](https://www.postgresql.org/docs/16/sql-expressions.html)
for server execution. Both support calendar ranges over ordered data.
The measurements include different client paths. DuckDB runs in
process, PostgreSQL uses a local client over a Unix socket in an
isolated container and Trino used its separate network client.
No speed ranking or concurrency conclusion follows.

Each database received only the 4,722 approved synthetic input
rows over all populations. Four populations were empty. The
runner verified exact row contents, types and query digests before
grading, including dates, nulls, embedded whitespace and values
larger than the consecutive integer range of binary64. PostgreSQL
used a limited role for reads. DuckDB had external access disabled.
Pre-filtered imports cannot test either database's row security.

## Reproduction

The [runner](../../../../packages/engine/trial/calendar_engine_run.py)
uses an optional [DuckDB Python wheel](https://pypi.org/project/duckdb/2.0.1/)
under the MIT licence and a preinstalled postgres:16.10-bookworm image
under the PostgreSQL licence. No shipped dependency changed.
The Windows CPython 3.12 wheel digest was
`67a7dab509897ec1f1d46283783edb8fdc005f02fde6e263fb77a8a3bf7f1b85`.
The [evidence](controls.jsonl) stores the per-query hashes, typed
observations, errors and times. [Results](results.json) are
reproducible offline without either additional engine.

Run from packages/engine.

```powershell
.venv/Scripts/python -B -m trial.calendar_engine_replay
.venv/Scripts/python -B -m pytest -q tests/test_calendar_engines.py tests/test_calendar_engine_replay.py
```
