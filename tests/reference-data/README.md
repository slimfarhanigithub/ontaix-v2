# Reference Data

The databases that stand for a client's systems in the tests (test plan section 3, story US-140), built by a deterministic generator from one seed, and the truth file that states what every test must find. It is data, not a part of the product: nothing is seeded into the product. Every automated run starts from a product that holds no organization and creates what it needs through the product; the truth file states what it must create (workspaces, items, connections, groups, apps) and what it must then find.

## Start The Data Sources

One command, from the repository root, after copying `deploy/compose/.env.example` to `deploy/compose/.env` and setting its passwords:

```text
docker compose -f deploy/compose/reference-data.yaml run --rm --build refdata-load
```

It starts the three engines, waits until they are healthy, generates the files from the seed into the volume `refdata-files` (unless the volume already holds them), builds TPC-H, loads every engine and exits with 0 when all is loaded. A second run finds the load markers and loads nothing. `docker compose -f deploy/compose/compose.yaml up` starts the same services with the rest of the local stack. Stop with `docker compose -f deploy/compose/reference-data.yaml down` (add `-v` to drop the data).

| Source | Engine | Where | Content |
|---|---|---|---|
| `erp` | PostgreSQL 16.10 | `localhost:15432`, database `erp` | schemas `masterdata`, `purchasing`, `logistics`: 132 tables, 1,947 columns, cryptic names |
| `fin` | SQL Server 2022 CU20, Developer edition | `localhost:11433`, database `fin` | invoices and lines, credit notes, cost centres, budgets, supplier accounts; no payment table |
| `wms` | MySQL 8.4.6 | `localhost:13306`, database `wms` | warehouses, stock levels, goods receipts and lines, outbound deliveries; German column names |
| `contracts` | Parquet and CSV files | volume `refdata-files`, `/refdata/contracts` | supplier contracts (Parquet), one price list per month (CSV) |
| `tpch` | PostgreSQL 16.10 | `localhost:15432`, database `tpch` | TPC-H at scale factor 1 |

The product reads every source as `ontaix_reader`, whose password is `REFDATA_READER_PASSWORD`. That account can only read: on PostgreSQL it holds `SELECT` only and its sessions are read-only, on SQL Server it is a member of `db_datareader` only, on MySQL it holds `SELECT` and `SHOW VIEW` only. On `erp` it can also read the query history (`pg_stat_statements`).

## Generate Without The Engines

```text
cd tests/reference-data
uv sync
uv run python -m refdata.cli generate --seed 20261125 --out out
```

`out/` then holds the CSV and Parquet files, the DDL of each engine, `manifest.json` (rows and SHA-256 of every file), `truth.json` and the two scripts a test runs against `erp`: `scripts/state_changes.sql` (the scripted changes of state) and `scripts/schema_change.sql` (proof P3: a dropped column, a changed type, a renamed table; revert by `load --source erp --force`).

## The Truth File

`truth.json` validates against `schema/truth.schema.json`. Every figure in it is computed with DuckDB from the files the generator wrote, never typed: row counts, the true binding of every concept, property and relationship of the reference model (ontologies Operations and Finance; domain products Supply chain, Logistics, Quality, Finance), the planted defects with their counts, the twelve reference rules (as of the cut-off, by month, by plant, with what each cannot evaluate and why), the ten reference metrics by month and plant (numerator, denominator, excluded records), the states of Purchase order and Inbound delivery, the scripted state changes and the counts after them, the processes Purchase to delivery (three periods) and Invoice to payment, the two real patterns and the noise of proof P6, the two definitions of late delivery in the query history, the figures of the people limited to one plant, the restricted properties, the pages of three suppliers and two orders, the gaps (Payment, Penalty claim), and the schema changes with their impact. What cannot be data in wave 0 is listed under `planned` with the wave that needs it.

The generator's calendar ends at 25 Nov 2026 06:00 (`as_of`). The figures of the first day hold exactly: 48,210 purchase orders in six states (130, 290, 212, 1,780, 510, 45,288), 61,930 inbound deliveries (720 announced, 480 shipped, 60,730 arrived), and for 1-25 Nov 2026 2,480 deliveries of which 74 cannot be evaluated and 130 of 2,406 are late (on-time rate 94.6%); October 2026 is 93.9%.

## Tests

```text
cd tests/reference-data
uv run pytest
```

`test_determinism.py` needs no engine: the same seed gives byte-identical files and truth file, another seed gives other data, the truth file validates against its schema. `test_truth_against_databases.py` and `test_read_only_accounts.py` (marker `stack`) need the loaded engines: every figure is recomputed with the engine's own SQL (PostgreSQL, MySQL, T-SQL, and Python across two sources) and must equal the truth file; each read-only account is refused every write.

## Licences

| Component | Licence |
|---|---|
| DuckDB 1.4.1 and its `tpch` extension | MIT |
| TPC-H data (generated by the `tpch` extension, a port of TPC's `dbgen`) | The TPC-H specification and `dbgen` are published by the TPC under its End User License Agreement; the data is generated locally, for tests only, and never shipped |
| pyarrow 21.0.0 | Apache-2.0 |
| jsonschema 4.25.1 | MIT |
| pg8000 1.31.5 | BSD-3-Clause |
| PyMySQL 1.1.2 | MIT |
| python-tds 1.17.1 | MIT |
| cryptography 46.0.3 | Apache-2.0 or BSD-3-Clause |
| pytest 8.4.2, ruff 0.14.0 (development) | MIT |
| `postgres:16.10-bookworm` | PostgreSQL Licence |
| `mysql:8.4.6` | MySQL Community Server, GPL-2.0 (a test container, not linked to or shipped with the product) |
| `mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04` | SQL Server 2022 Developer edition: free for development and test, not for production |
| `python:3.12.12-slim-bookworm`, `ghcr.io/astral-sh/uv:0.12.12` | PSF Licence; MIT or Apache-2.0 |
