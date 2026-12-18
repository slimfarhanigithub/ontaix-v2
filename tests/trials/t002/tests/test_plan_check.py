"""T-002, the plan check (ADR 0032): EXPLAIN, without running, gives what is needed to refuse a query.

Informs FR-DAT-18 and the suite "Plan check": a cross-source query whose plan would move more rows than
the limit is refused before any row leaves a data source; a single-source statement from the compiler
reaches its source as one statement.
"""

from __future__ import annotations

import pytest

from trial import conformance, plan_check, sources, trino_client

pytestmark = pytest.mark.stack

LIMIT = 50_000
CROSS = [c for c in conformance.CASES if c.operation == "cross-source"]
FILTERED_BOTH_SIDES = (
    "SELECT count(*) AS matched FROM fin.dbo.invoice i "
    "JOIN erp.purchasing.po_header o ON o.po_id = try_cast(i.purchase_order_number AS bigint) "
    "WHERE i.invoice_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25' "
    "AND o.crt_ts >= TIMESTAMP '2026-10-01 00:00:00'"
)


def test_t002_cross_source_over_the_limit_is_refused_before_any_row_leaves(recorder):
    """T-002: the plan alone refuses a cross-source query over the limit; no data statement ran at a source."""
    case = conformance.case("x-fin-erp-cast-on-erp")
    erp_capture, fin_capture = sources.start_capture("erp"), sources.start_capture("fin")
    plan = trino_client.explain(case.trino)
    decision = plan_check.check(plan, LIMIT)
    erp_reads = [s for s in sources.captured("erp", erp_capture) if (s.rows_examined or 0) > 0]
    fin_reads = [s for s in sources.captured("fin", fin_capture) if '"invoice"' in s.text and "fmtonly" not in s.text]
    recorder.add(
        "plan_check",
        {
            "case": case.id,
            "limit": LIMIT,
            "allowed": decision.allowed,
            "estimated_rows": decision.estimated_rows,
            "reasons": decision.reasons,
            "rows_read_at_erp_during_explain": sum(s.rows_examined or 0 for s in erp_reads),
            "data_statements_at_fin_during_explain": len(fin_reads),
        },
    )
    assert decision.cross_source and not decision.allowed
    assert any("no filter is applied" in r for r in decision.reasons)
    assert erp_reads == [] and fin_reads == []


def test_t002_cross_source_with_filters_at_each_source_within_the_limit_runs(recorder):
    """T-002: filters at each source and an estimate within the limit: the query runs and moves no more."""
    plan = trino_client.explain(FILTERED_BOTH_SIDES)
    decision = plan_check.check(plan, LIMIT)
    run = trino_client.run(FILTERED_BOTH_SIDES)
    recorder.add(
        "plan_check",
        {
            "case": "filtered-both-sides",
            "statement": FILTERED_BOTH_SIDES,
            "limit": LIMIT,
            "allowed": decision.allowed,
            "estimated_rows": decision.estimated_rows,
            "estimated_per_scan": {s.catalog: s.estimated_rows for s in plan.scans},
            "reasons": decision.reasons,
            "moved_per_source": run.rows_from_source,
        },
    )
    assert decision.allowed, decision.reasons
    assert sum(run.rows_from_source.values()) <= LIMIT


@pytest.mark.parametrize("case", CROSS, ids=[c.id for c in CROSS])
def test_t002_estimated_rows_against_rows_moved(case, recorder):
    """T-002: the plan's estimate of rows to move against the rows really moved, per data source.

    A data source whose scan has no estimate cannot be admitted: the plan check refuses the query.
    """
    plan = trino_client.explain(case.trino)
    run = trino_client.run(case.trino)
    decision = plan_check.check(plan, LIMIT)
    estimated: dict[str, float | None] = {}
    for scan in plan.scans:
        current = estimated.get(scan.catalog, 0.0)
        estimated[scan.catalog] = (
            None if current is None or scan.estimated_rows is None else current + scan.estimated_rows
        )
    recorder.add(
        "estimates",
        {
            "case": case.id,
            "estimated_per_source": estimated,
            "moved_per_source": run.rows_from_source,
            "filters_at_source": {s.catalog + ":" + s.table.split(" ")[0]: s.filter_at_source for s in plan.scans},
            "decision_at_limit": {"limit": LIMIT, "allowed": decision.allowed, "reasons": decision.reasons},
        },
    )
    if any(v is None for v in estimated.values()):
        assert not decision.allowed
        assert any("no estimate" in r for r in decision.reasons)


