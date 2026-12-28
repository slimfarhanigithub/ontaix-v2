"""Semantic obligation guards on exact plans, with equivalent and counterexample wording.

Questions are invented for QA over the synthetic release bindings. Plans are
written from the lowering rules. Nothing is patched.
"""

import pytest

from trial.portable_fixtures import binding
from trial.span_examples import (
    ACROSS_DAYS,
    ACROSS_STATIONS,
    BOTH,
    CONTRADICTION,
    CONTRADICTION_STEPS,
    COOCCURRENCE,
    COUNTS,
    COUNTS_FILTERED,
    COUNTS_FILTERED_PLAN,
    COUNTS_LOWER,
    COUNTS_LOWER_PLAN,
    COUNTS_PLAN,
    DAILY,
    DAILY_ARTICLE,
    DAILY_ARTICLE_PLAN,
    DAILY_ARTICLE_WRONG,
    DAILY_PLAN,
    DELAY,
    DIFFERENCE,
    DIFFERENCE_PLAN,
    DRIFT,
    FAMILIES,
    FORCED_ZERO,
    INDEPENDENT,
    LEAK,
    NOT_DAILY,
    OTHER_FIELD,
    PEAK_DAY,
    PEAK_DAY_PLAN,
    SHARED_SCOPE,
    SIGNED,
    SIGNED_PLAN,
    SIGNED_WRONG,
    WINDOW_THEN_FILTER,
)
from trial.span_guard import contradicts, daily, violations
from trial.synth_examples import AMBER, BUILT, CANCELLED, COMPLETED, TINTED


def test_a_conditional_count_of_another_state_on_filtered_rows_is_forced_to_zero():
    d, q, _ = COUNTS[2]
    r = binding(d)
    assert "contradiction" in violations(q, r, FORCED_ZERO)
    # The same at parent grain: rollups are computed on the rows the "before" filters keep.
    parent = dict(
        grain="parent",
        before=[["filter", CANCELLED]],
        rollup={"v0": ["count_if", COMPLETED]},
        steps=[["filter", ["ge", "v0", 1]]],
        result=["count"],
    )
    assert contradicts(parent)
    # And on a window computed after the filter.
    windowed = dict(
        steps=[["filter", LEAK], ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}]],
        result=["count"],
    )
    assert contradicts(windowed)


@pytest.mark.parametrize("plan", [SHARED_SCOPE, OTHER_FIELD, WINDOW_THEN_FILTER, INDEPENDENT])
def test_valid_scoping_windows_and_independent_operands_are_not_contradictions(plan):
    assert not contradicts(plan)


def _admits(conds: list, value: int) -> bool:
    ops = {"lt": value.__lt__, "le": value.__le__, "gt": value.__gt__, "ge": value.__ge__, "eq": value.__eq__}
    return all(ops[op](n) for op, _, n in conds)


@pytest.mark.parametrize(
    "conds",
    [
        [["lt", "cents", 0], ["gt", "cents", 100]],
        [["lt", "cents", -100]],
        [["ge", "cents", 0], ["le", "cents", 0]],
        [["gt", "cents", 0], ["lt", "cents", 1]],
        [["ge", "cents", -100], ["le", "cents", -100]],
        [["eq", "cents", 5], ["gt", "cents", 4]],
        [["eq", "cents", 5], ["gt", "cents", 5]],
        [["le", "cents", -101], ["ge", "cents", -200]],
        [["gt", "cents", 100], ["lt", "cents", 0], ["ge", "units", 1]],
    ],
)
def test_integer_bounds_conflict_exactly_when_no_integer_meets_them(conds):
    # Confirmed numerically: every boundary lies inside the scanned range.
    cents = [c for c in conds if c[1] == "cents"]
    empty = not any(_admits(cents, v) for v in range(-1000, 1001))
    plan = dict(steps=[["filter", ["and", *conds] if len(conds) > 1 else conds[0]]], result=["count"])
    assert contradicts(plan) == empty
    # The same bounds in successive row filters.
    assert contradicts(dict(steps=[["filter", c] for c in conds], result=["count"])) == empty


def test_a_disjunction_of_bounds_and_a_signed_magnitude_are_valid():
    assert not contradicts(
        dict(steps=[["filter", ["or", ["lt", "cents", 0], ["gt", "cents", 100]]]], result=["count"])
    )
    d, q = SIGNED
    r = binding(d)
    assert violations(q, r, SIGNED_PLAN) == ()
    assert "contradiction" in violations(q, r, SIGNED_WRONG)


@pytest.mark.parametrize("d,q,plan", BUILT)
def test_every_built_synthesis_plan_is_a_positive_control(d, q, plan):
    # Plans with exactly three steps once failed closed as unreadable: a step list is no operator.
    assert violations(q, binding(d), plan) == ()


@pytest.mark.parametrize(
    "plan",
    [
        dict(steps="group entity", result=["count"]),
        dict(steps=[[["group"], ["entity"], {}]], result=["count"]),
        dict(steps=[["filter"], "report"], result=["count"]),
        dict(rollup=["v0"], steps=[], result=["count"]),
    ],
)
def test_a_malformed_plan_fails_closed(plan):
    d, q, _, _ = FAMILIES[0]
    assert "unreadable" in violations(q, binding(d), plan)


