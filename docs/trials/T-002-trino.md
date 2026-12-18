# Trial T-002: Trino Federation

| Field | Value |
|---|---|
| Trial | T-002 (`docs/07-decisions-and-assumptions.md`, section 3) |
| Decides | Federation in version 1, or single-source queries only; the route by default for each connector |
| Informs | ADR 0007 (data plane and Trino), ADR 0032 (query routing and the plan check), D-005, D-057, A-045; FR-DAT-02, FR-DAT-05, FR-DAT-18, FR-DST-03, NFR-PRF-03, NFR-PRF-05; the suites Plan check, Data source limits and Compiler (conformance across dialects) of `docs/05-test-and-quality-plan.md` |
| Role | Back end: data |
| Run | 2026-12-17, 23:22:08 to 23:33:06 UTC, the whole suite (74 tests, 74 passed); the read-only module again at 23:35:32 UTC after two cases were added (12 tests, 12 passed). Commit `ad28e42`, with the changes of this branch not yet committed. Same load of the reference data throughout. |
| Evidence | `tests/trials/t002/results/measures.json`, written by the run; the tables below are printed from it by `uv run python -m trial.report` |

## Question

Does Trino push down filters, aggregations and joins acceptably on each data source type of version 1, and respect limits and cancellation? Does passing a single-source query through whole give equal results with fewer rows moved?

## Decision

**Federation in version 1, with Trino as the one connection path.** A statement on one data source goes through Trino's pass-through table function by default; a query across data sources runs in Trino only when the plan check admits it. Three conditions come with it, each from a measure below:

1. The MySQL catalog sets `useServerPrepStmts=true`. With the driver default, MySQL runs a pass-through statement twice and Trino cannot stop the first run.
2. The rows-to-move limit of the plan check applies to every query that Trino's own planner runs, not only to cross-source queries. Trino pushes no aggregation grouped by a text column to any of the three databases, so a drafted query grouped by plant or status pulls every row of its table.
3. A scan without a row estimate is refused. In this trial MySQL and file scans have no estimate, so a cross-source query that touches them is refused until they do.

Default route per connector:

| Connector | Route by default | Reason, measured |
|---|---|---|
| PostgreSQL | Pass-through | Equal results; only the result rows move (36 rows instead of 48,210 on `erp-agg-text-key`; 4 instead of 5,916,591 on the large scan of TPC-H, internal use only). Trino's planner pulls every row for a group by text or a calculation inside an aggregate. Caveat: PostgreSQL runs a passed-through statement without parallel workers. |
| SQL Server | Pass-through | Equal results; only the result rows move; one execution (the describe step uses `SET FMTONLY ON` and does not run the statement); cancellation stops the source in 0.25 s. |
| MySQL | Pass-through, with `useServerPrepStmts=true` | With it: one execution, cancellation in 0.23 s, 150 ms instead of 321 ms on `wms-agg-text-key`. Without it: two executions, and a cancelled statement runs on until the source's own timeout (18.59 s after the kill). |
| Files (CSV, Parquet) | Trino's planner (no pass-through exists) | The Hive connector reads every row of a CSV file (47,651 of 47,651 for a one-month filter). Usable for small files; refused in cross-source queries while it has no row estimate. |
| SQL analytics endpoint of Microsoft Fabric (A-045) | Not decided | Not run: the team has no Fabric account and no service principal. |

The reasons are under Findings Per Connector. What would reverse the decision is under Not Measured.

## Setup

```mermaid
flowchart LR
  t[tests/trials/t002, pytest] -->|SQL, port 18080| trino[Trino 484]
  t -->|direct route and observers| pg
  t --> ms
  t --> my
  subgraph project [Compose project ontaix-t002]
    trino -->|erp, tpch: ontaix_reader, statement_timeout 20 s / 120 s| pg[(PostgreSQL 16.10)]
    trino -->|fin: ontaix_reader, queryTimeout 20 s| ms[(SQL Server 2022 CU20)]
    trino -->|wms, wms_server_prepare: ontaix_reader, max_execution_time 20 s| my[(MySQL 8.4.6)]
    trino -->|contracts: Hive connector, read-only mount| files[(Parquet and CSV files)]
  end
```

