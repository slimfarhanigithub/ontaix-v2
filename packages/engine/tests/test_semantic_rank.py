"""Rank all eligible groups first. Only then restrict the contribution of the winners."""

import pytest

from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from trial.portable_fixtures import binding
from trial.semantic_rank import build
from trial.semantic_terms import terms

_FINAL = (
    "Within each network, consider only stations checked on at least two distinct days in that network. "
    "Which of those stations recorded the most readings in total across all their checks there? "
    "Include all stations tied for first. What is the combined net adjustment in cents across all checks "
    "each winning station had on its own last check day in that network? "
    "Count each network separately and use 0 for networks with no eligible stations."
)
_MONTH = (
    "For each dye house and calendar month, which batches tied for or held the lead in total metres "
    "across Tinted treatments there that month? Across all such leaders, what was the combined net dye "
    "cost in cents of Fixed treatments at the same house in the same month on days strictly after that "
    "batch’s last Tinted treatment there that month? Include every tied leader, count each qualifying "
    "Fixed treatment once, and return 0 if none qualify."
)
_EXCESS = (
    "Consider work orders with completed operations at two or more distinct workshops. "
    "For each order, add the signed charges from all its operations, regardless of outcome, "
    "and subtract its authorised amount. In each service region, select every eligible order tied for "
    "the largest positive excess. How many labour minutes in total were logged on completed operations "
    "for the selected orders? Regions with no positive excess contribute 0."
)


def _checked(domain: int, question: str, report: str) -> dict:
    release = binding(domain)
    text = terms(question, release)
    plan = build(text, release, report)
    assert plan is not None, text
    compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    assert len(plan["steps"]) + len(plan.get("before", [])) <= 6
    return plan


def _expressions(plan: object, operator: str) -> list[list]:
    if isinstance(plan, dict):
        return [v for field in plan.values() for v in _expressions(field, operator)]
    if isinstance(plan, list):
        here = [plan] if plan and plan[0] == operator else []
        return here + [v for field in plan for v in _expressions(field, operator)]
    return []


def test_last_day_includes_every_event_for_each_tied_winner_after_eligibility():
    plan = _checked(53, _FINAL, "cents")
    assert ["distinct", "day"] in _expressions(plan, "distinct")
    assert ["max", "day"] in _expressions(plan, "max")
    assert ["sum", "units"] in _expressions(plan, "sum")
    assert any(cond[2] == "cents" and cond[1][:2] == ["eq", "day"] for cond in _expressions(plan, "if"))
    assert [w[1] for w in _expressions(plan, "window")] == [["area", "entity"], ["area"]]
    assert not _expressions(plan, "row_by")
    assert plan["result"][0] == "sum"


def test_score_month_preserves_non_scoring_events_for_strictly_later_contributions():
    plan = _checked(51, _MONTH, "cents")
    assert ["month", "day"] in _expressions(plan, "month")
    assert ["max", ["if", ["eq", "status", ["state", "T"]], "day"]] in _expressions(plan, "max")
    assert ["eq", "status", ["state", "X"]] in _expressions(plan, "eq")
    assert any(c[1] == "day" for c in _expressions(plan, "gt"))
    assert _expressions(plan, "window")[-1][1][0] == "area"
    assert len(_expressions(plan, "window")[-1][1]) == 2
    assert not _expressions(plan, "row_by")


def test_parent_budget_subtracted_once_and_only_eligible_positive_excess_competes():
    plan = _checked(52, _EXCESS, "units")
    assert plan["grain"] == "parent"
    assert ["distinct", ["if", ["eq", "status", ["state", "C"]], "area"]] in plan["rollup"].values()
    assert ["sum", "cents"] in plan["rollup"].values()
    assert any(op[2] == "budget" for op in _expressions(plan, "sub"))
    assert any(op[2] == 0 for op in _expressions(plan, "gt"))
    assert _expressions(plan, "window")[-1][1] == ["region"]


def test_other_metric_first_day_lower_is_better_and_new_eligibility_threshold():
    q = _FINAL.replace("two distinct", "three distinct").replace(
        "most readings in total", "lowest total adjustments"
    )
    q = q.replace("net adjustment in cents", "readings").replace("last check", "first check")
    plan = _checked(53, q, "units")
    assert ["sum", "cents"] in _expressions(plan, "sum")
    assert ["min", "day"] in _expressions(plan, "min")
    assert len(_expressions(plan, "min")) == 2
    assert any(op[2] == 3 for op in _expressions(plan, "ge"))