def test_malformed_grouping_keys_fail_closed_where_keys_are_read():
    d, q = DAILY[0]
    plan = dict(steps=[["group", ["entity", ["weekday", "day"]], {"v0": ["count"]}]], result=["count"])
    assert "unreadable" in violations(q, binding(d), plan)


def test_a_day_introduced_by_an_article_and_qualified_is_a_daily_threshold():
    d, q = DAILY_ARTICLE
    r = binding(d)
    assert violations(q, r, DAILY_ARTICLE_PLAN) == ()
    assert "daily" in violations(q, r, DAILY_ARTICLE_WRONG)
    assert "daily" in violations(q, r, ACROSS_STATIONS)
    # The linked tokens QA reported, read directly.
    tokens = "how many @entity had a day with more than 2 @s2 @event ? count each @entity once .".split()
    assert daily(tokens)


def test_a_day_used_as_an_anchor_or_delay_is_not_a_daily_threshold():
    d, q = DELAY
    assert "daily" not in violations(q, binding(d), COOCCURRENCE)
    for tokens in (
        "how many @entity had a @s4 @event a day after a @s2 @event ?",
        "how many @entity had a @s4 @event on the day of a @s2 @event ?",
        "how many @entity had a @s4 @event one day before a @s2 @event ?",
    ):
        assert not daily(tokens.split())


@pytest.mark.parametrize(
    "item,plan", [(COUNTS_LOWER, COUNTS_LOWER_PLAN), (COUNTS_FILTERED, COUNTS_FILTERED_PLAN)]
)
def test_count_comparisons_with_direction_and_conditions_meet_every_obligation(item, plan):
    d, q, _ = item
    r = binding(d)
    assert violations(q, r, plan) == ()
    assert "comparison" in violations(q, r, COOCCURRENCE)


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_every_development_plan_meets_every_obligation(d, q, text, plan):
    assert violations(q, binding(d), plan) == ()


@pytest.mark.parametrize("d,q,text", COUNTS)
def test_a_comparison_of_two_counts_needs_a_comparison_of_two_measures(d, q, text):
    r = binding(d)
    assert violations(q, r, COUNTS_PLAN) == ()
    assert "comparison" in violations(q, r, COOCCURRENCE)
    assert "contradiction" in violations(q, r, CONTRADICTION)
    assert "contradiction" in violations(q, r, CONTRADICTION_STEPS)


def test_co_occurrence_wording_is_not_a_comparison():
    d, q = BOTH
    r = binding(d)
    assert violations(q, r, COOCCURRENCE) == ()
    # A row equal to two states never matches, whatever the wording.
    assert "contradiction" in violations(q, r, CONTRADICTION)


def test_contradiction_is_read_inside_any_conjunction_and_across_row_filters():
    drift, leak = DRIFT, LEAK
    assert contradicts(
        dict(steps=[["group", ["entity"], {"v0": ["count_if", ["and", drift, leak]]}]], result=["count"])
    )
    assert not contradicts(dict(steps=[["filter", ["or", drift, leak]]], result=["count"]))
    # A regrouping between two filters starts new rows.
    regrouped = dict(
        steps=[["filter", drift], ["group", ["entity"], {"v0": ["count"]}], ["filter", ["ge", "v0", 1]]],
        result=["distinct", "entity"],
    )
    assert not contradicts(regrouped)
    # Comparisons of two columns or measures are not values.
    assert not contradicts(
        dict(steps=[["filter", ["and", ["eq", "v0", "v1"], ["eq", "v0", "v2"]]]], result=["count"])
    )


@pytest.mark.parametrize("d,q", DAILY)
def test_a_threshold_per_entity_per_day_needs_both_keys_and_distinct_entities(d, q):
    r = binding(d)
    assert violations(q, r, DAILY_PLAN) == ()
    assert "daily" in violations(q, r, ACROSS_STATIONS)
    assert "daily" in violations(q, r, ACROSS_DAYS)
    # Grouped correctly but reporting something other than distinct entities.
    wrong_report = dict(DAILY_PLAN, result=["count"])
    assert "daily" in violations(q, r, wrong_report)


def test_a_peak_over_days_without_an_entity_needs_no_entity_key():
    d, q = PEAK_DAY
    assert violations(q, binding(d), PEAK_DAY_PLAN) == ()


def test_without_a_day_an_entity_threshold_is_grouped_by_entity_alone():
    d, q = NOT_DAILY
    assert violations(q, binding(d), ACROSS_DAYS) == ()


def test_a_difference_wording_needs_a_subtraction_not_a_test():
    d, q, _ = DIFFERENCE[0]
    r = binding(d)
    assert violations(q, r, DIFFERENCE_PLAN) == ()
    tested = dict(
        steps=[
            ["group", [], {"v0": ["count_if", ["and", TINTED, AMBER]]}],
        ],
        result=["sum", "v0"],
    )
    assert "difference" in violations(q, r, tested)


def test_an_unreadable_plan_is_refused():
    d, q, _, _ = FAMILIES[0]
    assert violations(q, binding(d), None) == ("unreadable",)
    assert violations(q, binding(d), "group entity") == ("unreadable",)