- **Its own stack.** The trial runs on its own compose project, `ontaix-t002` (`deploy/compose/trial-t002.yaml`): its own copy of the reference data in its own volumes, loaded from this branch's generator (seed 20261125, data digest `28ed66a7b75e`), on its own host ports (`deploy/compose/trial-t002.env`). The first runs used the shared engines of `deploy/compose/reference-data.yaml`, and other work on the machine reloaded them during three runs (at 22:34 and 22:49 UTC, and once more between 22:56 and 23:06 UTC), with a newer generator. Those runs are discarded. The session now reads the load markers at the start and at the end and fails if they differ; in the run reported here they are equal.
- **Trino.** `trinodb/trino:484` (digest `sha256:0d22d9d4333a49dbb3194118d9a14e6726ed90f7eb76afdfe883df90a8b6ece1`, released 2026-11-30 on Docker Hub, read 2026-12-17), one node, 3 GB of memory, 4 CPUs, catalogs as files (`deploy/compose/trino/catalog`), default connector settings apart from the source timeouts. Bundled drivers: PostgreSQL JDBC 42.7.14, Microsoft JDBC 13.6.0, MySQL Connector/J 26.7.0.
- **Catalogs.** `erp` and `tpch` (PostgreSQL), `fin` (SQL Server), `wms` (MySQL, driver default) and `wms_server_prepare` (MySQL, `useServerPrepStmts=true`), `contracts` (Hive connector with a file metastore inside the container and the local file system, over the read-only volume of the files). Every database catalog reads as `ontaix_reader`. Each sets the source's own statement timeout on its connection: PostgreSQL `statement_timeout`, SQL Server `queryTimeout`, MySQL `max_execution_time`.
- **Resource groups.** One group per data source, chosen by the client source `ds-<data source>`, with at most two running queries and a queue (`deploy/compose/trino/resource-groups.json`).
- **Data.** `erp`: purchase orders 48,210, order lines 127,288, inbound deliveries 61,930. `fin`: invoices 46,278, invoice lines 121,400. `wms`: goods receipts 60,480, receipt lines 159,351. `contracts`: 1,182 supplier contracts (Parquet), 47,651 price-list rows in 23 CSV files. `tpch`: TPC-H scale factor 1, lineitem 6,001,215 rows.
- **TPC-H.** Every figure measured on `tpch` is **not comparable to TPC results, internal use only** (TPC End User License Agreement, clause 4(c)). TPC-H is generated only on machines the team controls; its tests are marked `tpch` and are skipped when `CI` is set. The headline measures come from `erp`, `fin` and `wms`.
- **Machine.** One Windows laptop, Docker Desktop with 12 CPUs and 16 GB shared with other work. During the run the T-001 stack was up; its embedding service used about 300% CPU when measured just before the run. Times are therefore comparable within the run only. Rows moved do not depend on load.

## Method

Three routes for each single-source case of the conformance set (`tests/trials/t002/trial/conformance.py`):

| Route | What runs |
|---|---|
| Trino's planner | The statement in Trino's dialect. Trino pushes down what its connector can and does the rest itself. |
| Pass-through | The same question in the source's dialect, sent whole: `SELECT * FROM TABLE(<catalog>.system.query(query => '...'))` |
| Direct | The same native statement, run on the source as `ontaix_reader` without Trino. It is the reference for equal results and for time. |

A cross-source case has Trino's planner only; where both sides can be read directly, the reference joins the two direct reads in Python.

