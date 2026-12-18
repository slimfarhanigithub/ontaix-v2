"""T-002, conformance set: equal results through each route, what is pushed down, rows moved and time.

Informs FR-DAT-18 (a single-source query sent whole, in its dialect), NFR-PRF-05 (heavy work sent to the
client's platform), NFR-PRF-03 (time added by the route) and proof P4 (identical values through each
route). Each case runs every route three times; the time is the median of the three, the rows moved are
those of the first run (they do not vary).
"""

from __future__ import annotations

import statistics
import time

import pytest

from trial import conformance, plan_check, sources, trino_client
from trial.conformance import CASES, Case
from trial.measures import rows_hash

REPEATS = 3


def _params():
    for case in CASES:
        marks = [pytest.mark.stack] + ([pytest.mark.tpch] if case.tpch else [])
        yield pytest.param(case, None, id=case.id, marks=marks)
        for variant in case.variants:
            yield pytest.param(case, variant, id=f"{case.id}+{variant}", marks=marks)


@pytest.mark.parametrize(("case", "variant"), list(_params()))
def test_t002_conformance(case: Case, variant: str | None, recorder):
    """T-002: the same question gives the same rows through Trino's planner, pass-through and the source."""
    session = _session(case, variant)
    plan = trino_client.explain(case.trino, session)
    routes: dict[str, dict] = {}
    results: dict[str, list[tuple]] = {}

    results["trino"], routes["trino"] = _measure_trino(case.trino, session, case.catalogs)
    single = len(case.catalogs) == 1 and case.native is not None
    if single and variant is None:
        sql = conformance.pass_through(case.catalogs[0], case.native)
        results["pass_through"], routes["pass_through"] = _measure_trino(sql, None, case.catalogs)
        if case.catalogs == ("wms",):
            # MySQL with server-side prepared statements: the statement runs once instead of twice.
            sql = conformance.pass_through("wms_server_prepare", case.native)
            route = "pass_through_server_prepare"
            results[route], routes[route] = _measure_trino(sql, None, ("wms_server_prepare",))
    if variant is None and (case.native is not None or case.reference is not None):
        results["direct"], routes["direct"] = _measure_direct(case)

    normalised = {name: conformance.normalise(rows) for name, rows in results.items()}
    equal = len({rows_hash(rows) for rows in normalised.values()}) == 1
    recorder.add(
        "conformance",
        {
            "case": case.id,
            "variant": variant,
            "operation": case.operation,
            "catalogs": list(case.catalogs),
            "tpch": case.tpch,
            "note": case.note,
            "statement": case.trino,
            "native": case.native,
            "plan": {
                "remote_scans": [
                    {
                        "catalog": s.catalog,
                        "pushed": s.pushed,
                        "estimated_rows": s.estimated_rows,
                        "filter_at_source": s.filter_at_source,
                    }
                    for s in plan.scans
                ],
                "left_in_trino": plan_check.work_left_in_trino(plan),
            },
            "routes": routes,
            "result_rows": len(normalised["trino"]),
            "result_hash": {name: rows_hash(rows) for name, rows in normalised.items()},
            "equal": equal,
        },
    )
    for name, rows in routes.items():
        assert rows["error"] is None, f"{name}: {rows['error']}"
    assert equal, {name: rows[:3] for name, rows in normalised.items()}
    if case.expected is not None:
        assert normalised["trino"] == [tuple(str(v) for v in case.expected)]


def _session(case: Case, variant: str | None) -> dict | None:
    if variant is None:
        return None
    return {key.format(catalog=case.catalogs[0]): value for key, value in case.variants[variant].items()}


def _measure_trino(sql: str, session: dict | None, catalogs: tuple[str, ...]) -> tuple[list[tuple], dict]:
    captures = {c: sources.start_capture(c) for c in catalogs if c in sources.ENGINE}
    runs = [trino_client.run(sql, session)]
    at_source = {c: [vars(s) for s in sources.captured(c, cap)] for c, cap in captures.items()}
    runs += [trino_client.run(sql, session) for _ in range(REPEATS - 1)]
    first = runs[0]
    return first.rows, {
        "query_id": first.query_id,
        "error": first.error,
        "rows_out": first.rows_out,
        "rows_from_source": first.rows_from_source,
        "rows_from_source_total": sum(first.rows_from_source.values()),
        "elapsed_ms": [round(r.elapsed_ms, 1) for r in runs],
        "median_ms": round(statistics.median(r.elapsed_ms for r in runs), 1),
        "at_source": at_source,
    }


def _measure_direct(case: Case) -> tuple[list[tuple], dict]:
    times, rows = [], []
    for _ in range(REPEATS):
        if case.reference is not None:
            started = time.perf_counter()
            rows = case.reference()
            times.append((time.perf_counter() - started) * 1000)
        else:
            rows, ms = sources.direct(case.catalogs[0], case.native)
            times.append(ms)
    return rows, {
        "error": None,
        "rows_out": len(rows),
        "elapsed_ms": [round(t, 1) for t in times],
        "median_ms": round(statistics.median(times), 1),
        "how": "reads of each source joined in Python" if case.reference else "native statement as ontaix_reader",
    }
