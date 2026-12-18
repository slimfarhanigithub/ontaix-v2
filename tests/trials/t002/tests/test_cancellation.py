"""T-002, cancellation: a running query cancelled in Trino really stops on the source; Pause of a data source.

Informs FR-DAT-05 (a Pause control that cancels and blocks all queries at once). The source is watched
with its own view of running statements: pg_stat_activity, sys.dm_exec_requests, the MySQL process list.
"""

from __future__ import annotations

import time

import pytest

from trial import sources, trino_client, workload

pytestmark = pytest.mark.stack
STOP_WITHIN_S = 5


@pytest.mark.parametrize("catalog", ["erp", "fin", "wms_server_prepare"])
def test_t002_cancel_pass_through_stops_the_source_statement(catalog, recorder):
    """T-002: a pass-through statement killed in Trino stops on its data source."""
    mark = workload.marker()
    bg = workload.Background(workload.heavy_pass_through(catalog, mark), source="t002-cancel").start()
    seen = sources.wait_until_active(catalog, mark, timeout_s=15)
    assert seen is not None, "the statement never appeared on the source"
    time.sleep(1)
    (query_id,) = workload.queries_of("t002-cancel")
    trino_client.kill(query_id)
    gone = sources.wait_until_gone(catalog, mark, timeout_s=30)
    run = bg.join()
    recorder.add(
        "cancellation",
        {
            "route": "pass_through",
            "catalog": catalog,
            "seen_at_source_after_s": round(seen, 2),
            "stopped_at_source_after_kill_s": None if gone is None else round(gone, 2),
            "trino_state": run.state,
            "error": run.error,
        },
    )
    assert run.state == "FAILED"
    assert gone is not None and gone < STOP_WITHIN_S


def test_t002_mysql_driver_default_keeps_a_cancelled_pass_through_running(recorder):
    """T-002: with the driver default, MySQL runs a pass-through statement while Trino analyses the query.

    Trino cannot cancel that execution: it runs on until the source's own statement timeout. With
    server-side prepared statements (catalog wms_server_prepare) the same statement stops at once.
    """
    mark = workload.marker()
    bg = workload.Background(workload.heavy_pass_through("wms", mark), source="t002-cancel").start()
    seen = sources.wait_until_active("wms", mark, timeout_s=15)
    assert seen is not None
    time.sleep(1)
    (query_id,) = workload.queries_of("t002-cancel")
    trino_client.kill(query_id)
    killed_after = seen + 1
    gone = sources.wait_until_gone("wms", mark, timeout_s=40)
    run = bg.join()
    recorder.add(
        "cancellation",
        {
            "route": "pass_through",
            "catalog": "wms (driver default)",
            "seen_at_source_after_s": round(seen, 2),
            "stopped_at_source_after_kill_s": None if gone is None else round(gone, 2),
            "trino_state": run.state,
            "error": run.error,
        },
    )
    assert run.state == "FAILED"
    assert gone is not None
    # The statement ends with the source's own timeout, not with the kill.
    assert gone > STOP_WITHIN_S
    assert killed_after + gone <= workload.SOURCE_TIMEOUT_S + STOP_WITHIN_S


@pytest.mark.tpch
def test_t002_cancel_planner_scan_stops_the_source_statement(recorder):
    """T-002: a large scan planned by Trino, killed while rows stream, stops on the source (tpch lineitem)."""
    con = trino_client.connect()
    cur = con.cursor()
    cur.execute("SELECT l_orderkey, l_comment FROM tpch.public.lineitem")
    cur.fetchmany(10)  # rows stream; the client then stops reading, as a slow reader would
    seen = sources.wait_until_active("tpch", "l_comment", timeout_s=15)
    query_id = cur.query_id
    trino_client.kill(query_id)
    gone = sources.wait_until_gone("tpch", "l_comment", timeout_s=30)
    state = trino_client.query_state(query_id)
    con.close()
    recorder.add(
        "cancellation",
        {
            "route": "trino",
            "catalog": "tpch",
            "seen_at_source_after_s": seen,
            "stopped_at_source_after_kill_s": None if gone is None else round(gone, 2),
            "trino_state": state,
        },
    )
    assert seen is not None
    assert state == "FAILED"
    assert gone is not None and gone < STOP_WITHIN_S


def test_t002_pause_cancels_running_and_queued_queries_of_a_data_source(recorder):
    """T-002 / FR-DAT-05 Pause: every query of the data source, running or queued, ends; the source is idle."""
    mark = workload.marker()
    jobs = [workload.Background(workload.heavy_pass_through("erp", mark), source="ds-erp").start() for _ in range(3)]
    seen = sources.wait_until_active("erp", mark, timeout_s=15)
    time.sleep(1)
    before = workload.queries_of("ds-erp")
    started = time.perf_counter()
    killed = workload.pause("ds-erp")
    gone = sources.wait_until_gone("erp", mark, timeout_s=30)
    runs = [job.join() for job in jobs]
    recorder.add(
        "pause",
        {
            "catalog": "erp",
            "queries": 3,
            "running_or_queued_before": len(before),
            "killed": len(killed),
            "source_idle_after_s": None if gone is None else round(gone, 2),
            "pause_took_s": round(time.perf_counter() - started, 2),
            "states": [r.state for r in runs],
        },
    )
    assert seen is not None
    assert len(killed) == 3
    assert all(r.state == "FAILED" for r in runs)
    assert gone is not None and gone < STOP_WITHIN_S