- **Rows moved** is the number of rows the table scans of each catalog received from the source: the `physicalInputPositions` of Trino's operator summaries, mapped to their catalog through the executed plan.
- **Left in Trino** reads the distributed plan (EXPLAIN): an `Aggregate`, a `Join`, a `filterPredicate` or a `TopN`/`Limit` node that Trino still runs itself.
- **Time** is Trino's elapsed time of the query, the median of three runs. For the direct route it is the client's time, including the connection.
- **On the source side:**
  - PostgreSQL: the rows each table gave (`pg_stat_user_tables`). PostgreSQL does not record Trino's statements in `pg_stat_statements`.
  - SQL Server: `sys.dm_exec_query_stats` with the statement text.
  - MySQL: the digest summary, and for prepared statements the counters of `ontaix_reader` at the address of the trial's Trino.
  - Running statements: `pg_stat_activity`, `sys.dm_exec_requests`, the MySQL process list. Each long statement carries a unique marker as its column alias.
- **How to rerun:** `tests/trials/t002/README.md`. In short: `docker compose $T002 run --rm --build refdata-load`, `docker compose $T002 --profile trial-t002 up -d --wait trino`, then `uv run pytest` in `tests/trials/t002`. The run reported here took 669 s.

## Results

### Conformance Set

Every case gave the same rows through every route: 34 of 34 (33 cases and one variant), including the truth figure of `erp-window` (1 to 25 Nov 2026: 2,480 deliveries, 74 that cannot be evaluated, 130 late).

| Case | Operation | Result rows | Trino: rows moved | Trino: ms | Left in Trino | Pass-through: rows moved | Pass-through: ms | Direct: ms | Equal |
|---|---|---|---|---|---|---|---|---|---|
| erp-filter | filter | 8 | erp 8 | 161 | nothing | 8 | 160 | 72 | yes |
| erp-agg-text-key | aggregation | 36 | erp 48,210 | 702 | aggregation | 36 | 188 | 107 | yes |
| erp-agg-text-key (collate) | aggregation | 36 | erp 48,210 | 362 | aggregation |  |  |  | yes |
| erp-agg-number-key | aggregation | 1,203 | erp 1,203 | 257 | nothing | 1,203 | 275 | 182 | yes |
| erp-agg-calculation | calculation in aggregate | 1 | erp 127,288 | 661 | aggregation | 1 | 261 | 169 | yes |
| erp-join | join | 6 | erp 58,938 | 626 | aggregation | 6 | 407 | 248 | yes |
| erp-join-count | join | 1 | erp 1 | 230 | nothing | 1 | 154 | 116 | yes |
| erp-window | time window | 1 | erp 2,480 | 311 | aggregation | 1 | 159 | 94 | yes |
| erp-top-n | top-n | 10 | erp 10 | 215 | nothing | 10 | 145 | 74 | yes |
| fin-filter | filter | 1,380 | fin 1,380 | 307 | filter | 1,380 | 94 | 61 | yes |
| fin-filter-number | filter | 8,675 | fin 8,675 | 364 | nothing | 8,675 | 161 | 264 | yes |
| fin-agg-text-key | aggregation | 2 | fin 46,278 | 374 | aggregation | 2 | 241 | 126 | yes |
| fin-agg-number-key | aggregation | 18 | fin 18 | 264 | nothing | 18 | 193 | 94 | yes |
| fin-agg-calculation | calculation in aggregate | 1 | fin 46,278 | 208 | aggregation | 1 | 112 | 52 | yes |
| fin-join | join | 6 | fin 46,314 | 809 | aggregation, join | 6 | 181 | 56 | yes |
| fin-window | time window | 1 | fin 1 | 230 | nothing | 1 | 93 | 27 | yes |
| fin-top-n | top-n | 10 | fin 10 | 284 | nothing | 10 | 137 | 48 | yes |
| wms-filter | filter | 141 | wms 141 | 512 | filter | 141 | 189 (server-side prepare: 170) | 64 | yes |
| wms-filter-number | filter | 4,190 | wms 4,190 | 198 | nothing | 4,190 | 127 (136) | 94 | yes |
| wms-agg-text-key | aggregation | 6 | wms 60,480 | 270 | aggregation | 6 | 321 (150) | 107 | yes |
| wms-agg-number-key | aggregation | 12 | wms 12 | 216 | nothing | 12 | 260 (183) | 88 | yes |
| wms-agg-calculation | calculation in aggregate | 1 | wms 159,351 | 570 | aggregation | 1 | 425 (196) | 120 | yes |
| wms-join | join | 6 | wms 219,831 | 2,440 | aggregation, join | 6 | 1,820 (1,050) | 858 | yes |
| wms-window | time window | 1 | wms 1 | 243 | nothing | 1 | 253 (196) | 121 | yes |
| wms-top-n | top-n | 10 | wms 10 | 257 | nothing | 10 | 232 (152) | 89 | yes |
| contracts-filter | filter | 102 | contracts 1,182 | 208 | filter |  |  |  | yes |
| contracts-agg | aggregation | 23 | contracts 47,651 | 613 | aggregation |  |  |  | yes |
| contracts-window | time window | 1 | contracts 47,651 | 563 | aggregation, filter |  |  |  | yes |
| tpch-large-scan, TPC-H, internal use only | large scan | 4 | tpch 5,916,591 | 36,040 | aggregation | 4 | 20,450 | 5,831 | yes |
| tpch-agg-number-key, TPC-H, internal use only | large scan | 10,000 | tpch 10,000 | 10,030 | nothing | 10,000 | 11,530 | 4,402 | yes |
| x-fin-erp-cast-on-erp | cross-source | 1 | erp 48,210, fin 1,581 | 745 | aggregation, join |  |  | 741 | yes |
| x-fin-erp-cast-on-fin | cross-source | 1 | erp 4,701, fin 1,581 | 312 | aggregation, join |  |  | 723 | yes |
| x-wms-erp | cross-source | 6 | wms 2,232, erp 48,210 | 386 | aggregation, join |  |  | 499 | yes |
| x-contracts-erp | cross-source | 1 | erp 5,834, contracts 47,651 | 432 | aggregation, join, filter |  |  |  | yes |

