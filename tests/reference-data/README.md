# Reference Data

The databases that stand for a client's systems in the tests (test plan section 3, story US-140), built by a deterministic generator from one seed, and the truth file that states what every test must find. It is data, not a part of the product: nothing is seeded into the product. Every automated run starts from a product that holds no organization and creates what it needs through the product; the truth file states what it must create (workspaces, items, connections, groups, apps) and what it must then find.

## Start The Data Sources

One command, from the repository root, after copying `deploy/compose/.env.example` to `deploy/compose/.env` and setting its passwords and `ONTAIX_COMPOSE_PROJECT` (see Several Worktrees on One Machine, below):

```text
docker compose -f deploy/compose/reference-data.yaml run --rm --build refdata-load
```

It starts the three engines, waits until they are healthy, generates the files from the seed into the volume `refdata-files` (unless the volume already holds them), loads every engine and exits with 0 when all is loaded. A second run finds the load markers and loads nothing.

### TPC-H Only When Asked

TPC-H is built and loaded only with `REFDATA_WITH_TPCH=1` in `deploy/compose/.env` (or in the environment of `python -m refdata.cli load`); `load --source tpch` loads it by name. `0` or no value leaves it out: the loader image is built without the `tpch` extension, no TPC-H file is generated and the database `tpch` is not created. Its licence allows it only on machines the team controls (decision L-012, see Licences below), so it is never set on a hosted CI runner.

- **Default: off, on every machine.** The code, the Compose file and `.env.example` all default to `0`. A switch that is off unless set cannot bring TPC-H onto a runner the team does not control, even when a CI job copies `.env.example`; and a developer's default run is the run of CI, so a local green means a CI green. A developer on a machine the team controls sets `REFDATA_WITH_TPCH=1` when the work needs TPC-H (the independent check of the engine), then runs the load again.
- **Tests.** The tests that need TPC-H carry the marker `tpch` and are skipped, with the reason, when the stack holds no TPC-H load marker. `pytest -m "stack and not tpch"` is the set a hosted runner runs. A stack that holds TPC-H runs them too.
- **Truth file and markers.** TPC-H is not part of the generated data: the truth file and its `data_sha256` are the same with or without it, and the markers of `erp`, `fin` and `wms` equal the truth file either way. Without TPC-H the stack holds neither the marker `tpch` nor the database `tpch`. `docker compose -f deploy/compose/compose.yaml up` starts the same services with the rest of the local stack. Stop with `docker compose -f deploy/compose/reference-data.yaml down` (add `-v` to drop the data).

### Several Worktrees on One Machine

Every worktree runs its own stack under its own Compose project, named by `ONTAIX_COMPOSE_PROJECT` in its `deploy/compose/.env`: the containers are `<project>-refdata-pg-1`, `<project>-refdata-mssql-1` and `<project>-refdata-mysql-1`, and the volumes `<project>_refdata-*`. The variable has no default, so a worktree cannot fall back on a name another one uses, and `up`, `down` or a load in one worktree never stops or reloads the engines of another. The name of the worktree folder prefixed with `ontaix-` is a good choice, for example `ontaix-backend-data--t-002`.

- A new name starts empty engines: the first `refdata-load` of a project generates and loads everything again.
- Two stacks that run at the same time also need different host ports: `REFDATA_PG_HOST_PORT`, `REFDATA_MSSQL_HOST_PORT` and `REFDATA_MYSQL_HOST_PORT` in `.env`.
- Several worktrees can share one stack on purpose by setting the same name; the stack started before this setting existed runs under the name `ontaix`, so `ONTAIX_COMPOSE_PROJECT=ontaix` keeps using it and its loaded data.

| Source | Engine | Where | Content |
|---|---|---|---|
| `erp` | PostgreSQL 16.10 | `localhost:15432`, database `erp` | schemas `masterdata`, `purchasing`, `logistics`: 132 tables, 1,947 columns, cryptic names |
| `fin` | SQL Server 2022 CU20, Developer edition | `localhost:11433`, database `fin` | invoices and lines, credit notes, cost centres, budgets, supplier accounts; no payment table |
| `wms` | MySQL 8.4.6 | `localhost:13306`, database `wms` | warehouses, stock levels, goods receipts and lines, outbound deliveries; German column names |
| `contracts` | Parquet and CSV files | volume `refdata-files`, `/refdata/contracts` | supplier contracts (Parquet), one price list per month (CSV) |
| `tpch` | PostgreSQL 16.10 | `localhost:15432`, database `tpch` | TPC-H at scale factor 1, only with `REFDATA_WITH_TPCH=1` |

