"""T-002, limits: statement timeout at the source and in Trino, row limit, concurrent queries.

Informs FR-DAT-05 (statement timeout, row limit, maximum concurrent queries, enforced before submission
and at the data source session) and the suite "Data source limits" of the test plan.
"""

from __future__ import annotations

import threading
import time

import pytest

from trial import conformance, sources, trino_client, workload

pytestmark = pytest.mark.stack
SOURCES = ["erp", "fin", "wms", "wms_server_prepare"]
# MySQL with the driver default cannot be stopped by Trino: see test_cancellation.py.
CANCELLABLE = ["erp", "fin", "wms_server_prepare"]
ROW_LIMIT = 1000
LARGE_TABLE = {
    "erp": ("erp.purchasing.po_item", "SELECT * FROM purchasing.po_item"),
    "fin": ("fin.dbo.invoice_line", "SELECT * FROM dbo.invoice_line"),
    "wms": ("wms.wms.wareneingang_position", "SELECT * FROM wms.wareneingang_position"),
    "wms_server_prepare": (
        "wms_server_prepare.wms.wareneingang_position",
        "SELECT * FROM wms.wareneingang_position",
    ),
}


@pytest.mark.parametrize("catalog", SOURCES)
def test_t002_source_statement_timeout_ends_the_statement(catalog, recorder):
    """T-002 / FR-DAT-05: the source's own timeout, set on the catalog's connection, ends a long statement."""
    mark = workload.marker()
    run = trino_client.run(workload.heavy_pass_through(catalog, mark))
    gone = sources.wait_until_gone(catalog, mark, timeout_s=30)
    recorder.add(
        "source_timeout",
        {
            "catalog": catalog,
            "configured_s": workload.SOURCE_TIMEOUT_S,
            "elapsed_s": round(run.elapsed_ms / 1000, 2),
            "error": run.error,
            "still_running_at_source_after_s": gone,
        },
    )
    assert run.error is not None and workload.SOURCE_TIMEOUT_ERROR[catalog] in run.error
    assert workload.SOURCE_TIMEOUT_S - 1 <= run.elapsed_ms / 1000 <= workload.SOURCE_TIMEOUT_S + 15
    assert gone is not None


@pytest.mark.parametrize("catalog", CANCELLABLE)
def test_t002_trino_run_time_limit_stops_the_source_statement(catalog, recorder):
    """T-002 / FR-DAT-05: a Trino time limit shorter than the source's ends the query, and the source stops."""
    mark = workload.marker()
    bg = workload.Background(workload.heavy_pass_through(catalog, mark), session={"query_max_run_time": "5s"})
    bg.start()
    seen = sources.wait_until_active(catalog, mark, timeout_s=15)
    run = bg.join()
    gone = sources.wait_until_gone(catalog, mark, timeout_s=30)
    recorder.add(
        "trino_time_limit",
        {
            "catalog": catalog,
            "limit_s": 5,
            "seen_at_source_after_s": seen,
            "trino_elapsed_s": round(run.elapsed_ms / 1000, 2),
            "error_name": run.error_name,
            "source_stopped_after_failure_s": None if gone is None else round(gone, 2),
        },
    )
    assert seen is not None
    assert run.error_name == "EXCEEDED_TIME_LIMIT"
    assert gone is not None and gone < 5, "the statement kept running on the source after Trino ended the query"


@pytest.mark.parametrize("catalog", SOURCES)
def test_t002_row_limit_reaches_the_source(catalog, recorder):
    """T-002 / FR-DAT-05: a row limit is applied at the source on both routes, so no more rows than it move."""
    table, native = LARGE_TABLE[catalog]
    planner = trino_client.run(f"SELECT * FROM {table} LIMIT {ROW_LIMIT + 1}")
    plan = trino_client.explain(f"SELECT * FROM {table} LIMIT {ROW_LIMIT + 1}")
    passed = trino_client.run(f"{conformance.pass_through(catalog, native)} LIMIT {ROW_LIMIT + 1}")
    recorder.add(
        "row_limit",
        {
            "catalog": catalog,
            "limit": ROW_LIMIT + 1,
            "trino": {"rows_out": len(planner.rows), "rows_from_source": planner.rows_from_source},
            "pass_through": {"rows_out": len(passed.rows), "rows_from_source": passed.rows_from_source},
            "pushed": [s.pushed for s in plan.scans],
        },
    )
    assert len(planner.rows) == len(passed.rows) == ROW_LIMIT + 1
    assert planner.rows_from_source[catalog] <= ROW_LIMIT + 1
    assert passed.rows_from_source[catalog] <= ROW_LIMIT + 1


@pytest.mark.parametrize("client_source", ["ds-erp", "t002"])
def test_t002_concurrent_queries_per_data_source(client_source, recorder):
    """T-002 / FR-DAT-05: the resource group of a data source lets two of its queries run at once.

    The client source "ds-erp" selects the resource group of erp (at most two running); "t002" selects the
    general group, which shows what Trino does without the limit.
    """
    mark = workload.marker()
    started = time.perf_counter()
    jobs = [
        workload.Background(workload.sleep_pass_through("erp", mark, 3), source=client_source).start() for _ in range(6)
    ]
    peak = 0
    done = threading.Event()

    def watch():
        nonlocal peak
        while not done.is_set():
            peak = max(peak, sum(1 for q in sources.active("erp") if mark in (q or "")))
            time.sleep(0.1)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    runs = [job.join() for job in jobs]
    done.set()
    watcher.join()
    wall = time.perf_counter() - started
    recorder.add(
        "concurrency",
        {
            "client_source": client_source,
            "queries": 6,
            "each_s": 3,
            "peak_running_at_source": peak,
            "wall_s": round(wall, 2),
            "errors": [r.error for r in runs if r.error],
        },
    )
    assert all(r.error is None for r in runs)
    if client_source == "ds-erp":
        assert peak <= 2
        assert wall >= 9
    else:
        assert peak > 2