The pass-through column of `wms` gives in brackets the time through `wms_server_prepare`. The "collate" variant sets `erp.enable_string_pushdown_with_collate=true`: it did not change grouping by text. "Left in Trino: filter" on SQL Server and MySQL means Trino sends the text predicate to the source and checks it again: the rows moved equal the result rows, so the filter does apply at the source. The direct route of a cross-source case reads both sources and joins in Python; `x-contracts-erp` has no independent reference, because only Trino reads the files in this trial.

### What Trino Pushes Down

From the cases above, with the default settings of Trino 484:

| Operation | PostgreSQL | SQL Server | MySQL | Files (Hive) |
|---|---|---|---|---|
| Filter on a number, a date or a time | Yes | Yes | Yes | Read in full |
| Filter on text, equality | Yes | Yes | Yes | Read in full |
| Aggregation grouped by a number or a date | Yes | Yes | Yes | No |
| Aggregation grouped by text | **No** (not with collate either) | **No** | **No** | No |
| Calculation inside an aggregate (`sum(a * b)`, `sum(a + b)`) | **No** | **No** | **No** | No |
| Join inside one catalog, then a count | Yes (`erp-join-count`: 1 row moved) | Not measured alone | Not measured alone | No |
| Join inside one catalog, then a group by text | Join pushed, aggregation not: the 58,938 joined rows move | **No**: join and aggregation done in Trino (46,314 rows) | **No**: join and aggregation done in Trino (219,831 rows) | No |
| Join across catalogs | Never: done in Trino | Never | Never | Never |
| Dynamic filter from the other side of a cross-source join | Yes when the key is not cast on that side (`erp` 48,210 to 4,701) | Not measured | Not measured | Not measured |
| Top-N, limit | Yes | Yes | Yes | No |

For the questions of the reference model the gap matters most: most business measures are grouped by plant, status or month name, all text, and Trino's planner pulls every row of the table to answer them.

### Pass-Through Against Trino's Planner