@pytest.mark.parametrize("catalog", ["erp", "fin", "wms_server_prepare"])
def test_t002_single_source_statement_reaches_its_source_as_one_statement(catalog, recorder):
    """T-002: a compiler statement passed through runs once, whole, on its source.

    MySQL is read through the catalog with server-side prepared statements; the driver default runs the
    statement twice (test below).
    """
    native = {
        "erp": "SELECT plant_id, count(*) AS n FROM purchasing.po_header GROUP BY plant_id",
        "fin": "SELECT invoice_status, COUNT_BIG(*) AS n_one_statement FROM dbo.invoice GROUP BY invoice_status",
        "wms_server_prepare": "SELECT werk, COUNT(*) AS n FROM wms.wareneingang GROUP BY werk",
    }[catalog]
    if catalog == "wms_server_prepare":
        run, executions, seen = _mysql_pass_through(catalog, native)
    else:
        capture = sources.start_capture(catalog)
        run = trino_client.run(conformance.pass_through(catalog, native))
        captured = sources.captured(catalog, capture)
        if catalog == "erp":
            # PostgreSQL: one scan of the one table, and only the result rows travel.
            executions = sum(s.calls for s in captured if s.text == "read purchasing.po_header")
            seen = [vars(s) for s in captured]
        else:
            statements = [s for s in captured if "n_one_statement" in s.text and "fmtonly" not in s.text]
            executions = sum(s.calls for s in statements)
            seen = [vars(s) for s in statements]
    recorder.add(
        "one_statement",
        {
            "catalog": catalog,
            "native": native,
            "executions_at_source": executions,
            "rows_moved": run.rows_from_source,
            "result_rows": len(run.rows),
            "seen_at_source": seen,
        },
    )
    assert run.error is None
    assert sum(run.rows_from_source.values()) == len(run.rows)
    assert executions == 1, f"the statement ran {executions} times on {catalog}"


def test_t002_mysql_driver_default_runs_a_pass_through_statement_twice(recorder):
    """T-002: with the driver default, MySQL runs a pass-through statement to describe it, then to read it.

    This is why the MySQL catalog of the product needs useServerPrepStmts=true.
    """
    native = "SELECT werk, COUNT(*) AS n_driver_default FROM wms.wareneingang GROUP BY werk"
    capture = sources.start_capture("wms")
    run, executions, counters = _mysql_pass_through("wms", native)
    statements = [vars(s) for s in sources.captured("wms", capture) if "n_driver_default" in s.text]
    recorder.add(
        "one_statement",
        {
            "catalog": "wms",
            "native": native,
            "executions_at_source": executions,
            "rows_moved": run.rows_from_source,
            "result_rows": len(run.rows),
            "seen_at_source": statements,
            "counters": counters,
        },
    )
    assert run.error is None
    assert executions == 2
    assert len(statements) == 2  # the native statement, then the same statement wrapped by Trino


def _mysql_pass_through(catalog: str, native: str):
    """Runs a pass-through on MySQL and counts the data statements that reached it.

    Each connection of the driver also sends one SELECT of its session variables when it opens, so the data
    statements are the SELECTs and prepared executions, less one per connection (one Quit each).
    """
    before = sources.mysql_counters()
    run = trino_client.run(conformance.pass_through(catalog, native))
    delta = sources.mysql_counter_delta(before, sources.mysql_counters())
    count = {kind: values[0] for kind, values in delta.items()}
    executions = (
        count.get("statement/sql/select", 0)
        + count.get("statement/com/Execute", 0)
        - count.get("statement/com/Quit", 0)
    )
    return run, executions, delta
