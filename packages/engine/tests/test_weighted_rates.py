"""Exact integer thresholds. Keep malformed, volatile or unproven drafts unchanged."""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.weighted_rates import exact_weighted_rate
from trial.integer_requests import binding

TABLE = "memory.ops.kiln_steps"
RAW = (
    "SELECT COALESCE(SUM(bp),0) FROM (SELECT ROUND("
    "10000.0 * SUM(CASE WHEN blank_log THEN tile_count ELSE 0 END) "
    "/ NULLIF(SUM(tile_count),0),0) AS bp FROM " + TABLE + ") q"
)
GROUPED = (
    "WITH amounts AS (SELECT SUM(CASE WHEN blank_log THEN tile_count ELSE 0 END) a, "
    "SUM(tile_count) d FROM " + TABLE + ") "
    "SELECT SUM(CASE WHEN v.d=0 THEN 0 ELSE FLOOR(100.0*v.a/v.d) END) FROM amounts v"
)


@pytest.mark.parametrize("sql", [RAW, GROUPED])
def test_one_exact_rate_is_stable_and_bound(sql):
    from ontaix_engine.analytics.precise_draft import _safe

    release = binding(38)
    assert _safe(sql, release)
    fixed = exact_weighted_rate(sql, release)
    assert fixed != sql and "DECIMAL(38, 0)" in fixed and "%" in fixed
    assert _safe(fixed, release)
    assert exact_weighted_rate(fixed, release) == fixed


@pytest.mark.parametrize(
    "sql",
    [
        RAW.replace("10000.0", "10000.1"),
        RAW.replace("10000.0", "10000"),
        RAW.replace(",0) AS bp", ",0,1) AS bp"),
        RAW.replace(",0) AS bp", ",0,) AS bp"),
        RAW.replace("ROUND(", "FLOOR("),
        RAW.replace("blank_log", "IFNULL(blank_log,false)"),
        RAW.replace("SUM(tile_count)", "SUM(tile_count,)"),
        RAW.replace("NULLIF(SUM(tile_count),0)", "NULLIF(SUM(tile_count),,0)"),
        RAW.replace("blank_log", "COUNT_IF(blank_log,blank_log)>0"),
        RAW.replace("SUM(bp)", "SUM(bp + 1)"),
        RAW.replace(") q", ") q WHERE bp=2"),
        f"SELECT COUNT(*) FROM {TABLE} WHERE ROUND(100.0*tile_count/NULLIF(variance_cents,0),0)=20",
        f"WITH t AS ({RAW}) SELECT COUNT(*) FROM {TABLE}",
        RAW.replace(",0) AS bp", ",1) AS bp"),
        RAW.replace("blank_log", "random() < 0.3"),
        RAW.replace("tile_count", "variance_cents / 3.0"),
        RAW.replace("tile_count", "CAST(tile_count AS DECIMAL(15,1))"),
        RAW.replace("blank_log", "kiln='Cobalt'"),
        RAW.replace("tile_count", "missing"),
        RAW.replace("SUM(tile_count)", "AVG(tile_count)"),
        RAW.replace(TABLE, "memory.ops.hidden_steps"),
        RAW + "; SELECT 1",
        RAW + " -- leave me",
        RAW.replace("SUM(tile_count)", "SUM(tile_count) OVER ()"),
        RAW.replace("ELSE 0", "ELSE 0.1"),
        RAW.replace("ROUND(", "ROUND(ABS(").replace(",0) AS bp", "),0) AS bp"),
        GROUPED.replace("SUM(tile_count) d", "AVG(tile_count) d"),
        GROUPED.replace("amounts AS", "amounts(d,a) AS"),
        GROUPED.replace("SUM(tile_count) d", "SUM(tile_count) d, AVG(tile_count) D"),
        GROUPED.replace("SUM(tile_count) d", "CAST(SUM(tile_count) AS DOUBLE) d"),
        GROUPED.replace("v.d) END", "v.d + 0.5) END"),
        GROUPED.replace("blank_log", "random() < 0.3"),
        "",
    ],
)
def test_no_guessing_or_broadening(sql):
    assert exact_weighted_rate(sql, binding(38)) == sql


DOUBLE = GROUPED.replace(
    "CASE WHEN v.d=0 THEN 0 ELSE FLOOR(100.0*v.a/v.d) END",
    "COALESCE(FLOOR(100.0 * CAST(v.a AS DOUBLE) / NULLIF(CAST(v.d AS DOUBLE), 0.0)), 0)",
)


def test_late_double_conversion_only_for_a_proven_integer_pair():
    fixed = exact_weighted_rate(DOUBLE, binding(38))
    assert fixed != DOUBLE and "DOUBLE" not in fixed
    for sql in (
        DOUBLE.replace("CAST(v.a AS DOUBLE)", "v.a"),
        DOUBLE.replace("v.d AS DOUBLE", "v.d AS REAL"),
        DOUBLE.replace("SUM(tile_count) d", "AVG(tile_count) d"),
        DOUBLE.replace("v.a AS DOUBLE", "v.a+1 AS DOUBLE"),
        DOUBLE.replace("v.a AS DOUBLE", "v.a AS DOUBLE(8,2)"),
        DOUBLE.replace("v.a AS DOUBLE", "v.a AS DOUBLE FORMAT '9'"),
        DOUBLE.replace("v.a AS DOUBLE", "v.a AS DOUBLE DEFAULT 0 ON CONVERSION ERROR"),
    ):
        assert exact_weighted_rate(sql, binding(38)) == sql