- **Equal results:** 26 of 26 single-source cases with a pass-through (24 on `erp`, `fin` and `wms`, 2 on `tpch`), on every connector that has the table function (PostgreSQL, SQL Server, MySQL). The Hive connector has none.
- **Rows moved:** pass-through always moved exactly the result rows. Trino's planner moved more in 10 of the 24 cases on `erp`, `fin` and `wms`, every one an aggregation by text, a calculation inside an aggregate or a join: 48,210 rows for 36 (`erp-agg-text-key`), 219,831 for 6 (`wms-join`), and on the large scan 5,916,591 for 4 (TPC-H, internal use only).
- **Time:** pass-through was faster than Trino's planner in 20 of the 24 `erp`, `fin` and `wms` cases. It was slower in four: `erp-agg-number-key` 275 against 257 ms, `wms-agg-number-key` 260 against 216 ms and `wms-window` 253 against 243 ms, where both routes moved the same few rows; `wms-agg-text-key` 321 against 270 ms, where MySQL ran the statement twice. With server-side prepare, pass-through on MySQL was faster than Trino's planner in all 8 `wms` cases.
- **Cost of the route:** against the direct route, pass-through added 39 to 159 ms on `erp`, up to 125 ms on `fin` (one case, `fin-filter-number`, was 103 ms faster than the direct read), and 42 to 192 ms on `wms` with server-side prepare (33 to 962 ms with the driver default). NFR-PRF-03 allows under 1 second.
- **PostgreSQL and parallel workers:** a passed-through statement runs on PostgreSQL without parallel workers. Measured on the large scan (TPC-H, internal use only): the direct route used 2 parallel workers and took 9,214 ms; pass-through used 0 and took 19,675 ms (`tests/test_postgresql_parallel.py`). The cause, from PostgreSQL's documentation and not measured here: when "the client sends an Execute message with a non-zero fetch count", the leader runs the parallel part of the plan by itself (PostgreSQL 16, "When Can Parallel Query Be Used?", https://www.postgresql.org/docs/16/when-can-parallel-query-be-used.html, read 2026-12-18); the JDBC driver reads with a fetch size. Even so, pass-through took 20,450 ms and moved 4 rows, where Trino's planner moved 5,916,591 and took 36,040 ms.
- **One statement at the source** (`tests/test_plan_check.py`):

| Connector | What reached the source |
|---|---|
| PostgreSQL | One scan of the table, 48,210 tuples read, 6 rows moved |
| SQL Server | The statement once, 2 rows sent; the describe step was `SET FMTONLY ON` and did not run it |
| MySQL, driver default | The native statement once (60,480 rows examined, 1 row sent), then once more wrapped by Trino (6 rows sent) |
| MySQL, `useServerPrepStmts=true` | Prepared, then executed once (6 rows sent) |

### Limits (FR-DAT-05)

| Limit | erp (PostgreSQL) | fin (SQL Server) | wms (MySQL, driver default) | wms_server_prepare |
|---|---|---|---|---|
| Source's own statement timeout, 20 s, set on the catalog's connection | Ended at 20.06 s, "canceling statement due to statement timeout"; nothing left on the source after 0.05 s | Ended at 20.18 s, "The query has timed out."; 0.02 s | Ended at 20.03 s during Trino's analysis ("Failed to get table handle"), "maximum statement execution time exceeded"; 0.01 s | Ended at 20.04 s; 0.02 s |
| Trino time limit, `query_max_run_time=5s` | EXCEEDED_TIME_LIMIT at 5.23 s; the source statement gone 0.06 s later | 5.29 s; 0.04 s | Not in this test: a statement that Trino ends runs on at the source (see Cancellation) | 5.47 s; 0.06 s |
| Row limit 1,001, Trino's planner | Pushed (`limit=1001`), 1,001 rows moved | Pushed, 1,001 | Pushed, 1,001 | Pushed, 1,001 |
| Row limit 1,001 over a pass-through | Pushed into the wrapped statement, 1,001 rows moved | 1,001 | 1,001 | 1,001 |

Concurrent queries, measured on `erp` with six 3-second statements:

| Client source | Resource group | Peak running on the source | Time for all six |
|---|---|---|---|
| `ds-erp` | `datasource.ds-erp`, at most 2 | 2 | 9.58 s |
| `t002` | general, no limit | 6 | 3.46 s |

