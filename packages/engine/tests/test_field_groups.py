"""Compilation boundaries for typed group conditions."""

import pytest

from trial.field_groups import grouped
from trial.portable_fixtures import binding
from trial.relation_program import compile_bound, widened


@pytest.mark.parametrize(
    "expression",
    [
        "COUNT(DISTINCT IF(status='C', area, NULL))",
        "COUNT(DISTINCT CASE WHEN status='C' THEN area END)",
        "COUNT(DISTINCT area) FILTER (WHERE status='C')",
    ],
)
def test_distinct_omits_nonmatches_and_presence_counts_rows(expression: str) -> None:
    having = f"({expression} > COUNT(DISTINCT IF(status='P', area, NULL))) AND count_if(status='P') > 0"
    plan = grouped(binding(52), "entity", having, [])
    group, keep = plan["steps"]
    assert group[:2] == ["group", ["entity"]]
    assert plan["result"] == ["distinct", "entity"]
    assert keep[0] == "filter" and keep[1][0] == "and"
    comparison, guard = keep[1][1:]
    assert comparison[0] == "gt" and guard[0] == "gt" and guard[2] == 0
    for key, code in zip(comparison[1:], ("C", "P"), strict=True):
        assert group[2][key] == ["distinct", ["if", ["eq", "status", ["state", code]], "area"]]
    assert group[2][guard[1]] == ["count_if", ["eq", "status", ["state", "P"]]]


def test_filtered_sums_keep_signed_contributions_and_are_widenable() -> None:
    release = binding(51)
    filters = [["filter", ["eq", "area", ["place", "Amber"]]]]
    plan = grouped(
        release,
        "day",
        "SUM(CASE WHEN flag THEN cents ELSE 0 END) > SUM(cents) FILTER (WHERE status='B') "
        "AND (SUM(units) >= 1 AND SUM(cents) > -25)",
        filters,
    )
    scope, derive, group, keep = plan["steps"]
    assert scope == filters[0] and len(filters) == 1
    assert group[:2] == ["group", ["day"]] and plan["result"] == ["distinct", "day"]
    _, pair, units, charge = keep[1]
    assert pair[0] == "gt" and derive[0] == "derive"
    for key, predicate in zip(pair[1:], ("flag", ["eq", "status", ["state", "B"]]), strict=True):
        operation, field = group[2][key]
        assert operation == "sum" and derive[1][field] == ["if", predicate, "cents", 0]
    assert units[0] == "ge" and units[2] == 1 and group[2][units[1]] == ["sum", "units"]
    assert charge[0] == "gt" and charge[2] == -25 and group[2][charge[1]] == ["sum", "cents"]
    assert widened(plan, release).count("DECIMAL(38, 0)") == 4


def test_related_area_group_applies_budget_before_event_scope() -> None:
    filters = [["filter", ["gt", "budget", 50]], ["filter", "flag"]]
    plan = grouped(binding(52), "area", "COUNT(DISTINCT day) >= 2 AND count(*) <> 3", filters)
    assert plan["grain"] == "detail" and plan["steps"][:2] == filters
    group, keep = plan["steps"][2:]
    assert group[:2] == ["group", ["area"]] and plan["result"] == ["distinct", "area"]
    _, days, rows = keep[1]
    assert days[0] == "ge" and days[2] == 2 and group[2][days[1]] == ["distinct", "day"]
    assert rows[0] == "ne" and rows[2] == 3 and group[2][rows[1]] == ["count"]


@pytest.mark.parametrize(
    "having", ["COUNT(*) = 0", "COUNT_IF(flag) < 1", "SUM(cents) <= 0", "COUNT_IF(flag) = COUNT(*)"]
)
def test_qualifying_empty_groups_preserve_parent_and_detail_scopes(having: str) -> None:
    release = binding(52)
    budget = ["filter", ["ge", "budget", 10]]
    zone = ["eq", "region", ["zone", "Heath"]]
    area = ["eq", "area", ["place", "Pulley"]]
    plan = grouped(release, "entity", having, [budget, ["filter", ["and", zone, area]]])
    assert plan["grain"] == "parent" and plan["rollup"]
    assert plan["before"] == [["filter", area]]
    assert plan["steps"][:-1] == [budget, ["filter", zone]]
    prepared = compile_bound(plan, release)
    assert "LEFT JOIN" in prepared.sql and "COALESCE(d._" in prepared.sql