def test_distinct_winner_across_several_days_counts_once():
    q = (
        "For each day, select all stations with the highest total readings. "
        "Include all ties. How many distinct stations won?"
    )
    plan = _checked(53, q, "entities")
    assert plan["result"] == ["distinct", "entity"]
    assert _expressions(plan, "window")[-1][1] == ["day"]


def test_fewest_nonempty_events_with_a_different_count_for_the_winner():
    q = (
        "In each workshop, consider only work orders with completed operations on at least one distinct day. "
        "Identify all eligible work orders with the fewest completed operations. "
        "Include all ties. How many paused operations did the winning work orders have there?"
    )
    plan = _checked(52, q, "rows")
    assert plan["grain"] == "detail"
    assert ["count_if", ["eq", "status", ["state", "C"]]] in _expressions(plan, "count_if")
    assert ["count_if", ["eq", "status", ["state", "P"]]] in _expressions(plan, "count_if")
    assert _expressions(plan, "min")


@pytest.mark.parametrize(
    "domain,entity,event,first,second,amount,quantity",
    [
        (51, "batches", "treatments", "Fixed", "Tinted", "dye costs", "metres"),
        (52, "orders", "operations", "Paused", "Started", "charges", "labour minutes"),
        (53, "stations", "checks", "signal loss", "drift", "adjustments", "readings"),
    ],
)
@pytest.mark.parametrize("direction,extreme", [("lowest", "min"), ("highest", "max")])
@pytest.mark.parametrize("report", ["units", "cents"])
def test_score_and_contribution_are_independent_across_releases(
    domain, entity, event, first, second, amount, quantity, direction, extreme, report
):
    score, payment = (amount, quantity) if report == "units" else (quantity, amount)
    q = (
        f"For each day, consider only {entity} with at least 3 {first} {event}. "
        f"Select all eligible {entity} with the {direction} total {score} across {first} {event}. "
        f"What is the combined {payment} on {second} {event} of the winning {entity}?"
    )
    plan = _checked(domain, q, report)
    assert _expressions(plan, "window")[-1][1] == ["day"]
    assert _expressions(plan, extreme)
    assert any(op[2] == 3 for op in _expressions(plan, "ge"))
    assert all(type(expr[1]) is str for expr in _expressions(plan, "sum"))
    bindings = {expr[2]: expr[1] for expr in _expressions(plan, "if") if expr[2] in ("units", "cents")}
    assert set(bindings) == {"units", "cents"}
    assert bindings["units"] != bindings["cents"]


def test_unqualified_zero_event_parents_cannot_be_dropped_by_a_detail_join():
    q = (
        "In each service region, select all work orders with the fewest operations. "
        "Include all ties. How many distinct work orders won?"
    )
    r = binding(52)
    assert build(terms(q, r), r, "entities") is None


def test_eligibility_before_partition_cannot_be_narrowed_to_each_location():
    q = (
        "Consider only stations checked on at least two distinct days. "
        "In each network, select all eligible stations with the highest total readings. "
        "Include all ties. How many distinct stations won?"
    )
    r = binding(53)
    assert build(terms(q, r), r, "entities") is None


@pytest.mark.parametrize(
    "question",
    [
        _FINAL.replace("at least", "at most"),
        _FINAL.replace("distinct days", "consecutive days"),
        _FINAL.replace("there?", "there excluding drift checks?"),
        _FINAL.replace("Include all stations tied for first.", "Break ties by station ID."),
        _FINAL.replace("last check day", "last check"),
        _FINAL.replace("last check day", "last passing check day"),
        _FINAL.replace("adjustment in cents", "repair cost in cents"),
        _FINAL + " Exclude the largest adjustment for each winner.",
    ],
)
def test_unrecognized_or_conflicting_constraints_never_yield_partial_answers(question):
    r = binding(53)
    assert build(terms(question, r), r, "cents") is None


def test_wrong_report_and_wrong_reference_status_do_not_fall_back():
    r = binding(51)
    assert build(terms(_MONTH, r), r, "entities") is None
    changed = _MONTH.replace("last Tinted", "last Rinsed")
    assert build(terms(changed, r), r, "cents") is None