The other limits of FR-DAT-05 belong to the data plane, not to Trino: allowed time windows, the daily budget and the read replica address. Their check before submission is not in this trial.

### Cancellation and Pause

| Query killed in Trino (`system.runtime.kill_query`) | Seen on the source after | Gone from the source after the kill |
|---|---|---|
| Pass-through on `erp` | 0.35 s | 0.11 s |
| Pass-through on `fin` | 1.14 s | 0.25 s |
| Pass-through on `wms_server_prepare` | 1.12 s | 0.23 s |
| Pass-through on `wms`, driver default | 0.23 s | **18.59 s**, at the source's own timeout |
| Trino's planner, a streaming scan of `tpch` lineitem (TPC-H, internal use only) | 0.08 s | 0.06 s |

**Pause** of `erp`: three long queries of the client source `ds-erp` (two running, one queued) were killed together in 0.40 s. The source was idle 0.06 s later, and all three queries ended FAILED. Trino has no Pause of its own: the data plane kills every query of the data source's resource group, as here, and refuses new ones itself.

### The Plan Check (ADR 0032)

EXPLAIN, without running, gives what the check needs: one remote scan per source with its estimated rows, the statement or the constraint each scan sends, and the work left in Trino. The check lives in `tests/trials/t002/trial/plan_check.py`, and the limit in these tests is 50,000 rows to move.

- **Refused before any row leaves:** `x-fin-erp-cast-on-erp`.
  - Estimate: 53,995 rows (`erp` 48,210 with no filter at the source; `fin` 5,785).
  - Refused, with two reasons: no filter at `erp`, and the estimate above the limit.
  - During EXPLAIN, 0 rows were read at `erp` and no data statement ran at `fin`.
- **Admitted:** invoices of 1 to 25 Nov 2026 joined to orders created from 1 Oct 2026, with a filter at each source.
  - Estimate: 29,890 rows (`erp` 24,105, `fin` 5,785).
  - Rows really moved: 5,143 (`erp` 3,562, `fin` 1,581).

Estimates against rows moved:

| Case | Estimated | Moved | At 50,000 |
|---|---|---|---|
| x-fin-erp-cast-on-erp | erp 48,210; fin 5,785 | erp 48,210; fin 1,581 | Refused: no filter at erp, over the limit |
| x-fin-erp-cast-on-fin | erp 48,210; fin 5,785 | erp 4,701; fin 1,581 | Refused: the dynamic filter that cut erp to 4,701 rows is not in the estimate |
| x-wms-erp | wms none; erp 48,210 | wms 2,232; erp 48,210 | Refused: no estimate for wms, no filter at erp |
| x-contracts-erp | erp 19,515; contracts none | erp 5,834; contracts 47,651 | Refused: no estimate for the files |
| Filtered on both sides | erp 24,105; fin 5,785 | erp 3,562; fin 1,581 | Admitted |

- **PostgreSQL and SQL Server:** the estimates exist and are between 1.0 and 6.8 times the rows really moved, never below them, so the check errs on the side of refusal.
- **MySQL and the files:** no row estimate for a filtered scan. For goods receipts, MySQL's statistics give Trino an approximate row count (60,414, against 60,480 real) and statistics for the primary key only, nothing for `eingangsdatum`. The Hive tables have no statistics at all until `ANALYZE` writes some to the metastore, which this trial did not try (`SHOW STATS`, read during the run).

### Read-Only Through Trino

| Attempt | Refused by |
|---|---|
| INSERT, DELETE and CREATE TABLE on `erp` | PostgreSQL's read-only session |
| DELETE and CREATE TABLE on `fin` | SQL Server permission |
| DELETE and CREATE TABLE on `wms` | MySQL permission |
| INSERT on `contracts` | "Cannot write to non-managed Hive table" |
| A DELETE passed through on `erp` | A syntax error: Trino wraps the statement in a SELECT |
| A DELETE passed through on `fin` | SQL Server permission, at the describe step |
| A DELETE passed through on `wms`, both catalogs | Trino: a statement that returns no rows cannot be described |

