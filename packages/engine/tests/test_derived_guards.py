"""Guard the input text before any intermediate compiler rewrites it."""

from ontaix_engine.analytics.derived_sums import widen_derived
from trial.holdout_requests import binding


def test_window_normalization_cannot_erase_a_bad_argument():
    sql = """SELECT SUM(tools) FROM (SELECT tools, MIN(movement_day,) FILTER (WHERE movement_code = 'C')
    OVER (PARTITION BY agreement_id) AS d FROM memory.ops.tool_movements) x"""
    assert widen_derived(sql, binding(37)) == sql


def test_direct_join_cannot_export_unsigned_measure_into_another_scope():
    sql = """SELECT SUM(tools) FROM (SELECT m.tools FROM memory.ops.agreements AS p
    LEFT JOIN memory.ops.tool_movements AS m ON m.agreement_id=p.agreement_id) items"""
    assert widen_derived(sql, binding(37)) == sql


def test_case_insensitive_shadow_does_not_change_the_type_of_a_signed_amount():
    from ontaix_engine.analytics.wide_sums import widen_sums

    sql = """WITH src AS (SELECT tools, fee_cents FROM memory.ops.tool_movements),
    amounts AS (SELECT tools FROM src), final_totals AS (
        WITH Amounts AS (SELECT fee_cents AS tools FROM src) SELECT tools FROM amounts
    ) SELECT SUM(-tools) FROM final_totals"""
    for compile_sql in (widen_sums, widen_derived):
        assert compile_sql(sql, binding(37)) == sql


def test_window_normalization_rejects_an_empty_argument_before_drafting():
    from ontaix_engine.analytics.filtered_windows import compile_window_filters

    sql = """SELECT SUM(tools) FROM (SELECT tools, MIN(movement_day,) FILTER (WHERE movement_code = 'C')
    OVER (PARTITION BY agreement_id) AS d FROM memory.ops.tool_movements) x"""
    assert compile_window_filters(sql, binding(37)) == sql


def test_consumer_column_list_cannot_exchange_units_and_cents():
    from ontaix_engine.analytics.wide_sums import widen_sums

    sql = """WITH src AS (SELECT tools, fee_cents FROM memory.ops.tool_movements)
    SELECT SUM(-m.tools) FROM src AS m (fee_cents, tools)"""
    assert widen_sums(sql, binding(37)) == sql
    assert widen_derived(sql, binding(37)) == sql
