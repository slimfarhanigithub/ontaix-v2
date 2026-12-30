"""Only extend accumulation for proved inputs, without rewriting the final operation."""

import pytest

from ontaix_engine.analytics.derived_sums import widen_derived
from ontaix_engine.analytics.wide_sums import widen_sums
from trial.holdout_policy import screen
from trial.holdout_requests import binding


@pytest.mark.parametrize("qualifier", ["", "x."])
def test_scoped_projection_across_stars(qualifier):
    sql = f"""WITH first_set AS (
    SELECT parcel_id, pieces AS n, event_id,
    MIN(event_day) FILTER (WHERE handling_kind = 'I') OVER (PARTITION BY parcel_id) AS start_day
    FROM memory.ops.parcel_events
    ), marked AS (
      SELECT {qualifier}*, ROW_NUMBER() OVER (PARTITION BY parcel_id ORDER BY event_id) AS position_no
      FROM first_set AS x
    ) SELECT COALESCE(SUM(n), 0) FROM marked WHERE position_no=1"""
    r = binding(34)
    assert widen_sums(sql, r) == sql
    wide = widen_derived(sql, r)
    assert "SUM(CAST(n AS DECIMAL(38,0)))" in wide and "FILTER" not in wide
    assert "WHERE position_no=1" in wide and screen(wide, 34) is None
    assert widen_derived(wide, r) == wide


def test_implicit_aliases_and_first_and_last_boundaries():
    sql = """SELECT SUM(GREATEST(last_day - first_day, 0))
    FROM (SELECT FIRST_VALUE(daily_total) OVER (PARTITION BY parcel_id ORDER BY event_day) AS first_day,
    LAST_VALUE(daily_total) OVER (PARTITION BY parcel_id ORDER BY event_day
    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS last_day
    FROM (SELECT parcel_id, event_day, SUM(adjustment_cents) AS daily_total
    FROM memory.ops.parcel_events GROUP BY parcel_id, event_day) totals) extremes"""
    assert widen_derived(sql, binding(34)) == sql.replace(
        "SUM(adjustment_cents)", "SUM(CAST(adjustment_cents AS DECIMAL(38,0)))"
    )


@pytest.mark.parametrize("joined", [True, False])
def test_simple_case_over_signed_quantities(joined):
    sql = """SELECT COALESCE(SUM(CASE m.movement_code WHEN 'C' THEN m.tools
    WHEN 'W' THEN -m.tools ELSE 0 END), 0) FROM memory.ops.tool_movements AS m"""
    if joined:
        sql = (
            sql.replace("FROM ", "FROM memory.ops.agreements AS a LEFT JOIN ")
            + " ON a.agreement_id=m.agreement_id"
        )
    r = binding(37)
    wide = widen_derived(sql, r)
    assert wide == sql.replace("SUM(CASE", "SUM(CAST(CASE").replace("END),", "END AS DECIMAL(38,0))),")
    assert screen(wide, 37) is None and widen_derived(wide, r) == wide


def test_null_safe_note_predicate_kept():
    sql = """WITH src AS (SELECT work_note, charge_cents FROM memory.ops.meter_jobs),
    marked AS (SELECT o.* FROM src AS o)
    SELECT SUM(charge_cents) FROM marked WHERE work_note IS DISTINCT FROM 'HOLD'"""
    assert widen_derived(sql, binding(36)) == sql.replace(
        "SUM(charge_cents)", "SUM(CAST(charge_cents AS DECIMAL(38,0)))"
    )