All 12 attempts were refused.

## Findings Per Connector

| Connector | Pushed down | Not pushed down | Pass-through | Limits and cancellation | Plan estimate |
|---|---|---|---|---|---|
| PostgreSQL (`erp`, `tpch`) | Filters, aggregation by number or date, equi-join inside the catalog, top-N, limit | Aggregation by text (also after a pushed join), conditional counts (`count_if`), calculation inside an aggregate | Equal results, result rows only. No parallel workers: 2.1 times the direct time on the large scan (TPC-H, internal use only) | Source timeout at 20.06 s; Trino limit stops the source in 0.06 s; kill in 0.11 s | Yes, high by up to 6.8 times |
| SQL Server (`fin`) | Filters (text included), aggregation by number, date window, top-N, limit | Aggregation by text, calculation inside an aggregate, join then group by text (join done in Trino) | Equal results, result rows only, one execution | Source timeout at 20.18 s; Trino limit stops the source in 0.04 s; kill in 0.25 s | Yes, high by 3.7 times on the invoice window |
| MySQL (`wms`) | Filters, aggregation by number, time window, top-N, limit | Aggregation by text, calculation inside an aggregate, join (both tables pulled whole: 219,831 rows) | Equal results, result rows only. Driver default: two executions, the first while Trino analyses the query. `useServerPrepStmts=true`: one | Source timeout at 20.03 s. Driver default: a kill or a Trino limit does not stop the source (18.59 s, until its own timeout). Server-side prepare: 0.23 s | None |
| Files (`contracts`, Hive) | Nothing measurable: every row of the CSV files is read (47,651 for one month), and every row of the Parquet file (1,182 for a filter that keeps 102) | Everything | None exists | Writes refused | None |

## Not Measured

- **Ten million rows.** The largest table measured is TPC-H lineitem, 6,001,215 rows (internal use only). A table of ten million rows was not generated: the reference data and its generator belong to QA (`tests/reference-data`). The 6-million-row case already shows the behaviour that matters, with rows moved, not time, as the measure. Nothing here is extrapolated to ten million.
- **SQL analytics endpoint of Microsoft Fabric (A-045).** Not run. The team has no Fabric account and no service principal. A-045 stays an assumption; under FR-DAT-02 it remains a Should, for when a test account exists.
- **Cancellation of Trino's planner on SQL Server and MySQL.** Not measured: their tables stream to Trino in under a second, too short to kill a statement while it runs. Measured on PostgreSQL only (`tpch`).
- **Allowed time windows, daily budget, read replica.** Data plane features, outside Trino; not in this trial.
- **Join pushdown alone on SQL Server and MySQL.** No case joins inside one catalog and then counts without a text key.
- **Hive statistics (`ANALYZE`).** Not tried, so the files have no estimate.
- **TLS to the sources, Trino's access control per organization, more than one Trino node, concurrent load beyond six queries.** Not in this trial.

## Consequences

- **ADR 0007:** federation is kept. Trino is the one connection path, with the catalogs of `deploy/compose/trino/catalog` as the pattern of a data source type: a JDBC URL that sets the source's own statement timeout, and `useServerPrepStmts=true` for MySQL. Shipping Trino distributes MySQL Connector/J (GPL-2.0 with the FOSS exception, inside the official image): to be reviewed before Trino ships as a sub-chart.
- **ADR 0032:**
  - Pass-through is the route by default for a compiler statement on PostgreSQL, SQL Server and MySQL.
  - Trino's planner is the only route for files.
  - The plan check applies its rows-to-move limit to drafted single-source queries too, because Trino does not push down aggregations grouped by text.
  - A scan without an estimate is refused.
  - The plan check reads `EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON)`: remote scans, their estimates, their constraints.
- **Pause** is the data plane killing every query of the data source's resource group and refusing new ones. **Concurrent queries** per data source are a Trino resource group per data source.
- **PostgreSQL parallelism** is lost on pass-through. For the heaviest statements a direct connector of `packages/connectors` would regain it; this trial does not decide that.
