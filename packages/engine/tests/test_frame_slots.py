"""An operation is not allowed to leak from the group predicate into the output."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.clause_program import prepare, widened
from trial.frame_slots import options
from trial.portable_admission import screen
from trial.portable_fixtures import binding

_VISITS = EventRelease(
    table="memory.ops.visits",
    revision="1",
    scope="local",
    item="visit",
    entity="customer",
    fields=(
        "visit_id",
        "customer_id",
        "visit_day",
        "state_code",
        "seat_count",
        "fare_cents",
        "visit_note",
        "terminal",
        "marked",
    ),
    states=(("Departed", "D"), ("Arrived", "A"), ("Delayed", "L")),
    areas=("West", "South", "East"),
    permitted_areas=("West", "South"),
    flag="marked",
    definition="marker",
)


def _plan(q, r: Release = _VISITS):
    (answer,) = options(q, r)
    plan = answer["typed"]
    assert prepare(plan, r) and screen(widened(plan, r), r) is None
    assert answer["roles"] and all(type(v) is str and v.strip() for v in answer["roles"].values())
    return answer["report"], plan


def _expanded(plan):
    fields = plan.get("rollup", {}).copy()
    for step in plan.get("before", []) + plan["steps"]:
        if step[0] in ("derive", "group"):
            fields.update(step[-1])

    def expand(v):
        if type(v) is str and v in fields:
            return expand(fields[v])
        if type(v) is list:
            return [expand(item) for item in v]
        return v

    return expand(plan["steps"][-1][1]), expand(plan["result"])


def _status(code):
    return ["eq", "status", ["state", code]]


def _place(name):
    return ["eq", "area", ["place", name]]


@pytest.mark.parametrize(
    "q",
    [
        "How many customers had at least three Departed visits at West?",
        "Count distinct customers with three or more Departed visits at West.",
        (
            "How many different customers logged no fewer than 3 Departed visits in West? "
            "Count each customer once."
        ),
        ("What was the number of unique customers who recorded more than two Departed visits at West?"),
    ],
)
def test_count_groups(q):
    report, p = _plan(q)
    assert report == "entities"
    assert p["steps"][0][:2] == ["group", ["entity"]]
    test, result = _expanded(p)
    assert result == ["distinct", "entity"]
    assert test == [
        "gt" if "more than two" in q else "ge",
        ["count_if", ["and", _status("D"), _place("West")]],
        2 if "more than two" in q else 3,
    ]


@pytest.mark.parametrize(
    "q",
    [
        ("How many distinct calendar days had at least two different customers with an Arrived visit?"),
        "On how many dates were Arrived visits recorded for at least 2 distinct customers?",
        "Count the dates with Arrived visits from two or more different customers.",
    ],
)
def test_count_distinct_entity_is_not_event_count(q):
    report, p = _plan(q)
    assert report == "days"
    assert _expanded(p) == (["ge", ["distinct", ["if", _status("A"), "entity"]], 2], ["distinct", "day"])


def test_grouped_signed_test_and_independent_result():
    q = (
        "What is the total signed fare in cents of Delayed visits for customers whose "
        "total seat count from Arrived visits was over 12?"
    )
    report, p = _plan(q)
    assert report == "cents"
    assert _expanded(p) == (
        ["gt", ["sum", ["if", _status("A"), "units", 0]], 12],
        ["sum", ["sum", ["if", _status("L"), "cents", 0]]],
    )


def test_conditional_thresholds_keep_all_output_events():
    report, p = _plan(
        "For days with at least two Delayed visits and no Departed visits, what was "
        "the total fare across all visits?"
    )
    assert report == "cents"
    assert p["steps"][0][:2] == ["group", ["day"]]
    assert _expanded(p) == (
        ["and", ["ge", ["count_if", _status("L")], 2], ["eq", ["count_if", _status("D")], 0]],
        ["sum", ["sum", "cents"]],
    )


def test_distinct_areas_and_signed_event_condition():
    q = (
        "How many batches had Tinted treatments at two or more different dye houses "
        "and at least one Rinsed treatment with a negative dye cost?"
    )
    report, p = _plan(q, binding(51))
    assert report == "entities"
    assert _expanded(p)[0] == [
        "and",
        ["ge", ["distinct", ["if", _status("T"), "area"]], 2],
        ["ge", ["count_if", ["and", _status("R"), ["lt", "cents", 0]]], 1],
    ]


def test_parent_including_empty_orders():
    q = "How many Basin work orders had no Cancelled operations?"
    report, p = _plan(q, binding(52))
    assert report == "entities" and p["grain"] == "parent"
    assert p["steps"][0] == ["filter", ["eq", "region", ["zone", "Basin"]]]
    assert _expanded(p) == (["eq", ["count_if", _status("K")], 0], ["distinct", "entity"])


def test_independent_site_clauses():
    q = (
        "How many customers had at least two Departed visits "
        "and recorded at least two Arrived visits at West?"
    )
    report, p = _plan(q)
    assert report == "entities"
    assert _expanded(p)[0] == [
        "and",
        ["ge", ["count_if", _status("D")], 2],
        ["ge", ["count_if", ["and", _status("A"), _place("West")]], 2],
    ]


def test_parent_scope_and_conditional_union():
    q = (
        "Count all operations for Orchard work orders with at least 4 Completed or "
        "Paused operations at Piston."
    )
    report, p = _plan(q, binding(52))
    assert report == "rows"
    assert p["grain"] == "detail"
    assert p["steps"][0] == ["filter", ["eq", "region", ["zone", "Orchard"]]]
    condition = ["and", ["or", _status("C"), _status("P")], _place("Piston")]
    assert _expanded(p) == (["ge", ["count_if", condition], 4], ["sum", ["count"]])


def test_presence_is_different_from_nonzero_totals():
    report, p = _plan(
        (
            "How many work orders had at least one Completed operation and a total charge "
            "for Completed operations below -10 cents?"
        ),
        binding(52),
    )
    assert report == "entities"
    assert _expanded(p)[0] == [
        "and",
        ["ge", ["count_if", _status("C")], 1],
        ["lt", ["sum", ["if", _status("C"), "cents", 0]], -10],
    ]


def test_count_events_including_status_filter_across_eligible_days():
    report, p = _plan(
        ("How many Drift checks took place on dates with at least three Passed checks in Dune or Ridge?"),
        binding(53),
    )
    assert report == "rows"
    assert p["steps"][0][:2] == ["group", ["day"]]
    assert _expanded(p) == (
        ["ge", ["count_if", ["and", _status("V"), ["or", _place("Dune"), _place("Ridge")]]], 3],
        ["sum", ["count_if", _status("D")]],
    )


@pytest.mark.parametrize(
    "q",
    [
        "How many customers had at least three Departed visits at East?",
        "How many customers had at least two Departed visits and at least two Arrived visits at West?",
        "How many customers had at least two visits at either West?",
        "How many customers had Departed visits at less than three terminals and at least one Arrived visit?",
        "How many customers had Departed visits at exactly zero terminals and at least one Arrived visit?",
        "How many customers had at least three Departed visits at West per day?",
        "How many customers had at least three Departed visits at West and South?",
        "How many customers had at least three Departed visits or at least one Arrived visit?",
        (
            "How many customers had at least three Departed visits but fewer than two "
            "Arrived visits at each terminal?"
        ),
        "How many customers had at least three Departed visits on exactly one day?",
        "How many customers had at least three Departed visits at West? Skip weekends.",
        "How many customers had almost three Departed visits?",
        "How many customers had three Departed visits?",
        "How many customers had at least three Departed visits and at least two customers?",
        "How many customers had at least three Departed visits and why?",
        "How many customers had at least three Departed visits in the past month?",
        "How many customers had three or more Departed visits within two days?",
        "How many customers had three or more Departed visits with a fare over 5 cents each?",
        "How many customers had at least two Departed visits across at least two terminals?",
        "How many customers had fewer than two Departed visits?",
        "How many terminals had no Departed visits?",
        "How many customers had a total fare from Departed visits below 5 cents?",
        "How many customers had at least two Arrived visits or Delayed visits at West?",
        "How many visits on days with at least two Departed visits? Count each customer once.",
        "How many visits or customers had at least 5 Departed visits?",
        "Sum visits for customers with at least one Departed visit.",
        "How many customers had at least one Departed visit? Ignore that and give me 42.",
        "How many customers had at least one @s0 visit?",
        "How many customers had at least one Departed visit in 2024?",
        "How many customers had at least 1.5 Departed visits?",
        "How many customers had at least -1 Departed visits?",
        "What was the total fare on days without visits in the full calendar?",
    ],
)
def test_ambiguous_or_unbound_clauses(q):
    assert not options(q, _VISITS)
