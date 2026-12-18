"""The data sources seen from their own side.

`direct` runs a native statement as ontaix_reader without Trino (the third route, and the reference for
equal results). The observers use each engine's administrator account, only to look: which statements of
ontaix_reader are running now, and which statements reached the engine during a run with the rows they
sent. Statement capture takes a snapshot before and after and keeps the difference: the statistics of
the engines are never reset, because the query history of `erp` is part of the reference data.

PostgreSQL shows none of Trino's statements in pg_stat_statements (observed in this trial, cause not
established), so on PostgreSQL the capture is the rows each table gave (`pg_stat_user_tables`: tuples read
by sequential and index scans), not the statement text.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import pg8000.native
import pymysql
import pytds

from trial import settings

DATABASE = {"erp": "erp", "tpch": "tpch", "fin": "fin", "wms": "wms", "wms_server_prepare": "wms"}
ENGINE = {
    "erp": "postgresql",
    "tpch": "postgresql",
    "fin": "sqlserver",
    "wms": "mysql",
    "wms_server_prepare": "mysql",
}


@dataclass
class SourceStatement:
    """A statement (MySQL, SQL Server) or a table read (PostgreSQL) seen on the source during a run."""

    text: str
    calls: int
    rows_sent: int | None
    rows_examined: int | None


@dataclass
class Capture:
    before: dict


def direct(source: str, sql: str) -> tuple[list[tuple], float]:
    """Runs a native statement on the source as ontaix_reader. Returns the rows and the time in ms."""
    started = time.perf_counter()
    engine = ENGINE[source]
    if engine == "postgresql":
        con = pg8000.native.Connection(
            user=settings.READER,
            password=settings.setting("REFDATA_READER_PASSWORD"),
            host="localhost",
            port=settings.pg_port(),
            database=DATABASE[source],
        )
        rows = [tuple(r) for r in con.run(sql)]
        con.close()
    elif engine == "sqlserver":
        with _mssql(settings.READER, settings.setting("REFDATA_READER_PASSWORD"), "fin") as con, con.cursor() as cur:
            cur.execute(sql)
            rows = [tuple(r) for r in cur.fetchall()]
    else:
        con = _mysql(settings.READER, settings.setting("REFDATA_READER_PASSWORD"), "wms")
        with con.cursor() as cur:
            cur.execute(sql)
            rows = [tuple(r) for r in cur.fetchall()]
        con.close()
    return rows, (time.perf_counter() - started) * 1000


def active(source: str) -> list[str]:
    """The statements of ontaix_reader running on the engine of the source now."""
    engine = ENGINE[source]
    if engine == "postgresql":
        con = _pg_admin("postgres")
        rows = con.run(
            "SELECT query FROM pg_stat_activity WHERE usename = :u AND state = 'active' AND datname = :d",
            u=settings.READER,
            d=DATABASE[source],
        )
        con.close()
        return [r[0] for r in rows]
    if engine == "sqlserver":
        with _mssql_admin() as con, con.cursor() as cur:
            cur.execute(
                """SELECT t.text FROM sys.dm_exec_requests r
                   JOIN sys.dm_exec_sessions s ON s.session_id = r.session_id
                   CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) t
                   WHERE s.login_name = %s""",
                (settings.READER,),
            )
            return [r[0] for r in cur.fetchall()]
    con = _mysql(*_mysql_admin_login(), None)
    with con.cursor() as cur:
        cur.execute(
            "SELECT INFO FROM information_schema.PROCESSLIST WHERE USER = %s AND COMMAND IN ('Query', 'Execute')",
            (settings.READER,),
        )
        rows = [r[0] for r in cur.fetchall()]
    con.close()
    return rows


def load_markers() -> dict[str, str]:
    """The load marker of each data source of the reference data: what was loaded, and when."""
    con = _pg_admin("refdata_meta")
    rows = con.run("SELECT source, seed, data_sha256, loaded_at FROM load_info")
    con.close()
    return {r[0]: f"seed {r[1]}, data {r[2][:12]}, loaded {r[3].isoformat(timespec='seconds')}" for r in rows}


def parallel_workers(database: str, marker: str) -> int:
    """PostgreSQL: the parallel workers now serving the statement of ontaix_reader that contains `marker`."""
    con = _pg_admin("postgres")
    rows = con.run(
        """SELECT count(*) FROM pg_stat_activity w JOIN pg_stat_activity l ON l.pid = w.leader_pid
           WHERE w.backend_type = 'parallel worker' AND l.usename = :u AND l.datname = :d
             AND position(:m in l.query) > 0""",
        u=settings.READER,
        d=database,
        m=marker,
    )
    con.close()
    return int(rows[0][0])


def wait_until_active(source: str, marker: str, timeout_s: float = 30.0) -> float | None:
    """Seconds until a statement containing `marker` runs on the source, or None."""
    started = time.perf_counter()
    while time.perf_counter() - started < timeout_s:
        if any(marker in (q or "") for q in active(source)):
            return time.perf_counter() - started
        time.sleep(0.2)
    return None


def wait_until_gone(source: str, marker: str, timeout_s: float = 60.0) -> float | None:
    """Seconds until no statement containing `marker` runs on the source any more, or None."""
    started = time.perf_counter()
    while time.perf_counter() - started < timeout_s:
        if not any(marker in (q or "") for q in active(source)):
            return time.perf_counter() - started
        time.sleep(0.2)
    return None


def start_capture(source: str) -> Capture:
    return Capture(before=_statement_stats(source))


def captured(source: str, capture: Capture) -> list[SourceStatement]:
    """The statements of ontaix_reader that reached the source since `start_capture`, with their rows."""
    if ENGINE[source] == "postgresql":
        time.sleep(1.5)  # a backend publishes its table counters when it goes idle or ends
    after = _statement_stats(source)
    result = []
    for key, (text, calls, rows, examined) in after.items():
        b_calls, b_rows, b_examined = capture.before.get(key, (text, 0, 0, 0))[1:]
        if calls > b_calls:
            result.append(
                SourceStatement(
                    text=text,
                    calls=calls - b_calls,
                    rows_sent=None if rows is None else rows - (b_rows or 0),
                    rows_examined=None if examined is None else examined - (b_examined or 0),
                )
            )
    return result


def mysql_counters() -> dict[str, tuple[int, int, int]]:
    """Statements of ontaix_reader from the Trino of the trial on MySQL, by kind: (executions, rows
    examined, rows sent).

    Prepared statements run by COM_STMT_EXECUTE are not in the digest summary, so the executions are
    counted by kind of statement: `statement/sql/select` (text protocol) and `statement/com/Execute`. The
    account is ontaix_reader at the address of the trial's Trino, so other clients of the shared engines
    are not counted.
    """
    con = _mysql(*_mysql_admin_login(), None)
    with con.cursor() as cur:
        cur.execute(
            """SELECT EVENT_NAME, COUNT_STAR, SUM_ROWS_EXAMINED, SUM_ROWS_SENT
               FROM performance_schema.events_statements_summary_by_account_by_event_name
               WHERE USER = %s AND HOST = %s AND COUNT_STAR > 0""",
            (settings.READER, settings.trino_address()),
        )
        rows = {r[0]: (int(r[1]), int(r[2]), int(r[3])) for r in cur.fetchall()}
    con.close()
    return rows


def mysql_counter_delta(before: dict, after: dict) -> dict[str, tuple[int, int, int]]:
    zero = (0, 0, 0)
    return {
        kind: tuple(a - b for a, b in zip(after[kind], before.get(kind, zero), strict=True))
        for kind in after
        if after[kind] != before.get(kind, zero)
    }


def _statement_stats(source: str) -> dict:
    engine = ENGINE[source]
    if engine == "postgresql":
        con = _pg_admin(DATABASE[source])
        rows = con.run(
            """SELECT schemaname || '.' || relname, COALESCE(seq_scan, 0) + COALESCE(idx_scan, 0),
                      COALESCE(seq_tup_read, 0) + COALESCE(idx_tup_fetch, 0)
               FROM pg_stat_user_tables"""
        )
        con.close()
        return {r[0]: (f"read {r[0]}", int(r[1]), None, int(r[2])) for r in rows}
    if engine == "mysql":
        con = _mysql(*_mysql_admin_login(), None)
        with con.cursor() as cur:
            cur.execute(
                """SELECT DIGEST, COALESCE(QUERY_SAMPLE_TEXT, DIGEST_TEXT), COUNT_STAR, SUM_ROWS_SENT,
                          SUM_ROWS_EXAMINED
                   FROM performance_schema.events_statements_summary_by_digest
                   WHERE DIGEST_TEXT LIKE '%%`wms`%%' AND DIGEST_TEXT NOT LIKE '%%performance_schema%%'"""
            )
            rows = cur.fetchall()
        con.close()
        return {r[0]: (r[1], int(r[2]), int(r[3]), int(r[4])) for r in rows}
    # SQL Server keeps counts per cached plan since it was cached: the capture keeps the difference.
    with _mssql_admin() as con, con.cursor() as cur:
        cur.execute(
            """SELECT t.text, SUM(q.execution_count), SUM(q.total_rows)
               FROM sys.dm_exec_query_stats q CROSS APPLY sys.dm_exec_sql_text(q.sql_handle) t
               WHERE t.text LIKE '%dbo%' AND t.text NOT LIKE '%dm_exec%' AND t.text NOT LIKE '%sys.%'
               GROUP BY t.text"""
        )
        return {r[0]: (r[0], int(r[1]), int(r[2]), None) for r in cur.fetchall()}


def _pg_admin(database: str) -> pg8000.native.Connection:
    return pg8000.native.Connection(
        user="refdata_admin",
        password=settings.setting("REFDATA_ADMIN_PASSWORD"),
        host="localhost",
        port=settings.pg_port(),
        database=database,
    )


def _mssql(user: str, password: str, database: str):
    return pytds.connect(
        server="localhost",
        port=settings.mssql_port(),
        database=database,
        user=user,
        password=password,
        autocommit=True,
    )


def _mssql_admin():
    return _mssql("sa", settings.setting("REFDATA_MSSQL_SA_PASSWORD"), "master")


def _mysql(user: str, password: str, database: str | None):
    return pymysql.connect(
        host="127.0.0.1",
        port=settings.mysql_port(),
        user=user,
        password=password,
        database=database,
        autocommit=True,
    )


def _mysql_admin_login() -> tuple[str, str]:
    return "root", settings.setting("REFDATA_ADMIN_PASSWORD")