The product reads every source as `ontaix_reader`, whose password is `REFDATA_READER_PASSWORD`. That account can only read: on PostgreSQL it holds `SELECT` only and its sessions are read-only, on SQL Server it is a member of `db_datareader` only, on MySQL it holds `SELECT` and `SHOW VIEW` only. On `erp` it can also read the query history (`pg_stat_statements`).

## Generate Without The Engines

```text
cd tests/reference-data
uv sync
uv run python -m refdata.cli generate --seed 20261125 --out out
```

`out/` then holds the CSV and Parquet files, the DDL of each engine, `manifest.json` (rows and SHA-256 of every file), `truth.json` and the two scripts a test runs against `erp`: `scripts/state_changes.sql` (the scripted changes of state) and `scripts/schema_change.sql` (proof P3: a dropped column, a changed type, a renamed table; revert by `load --source erp --force`).

## Read The Truth File Of The Stack

A truth file belongs to one generated data set, named by `generator.data_sha256`. A test that reads a loaded stack takes the truth file the stack keeps for its data, never one generated from another checkout:

```text
cd tests/reference-data
REFDATA_PG_HOST=localhost REFDATA_PG_PORT=15432 REFDATA_ADMIN_PASSWORD=... uv run python -m refdata.cli truth --to some/path/truth.json
```

`python -m refdata.cli verify --truth some/path/truth.json` (same settings) exits with 1 when a truth file belongs to other data than the stack holds, and says which. The loader keeps the truth file of what it loads in the database `refdata_meta`, which the account `ontaix_reader` cannot open.

## The Truth File

`truth.json` validates against `schema/truth.schema.json`. Every figure in it is computed with DuckDB from the files the generator wrote, never typed: row counts, the true binding of every concept, property and relationship of the reference model (ontologies Operations and Finance; domain products Supply chain, Logistics, Quality, Finance), the planted defects with their counts, the twelve reference rules (as of the cut-off, by month, by plant, with what each cannot evaluate and why), the ten reference metrics by month and plant (numerator, denominator, excluded records), the states of Purchase order and Inbound delivery, the scripted state changes and the counts after them, the processes Purchase to delivery (three periods) and Invoice to payment, the two real patterns and the noise of proof P6, the two definitions of late delivery in the query history, the figures of the people limited to one plant, the restricted properties, the pages of three suppliers and two orders, the gaps (Payment, Penalty claim), and the schema changes with their impact. What cannot be data in wave 0 is listed under `planned` with the wave that needs it.

The generator's calendar ends at 25 Nov 2026 06:00 (`as_of`). The figures of the first day hold exactly: 48,210 purchase orders in six states (130, 290, 212, 1,780, 510, 45,288), 61,930 inbound deliveries (720 announced, 480 shipped, 60,730 arrived), and for 1-25 Nov 2026 2,480 deliveries of which 74 cannot be evaluated and 130 of 2,406 are late (on-time rate 94.6%); October 2026 is 93.9%.

## The Knowledge Item

The material of the knowledge item "Purchase-to-pay workshop" (test plan section 3.3, row Knowledge) is in `knowledge/`, as a person uploads it: the first workshop (six speakers, two teams, as TXT with speaker labels and as WebVTT), three documents (Markdown, one in French) for the first upload, and the second workshop for a second upload. `speech-script.json` gives every utterance its speaker, text and a voice profile; no audio is produced (item `workshop_audio` of `planned`). The text is written in `refdata/knowledge_material.py`; `python -m refdata.cli knowledge` writes `knowledge/` again and `generate` writes the same files to `out/knowledge/`. A test fails when the two differ.

`truth.knowledge` holds what the product must find, every figure computed from the generated files: the topic of the item; the result of every sentence (Used, No fact, Off topic, with the planted side talk: start, end, a break, two exchanges off the topic) and the counts per file; the statements by type with their parts, the origin of each part (Said, Inferred, Not said), their four checks and confidence; three conflicts and four duplicates; the three parts nobody says, each a question; the verdict of the data on each statement (Confirmed with its figure, Contradicted with its records, No data); the questions from the data that nobody said (a state value, a transition that is not designed, late delivery computed in two ways); and the proposals each ontology receives after the first upload, the ones the second upload adds and the ones it must not propose again.

## Tests

```text
cd tests/reference-data
uv run pytest
```

`test_determinism.py` needs no engine: the same seed gives byte-identical files and truth file, another seed gives other data, the truth file validates against its schema. `test_knowledge.py` needs no engine either: the material parses, every sentence has one result and the counts add up, every statement cites only used sentences and none off the topic, every said part is in its quotes, and every figure equals the truth file and the generated files. `test_truth_against_databases.py` and `test_read_only_accounts.py` (marker `stack`) need the loaded engines: every figure is recomputed with the engine's own SQL (PostgreSQL, MySQL, T-SQL, and Python across two sources) and must equal the truth file; each read-only account is refused every write. The two tests on TPC-H also carry the marker `tpch` and are skipped when the stack holds no TPC-H. `test_tpch_on_request.py` checks that TPC-H is loaded only when asked and that its marker and its database agree.

