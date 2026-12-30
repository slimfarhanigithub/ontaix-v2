"""Check arithmetic typing before executing any permitted synthetic read."""

import pytest
import sqlglot
from sqlglot import exp

from trial import clause_program as program
from trial.portable_admission import screen
from trial.portable_fixtures import binding


def test_arithmetic_widens_before_evaluation_and_preserves_filters():
    plan = dict(
        steps=[
            ["filter", ["and", ["gt", "units", 0], ["ge", "cents", ["mul", 9223372036854775807, "units"]]]],
            ["derive", {"v0": ["sub", "units", ["add", "cents", 1]]}],
        ],
        result=["sum", "v0"],
    )
    sql = program.widened(plan, binding(51))
    tree = sqlglot.parse_one(sql, read="trino")
    for cls in exp.Add, exp.Sub, exp.Mul:
        op = tree.find(cls)
        assert op is not None
        assert all(
            isinstance(t, exp.Cast) and "DECIMAL(38, 0)" in t.sql(dialect="trino")
            for t in (op.left, op.right)
        )
    total = tree.find(exp.Sum)
    assert total is not None and isinstance(total.this, exp.Cast)
    assert "9223372036854775807" in sql and "Woad" not in sql
    assert screen(sql, binding(51)) is None


def test_calendar_distance_truncates_both_dates_before_difference():
    plan = dict(
        grain="detail", steps=[["filter", ["eq", ["calendar_months", "opened", "day"], 1]]], result=["count"]
    )
    sql = program.widened(plan, binding(52))
    assert sql.upper().count("DATE_TRUNC") == 2
    assert "DATE_DIFF" in sql.upper() and "JOIN" in sql.upper()
    assert screen(sql, binding(52)) is None


def test_calendar_end_uses_actual_month_length_and_a_typed_date():
    plan = dict(steps=[["filter", ["lt", ["days", "day", ["month_end", "day"]], 7]]], result=["count"])
    sql = program.widened(plan, binding(53))
    assert "LAST_DAY_OF_MONTH" in sql.upper()
    assert screen(sql, binding(53)) is None


@pytest.mark.parametrize(
    "expr",
    [
        ["calendar_months", "day", "units"],
        ["calendar_months", "day"],
        ["month_end", "cents"],
        ["month_end", "day", "area"],
        ["month_end", "opened"],
        ["unknown_function", "day"],
        ["state", "bad"],
    ],
)
def test_unreleased_operators_fields_and_type_changes_fail(expr):
    with pytest.raises(ValueError):
        program.widened(dict(steps=[["derive", dict(v0=expr)]], result=["count"]), binding(53))


def test_calendar_does_not_open_a_looser_compiler():
    valid = ["derive", {"v0": ["month_end", "day"]}]
    for item in (dict(extra=True), dict(grain="parent"), dict(parent_top=[])):
        with pytest.raises(ValueError):
            program.widened(dict(steps=[valid], result=["count"], **item), binding(53))
    with pytest.raises(ValueError):
        program.widened(dict(steps=[valid] + [["filter", True]] * 6, result=["count"]), binding(53))
    with pytest.raises(ValueError):
        program.widened(
            dict(steps=[valid, ["filter", ["eq", "area", ["place", "Mesa"]]]], result=["count"]), binding(53)
        )