def test_nested_conjunction_keeps_all_event_conditions_before_the_rollup() -> None:
    zone = ["eq", "region", ["zone", "Heath"]]
    area = ["eq", "area", ["place", "Pulley"]]
    filters = [["filter", ["and", "flag", ["and", zone, area]]]]
    plan = grouped(binding(52), "entity", "COUNT(*) <> 1", filters)
    assert plan["steps"] == [["filter", zone], ["filter", ["ne", next(iter(plan["rollup"])), 1]]]
    assert plan["before"] == [["filter", ["and", "flag", area]]]


def test_repeated_guards_do_not_exhaust_the_calculation_columns() -> None:
    having = " AND ".join(f"SUM(IF(flag, cents, 0)) > {n} AND count_if(flag) <> {n}" for n in range(4))
    plan = grouped(binding(52), "entity", having, [])
    derive, group, keep = plan["steps"]
    assert len(derive[1]) == 1 and len(group[2]) == 2
    assert len(keep[1]) == 9


@pytest.mark.parametrize(
    "expression",
    ["COUNT(CASE WHEN flag THEN 1 END)", "SUM(IF(flag, 1, 0))", "COUNT(*) FILTER (WHERE flag)"],
)
def test_conditional_row_count_is_not_a_distinct_constant(expression: str) -> None:
    plan = grouped(binding(51), "entity", f"{expression} > 1", [])
    group, keep = plan["steps"]
    assert group[2][keep[1][1]] == ["count_if", "flag"]


@pytest.mark.parametrize(
    "having",
    [
        "COUNT_IF(status='B') > 0",
        "COUNT_IF(area='Gasket') = 1",
        "COUNT_IF(flag, true) > 0",
        "COUNT(DISTINCT area, day) = 2",
        "COUNT(DISTINCT t.area) = 2",
        "COUNT(DISTINCT operation_day) = 2",
        "COUNT(DISTINCT *) > 1",
        "COUNT(area, day) >= 2",
        "COUNT(DISTINCT IF(flag, area, 'Other')) > 0",
        "COUNT(CASE WHEN flag THEN 1 ELSE 0 END) > 0",
        "COUNT(CASE WHEN flag THEN 1 WHEN units > 0 THEN 1 END) > 0",
        "SUM(status) >= 2",
        "SUM(budget) > 5",
        "SUM(DISTINCT cents) > 5",
        "SUM(CASE WHEN flag THEN cents ELSE 1 END) < 0",
        "AVG(units) > 0",
        "COUNT(*) OVER () > 1",
        "COUNT(*) = (SELECT 2)",
        "COUNT(*) > 0 OR COUNT(*) = 0",
        "COUNT(*) > 1 AND 1=1",
        "COUNT(*) > 1.5",
        "COUNT(*) > 9223372036854775808",
        "COUNT(*) > 0; SELECT 1",
        " AND ".join(["COUNT(*) > 0"] * 9),
    ],
)
def test_unsupported_or_out_of_scope_conditions_fail_closed(having: str) -> None:
    with pytest.raises(ValueError):
        grouped(binding(52), "entity", having, [])


@pytest.mark.parametrize(
    ("by", "filters"),
    [
        ("id", []),
        ("region", []),
        ("entity", [["derive", {"v7": 1}]]),
        ("day", [["filter", ["eq", "area", ["place", "Gasket"]]]]),
        ("day", [["filter", "flag"], ["filter", ["gt", "budget", 0]]]),
        ("entity", [["filter", []]]),
        ("entity", [["filter", ["and"]]]),
        ("entity", [["filter", ["and", "flag"]]]),
        ("entity", [["filter", ["eq", "id", "id"]]]),
        ("entity", [["filter", "flag"], ["filter", ["gt", "budget", 0]]]),
        ("entity", [["filter", ["eq", "budget", "budget"]]]),
        ("entity", [["filter", ["and", ["gt", "budget", 0], "flag"]]]),
        ("entity", [["filter", ["or", "flag", ["eq", "region", ["zone", "Heath"]]]]]),
    ],
)
def test_invalid_grain_and_unsupported_filter_placement_fail_closed(by: str, filters: list) -> None:
    with pytest.raises(ValueError):
        grouped(binding(52), by, "COUNT(*) = 0", filters)