## Licences

| Component | Licence |
|---|---|
| DuckDB 1.4.5 | MIT (`LICENSE` of the DuckDB repository, "Copyright 2018-2026 Stichting DuckDB Foundation"; https://github.com/duckdb/duckdb/blob/main/LICENSE, read 2026-12-17) |
| The `tpch` extension and the TPC-H data it generates | Not MIT. The data generator of the extension (`extension/tpch/dbgen`) carries its own `LICENSE`: the TPC End User License Agreement, version 2.2 (https://github.com/duckdb/duckdb/tree/main/extension/tpch/dbgen, read 2026-12-17; the same agreement is published by the TPC at https://www.tpc.org/TPC_Documents_Current_Versions/txt/EULA_v2.2.0.txt, read 2026-12-17). See the terms below. The DuckDB page of the extension states no licence and notes that its data has "small differences from the official TPC-H specification" (https://duckdb.org/docs/2.0/core_extensions/tpch.html, read 2026-12-17) |
| pyarrow 26.0.1 | Apache-2.0 |
| jsonschema 4.25.1 | MIT |
| pg8000 1.31.5 | BSD-3-Clause |
| PyMySQL 1.1.2 | MIT |
| python-tds 1.17.1 | MIT |
| cryptography 50.0.1 | Apache-2.0 or BSD-3-Clause |
| pytest 9.1.1, ruff 0.14.0 (development) | MIT |
| `postgres:16.10-bookworm` | PostgreSQL Licence |
| `mysql:8.4.6` | GPL version 2: the `LICENSE` of MySQL 8.4.6 places "MySQL 8.4.6 Community" under GPLv2 (https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.4.6/LICENSE, read 2026-12-17). The image page adds that the image also holds other software under other licences and that "it is the image user's responsibility to ensure that any use of this image complies with any relevant licenses" (https://hub.docker.com/_/mysql, read 2026-12-17). See the terms below |
| `mcr.microsoft.com/mssql/server:2022-CU20-ubuntu-22.04` | SQL Server Developer edition, started with `MSSQL_PID=Developer` and `ACCEPT_EULA=Y`. See the terms below |
| `python:3.12.12-slim-bookworm`, `ghcr.io/astral-sh/uv:0.12.12` | PSF Licence; MIT or Apache-2.0 |

### What The Terms Allow In A Private Test Environment

- **TPC-H data and the `tpch` extension (TPC End User License Agreement 2.2).** Clause 3 grants "a restricted, non-exclusive, revocable license to install and use the Materials" and adds "You may only use the Software on computer systems under Your direct control." Clause 4(b): "You may modify the Software." Clause 4(c): "You may not publicly disclose any performance results produced while using the Software", except as TPC Benchmark Results under the TPC policies, in academic or research work that states no marketing position, or when "clearly identified as not being comparable to TPC Benchmark Results". Clause 9 allows distribution of the software only with the agreement and its legend, and "You may not charge a fee". For us: generating the data and loading it on machines we control, for tests, is allowed; no performance figure measured on it is published; the loader image, which holds the installed extension, is not pushed to a public registry; a run on hosted CI runners that we do not control falls outside the words "under Your direct control", so TPC-H is loaded only when asked and never there (decision L-012, TPC-H Only When Asked above).
- **MySQL 8.4.6 Community (GPL version 2).** Section 0 of the GPL: "The act of running the Program is not restricted", and "Activities other than copying, distribution and modification are not covered by this License" (https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt, read 2026-12-17). We run the unmodified image as a test service and do not distribute it or link it into the product, so the GPL puts no condition on this use.
- **SQL Server 2022 Developer edition.** Microsoft states that Developer edition "is licensed for use as a development and test system, not as a production server" (https://learn.microsoft.com/en-us/sql/sql-server/editions-and-components-of-sql-server-2022, read 2026-12-17), and the image page says "You can't use SQL Server Developer Edition in a production environment" (https://hub.docker.com/r/microsoft/mssql-server, read 2026-12-17). The licence terms that `ACCEPT_EULA=Y` accepts, linked from the image page (https://go.microsoft.com/fwlink/?linkid=857698, read 2026-12-17), are titled "Microsoft SQL Server 2017 Developer"; section 2(a) allows use "on any device" "to design, develop, test and demonstrate your programs" and says "You may not use the software on a device or server in a production environment". Our use, a test data source in the local and test environments, is allowed; the container must never run in production.
