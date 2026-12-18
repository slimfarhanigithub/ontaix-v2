# Trial T-002: Trino Federation

The reproducible run of trial T-002: Trino 484 in front of the data sources of the reference data, the conformance set through each route, limits, cancellation and the plan check. The report is `docs/trials/T-002-trino.md`; the measures of the last run are in `results/measures.json`.

## Run

The trial has its own stack, the compose project `ontaix-t002`: its own copy of the reference data, in its own volumes, on its own host ports (`deploy/compose/trial-t002.env`), so that no other work on the machine reloads the data while it measures. From the repository root, with `deploy/compose/.env` in place (copied from `.env.example`, passwords set):

```text
T002="-f deploy/compose/trial-t002.yaml --env-file deploy/compose/.env --env-file deploy/compose/trial-t002.env"
docker compose $T002 run --rm --build refdata-load
docker compose $T002 --profile trial-t002 up -d --wait trino
cd tests/trials/t002
uv sync
uv run pytest
uv run python -m trial.report
cd ../../..
docker compose $T002 --profile trial-t002 down
```

`down` keeps the volumes. A run takes about ten minutes. It rewrites `results/measures.json`; a run of one module rewrites only the sections that module measures. `trial.report` prints the tables of the report from that file. The session fails if the reference data is reloaded while it runs (its load markers are read at the start and at the end).

## What Runs

| Module | Measures |
|---|---|
| `tests/test_conformance.py` | Each case of `trial/conformance.py` through Trino's planner, pass-through and the source directly: equal results, what is pushed down, rows moved from the source, time (median of three) |
| `tests/test_plan_check.py` | Refusal from the plan alone, with no row read at a source; admission within the limit; estimated rows against rows moved; one statement at the source |
| `tests/test_limits.py` | Statement timeout at the source and in Trino, row limit on both routes, concurrent queries per data source (resource groups) |
| `tests/test_cancellation.py` | A killed query stops on the source; Pause of a data source |
| `tests/test_postgresql_parallel.py` | Parallel workers of PostgreSQL on the direct route and on pass-through |
| `tests/test_read_only.py` | Every write through Trino refused, on both routes |

## TPC-H

Tests marked `tpch` read the TPC-H data of the reference data (`tpch`, lineitem 6,001,215 rows). TPC-H is generated under the TPC End User License Agreement: its figures are not comparable to TPC results and are for internal use only. They run only on machines the team controls; with the environment variable `CI` set they are skipped. `uv run pytest -m "not tpch"` leaves them out.

## Licences

| Component | Licence | Source, read 2026-12-17 |
|---|---|---|
| `trinodb/trino:484` (digest `sha256:0d22d9d4333a49dbb3194118d9a14e6726ed90f7eb76afdfe883df90a8b6ece1`) | Apache-2.0 | https://github.com/trinodb/trino/blob/master/LICENSE |
| PostgreSQL JDBC 42.7.14, in the Trino image | BSD-2-Clause | https://github.com/pgjdbc/pgjdbc/blob/master/LICENSE |
| Microsoft JDBC Driver for SQL Server 13.6.0, in the Trino image | MIT | https://github.com/microsoft/mssql-jdbc/blob/main/LICENSE |
| MySQL Connector/J 26.7.0, in the Trino image | GPL-2.0 with the FOSS exception | https://github.com/mysql/mysql-connector-j (badge "GPLv2 with FOSS exception", file LICENSE on branch trunk) |
| trino (Python client) 0.341.0 | Apache-2.0 | https://pypi.org/project/trino/0.341.0/ |
| requests 2.34.2, tzdata 2026.6 | Apache-2.0 | https://pypi.org/project/requests/2.34.2/ |
| python-dateutil 4.0.0, idna 3.22, zstandard 0.26.0 (lz4 4.4.5: BSD, by its classifier) | BSD-3-Clause | https://pypi.org/project/python-dateutil/4.0.0/ |
| urllib3 2.8.1, pytz 2026.6, tzlocal 5.4.5, charset-normalizer 3.5.3, asn1crypto 1.5.1 | MIT | https://pypi.org/project/urllib3/2.8.1/ |
| scramp 1.5.0 | MIT-0 | https://pypi.org/project/scramp/1.5.0/ |
| certifi 2026.11.20 (through requests) | MPL-2.0 | https://pypi.org/project/certifi/2026.11.20/ |
| pg8000 1.31.5, PyMySQL 1.1.2, python-tds 1.17.1, ruff 0.14.0 | as in `tests/reference-data/README.md` | |
| pytest 9.1.1 | MIT | https://pypi.org/project/pytest/9.1.1/ |

Everything here is a test dependency; nothing is shipped. Two points to review before anything ships: the Trino image carries MySQL Connector/J, GPL-2.0 with the FOSS exception, which a shipped Trino would distribute; certifi is MPL-2.0, a test dependency only.
