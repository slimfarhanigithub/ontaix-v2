"""A decimal or floating-point average of a binary projection needs only one rounding."""

import pytest

from ontaix_engine.analytics.projected_percentages import exact_projected_percentage
from trial.holdout_requests import release

REL = release(34)
INNER = (
    "SELECT parcel_id, MAX(CASE WHEN hold_line THEN 1 ELSE 0 END) AS flag "
    "FROM memory.ops.parcel_events GROUP BY parcel_id"
)
EXPR = "AVG(flag * 100.0)"
SQL = f"WITH x AS ({INNER}) SELECT COALESCE(CAST(FLOOR({EXPR}+0.5) AS bigint),0) AS pct FROM x"


@pytest.mark.parametrize("scale", ["100.0", "10000"])
@pytest.mark.parametrize(
    "expr", ["AVG(flag * {s})", "AVG({s} * x.flag)", "{s} * AVG(CAST(flag AS DOUBLE))", "AVG(flag) * {s}"]
)
@pytest.mark.parametrize("agg", ["MAX", "MIN"])
@pytest.mark.parametrize("cte", [True, False])
def test_shared_arithmetic(cte, agg, expr, scale):
    raw = (
        SQL if cte else SQL.removeprefix(f"WITH x AS ({INNER}) ").removesuffix("FROM x") + f"FROM ({INNER}) x"
    )
    raw = raw.replace("MAX", agg).replace(EXPR, expr.format(s=scale))
    result = exact_projected_percentage(raw, REL)
    assert result != raw and "AVG(" not in result and " % " in result
    assert "COUNT_IF(" in result and "COUNT(*)" not in result and "NULLIF(COUNT(" in result
    assert result.startswith(raw.split("FLOOR")[0])
    assert result.endswith(raw.split("+0.5)")[1])
    assert exact_projected_percentage(result, REL) == result


@pytest.mark.parametrize(
    "before,after",
    [
        ("THEN 1", "THEN 2"),
        ("ELSE 0", "ELSE NULL"),
        (" ELSE 0", ""),
        ("MAX(", "SUM("),
        ("MAX(", "COUNT("),
        (" END)", " END,2)"),
        ("THEN 1", "THEN -1"),
        ("AS flag", "AS alias"),
        ("MAX(", "MAX(DISTINCT "),
        ("hold_line", "unknown_flag"),
        ("x AS", "x(a,b) AS"),
        ("x AS", "RECURSIVE x AS"),
        ("FROM x", "FROM x AS source(a,flag)"),
        ("FROM x", "FROM x JOIN x AS y ON x.parcel_id=y.parcel_id"),
        ("parcel_id, MAX", "parcel_id, 7 AS flag, MAX"),
        ("parcel_id, MAX", "*, MAX"),
        ("FROM x", "FROM x TABLESAMPLE BERNOULLI (10)"),
        ("THEN 1", "THEN 1." + "0" * 40),
        ("100.0", "100.5"),
        ("100.0", "50.0"),
        ("AVG(flag", "AVG(DISTINCT flag"),
        ("AVG(flag", "AVG(CAST(flag AS VARCHAR)"),
        ("AVG(flag", "AVG(parcel_id"),
        (EXPR, "100.0 * AVG(flag+1)"),
        (EXPR, "AVG(flag * 100.0) FILTER (WHERE flag>0)"),
        (EXPR, "AVG(flag * 100.0) OVER ()"),
        (EXPR, "100 * AVG(TRY_CAST(flag AS DOUBLE))"),
        ("+0.5)", "+0.4)"),
        ("+0.5)", "+0.5,1)"),
        ("AS pct", "AS pct, COUNT(*) AS n"),
        ("FROM x", "FROM x /* keep */"),
        ("FROM x", "FROM other.ops.x"),
        ("memory.ops", "hidden.ops"),
        ("hold_line", "hub='Blocked'"),
    ],
)
def test_decline_if_scope_or_math_is_unclear(before, after):
    raw = SQL.replace(before, after)
    assert raw != SQL
    assert exact_projected_percentage(raw, REL) == raw


def test_nulls_are_excluded_from_both_counts():
    raw = SQL.replace(" GROUP BY parcel_id", "").replace("parcel_id, ", "")
    updated = exact_projected_percentage(raw, REL)
    assert updated != raw and "NULLIF(COUNT(flag), 0)" in updated


@pytest.mark.parametrize("d", [38, 39, 40])
def test_one_consistent_compiler_on_all_three_paths(d):
    from trial.candidate_adapter import assess
    from trial.integer_requests import ARMS
    from trial.integer_requests import release as recent
    from trial.suggestion_catalog import compact

    r = recent(d)
    sql = (
        SQL.replace("memory.ops.parcel_events", r.table)
        .replace("hold_line", r.fields[8])
        .replace("parcel_id", r.fields[1])
    )
    results = []
    for arm in ARMS:
        item = dict(arm=arm, domain=d, question="Percentage with the verified mark", skip=None)
        raw = compact(dict(answerable=True, sql=sql, missing=[])) if arm == "native" else sql
        payload = dict(choices=[dict(message=dict(role="assistant", content=raw), finish_reason="stop")])
        parsed = None if arm == "native" else dict(sql=sql)
        result = assess(item, payload, parsed, projected=True)
        assert result.kind == "sql" and result.sql and " % " in result.sql
        results.append(result.sql)
    assert len(set(results)) == 1


def test_rounding_at_final_step():
    sql = SQL.replace("FLOOR(AVG(flag * 100.0)+0.5)", "ROUND(AVG(flag * 100.0),0)")
    revised = exact_projected_percentage(sql, REL)
    assert revised != sql and " % " in revised
    assert exact_projected_percentage(sql.replace(",0) AS bigint", ",1) AS bigint"), REL) == sql.replace(
        ",0) AS bigint", ",1) AS bigint"
    )
