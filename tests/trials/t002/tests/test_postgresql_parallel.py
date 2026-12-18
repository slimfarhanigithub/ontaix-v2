"""T-002: PostgreSQL runs a statement passed through Trino without parallel workers.

PostgreSQL runs the parallel part of a plan in the leader alone when the client asks for the rows with a
fetch count, as the JDBC driver of Trino does. The same statement run directly uses parallel workers. Measured on the
large scan of TPC-H (lineitem, 6,001,215 rows): not comparable to TPC results, internal use only.
Informs NFR-PRF-03 (time added by the route) and the route by default for PostgreSQL.
"""

from __future__ import annotations

import threading
import time

import pytest

from trial import conformance, sources, workload

pytestmark = [pytest.mark.stack, pytest.mark.tpch]


def test_t002_postgresql_pass_through_runs_without_parallel_workers(recorder):
    case = conformance.case("tpch-large-scan")
    mark = workload.marker()
    native = case.native.replace("count(*) AS n", f"count(*) AS {mark}")

    direct_peak, direct_ms = _peak_workers(mark, lambda: sources.direct("tpch", native))
    passed_peak, passed_ms = _peak_workers(
        mark, lambda: workload.Background(conformance.pass_through("tpch", native)).start().join()
    )
    recorder.add(
        "postgresql_parallel",
        {
            "case": case.id,
            "label": "not comparable to TPC results, internal use only",
            "direct": {"peak_parallel_workers": direct_peak, "elapsed_ms": round(direct_ms, 1)},
            "pass_through": {"peak_parallel_workers": passed_peak, "elapsed_ms": round(passed_ms, 1)},
        },
    )
    assert direct_peak >= 1
    assert passed_peak == 0


def _peak_workers(mark: str, run) -> tuple[int, float]:
    peak = 0
    done = threading.Event()

    def watch():
        nonlocal peak
        while not done.is_set():
            peak = max(peak, sources.parallel_workers("tpch", mark))
            time.sleep(0.2)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    started = time.perf_counter()
    run()
    elapsed = (time.perf_counter() - started) * 1000
    done.set()
    watcher.join()
    return peak, elapsed
