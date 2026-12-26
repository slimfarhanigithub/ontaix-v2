"""Temporal regression cases and independent checks of the requested calendar semantics."""

import pytest

from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.related_data import bind
from trial.semantic_terms import terms
from trial.semantic_time import build
from trial.typed_literal import materialize


def _plan(domain: int, question: str, report: str) -> dict:
    release = binding(domain)
    text = terms(question, release)
    plan = build(text, release, report)
    assert plan is not None, text
    prepared = compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    assert screen(materialize(prepared), release) is None
    return plan


def _state(code: str) -> list:
    return ["eq", "status", ["state", code]]


def test_last_occurrence_is_over_all_dates_before_target_filter():
    plan = _plan(
        51,
        "How many batches had at least one Rinsed treatment on a calendar day strictly after "
        "their last Fixed treatment? Count each batch once, exclude batches with no Fixed treatment, "
        "and return 0 if none qualify.",
        "entities",
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["max", ["if", _state("X"), "day"]]}],
        ["filter", ["and", _state("R"), ["gt", "day", "v0"]]],
    ]
    assert plan["result"] == ["distinct", "entity"]


def test_two_independent_dates_in_same_authorized_region():
    plan = _plan(
        52,
        "How many Heath work orders had a Started operation strictly after the day of their first "
        "Cancelled operation and strictly before the day of their first Completed operation? "
        "Require both milestones, count each order once and return 0 if none qualify.",
        "entities",
    )
    assert plan["grain"] == "detail"
    assert plan["steps"] == [
        ["filter", ["eq", "region", ["zone", "Heath"]]],
        [
            "window",
            ["entity"],
            {"v0": ["min", ["if", _state("K"), "day"]], "v1": ["min", ["if", _state("C"), "day"]]},
        ],
        ["filter", ["and", _state("A"), ["gt", "day", "v0"], ["lt", "day", "v1"]]],
    ]


def test_calendar_offsets_from_first_recorded_event_are_inclusive():
    plan = _plan(
        53,
        "How many distinct stations had a passing check 1 to 7 calendar days inclusive after "
        "their first recorded power fault? Count each station only once.",
        "entities",
    )
    assert plan["steps"][0] == ["window", ["entity"], {"v0": ["min", ["if", _state("E"), "day"]]}]
    assert plan["steps"][-1] == [
        "filter",
        ["and", _state("V"), ["ge", ["days", "v0", "day"], 1], ["le", ["days", "v0", "day"], 7]],
    ]


@pytest.mark.parametrize(("direction", "lo", "hi"), [("after", -8, -2), ("before", 2, 8)])
def test_any_witness_is_a_calendar_range_not_a_join_or_first_occurrence(direction, lo, hi):
    plan = _plan(
        51,
        f"How many batches had a Fixed treatment two through eight days {direction} a Rinsed treatment?",
        "entities",
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["range", lo, hi, ["count_if", _state("R")]]}],
        ["filter", ["and", _state("X"), ["gt", "v0", 0]]],
    ]


def test_event_amounts_keep_tied_events_and_apply_local_location():
    plan = _plan(
        51,
        "What was the net dye cost in cents of Fixed treatments at Lichen exactly 3 calendar "
        "days before each batch's first Bleached treatment at Amber?",
        "cents",
    )
    target = ["and", _state("X"), ["eq", "area", ["place", "Lichen"]]]
    anchor = ["and", _state("B"), ["eq", "area", ["place", "Amber"]]]
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["min", ["if", anchor, "day"]]}],
        ["filter", ["and", target, ["eq", ["days", "day", "v0"], 3]]],
    ]
    assert plan["result"] == ["sum", "cents"]


def test_elapsed_time_uses_first_later_matching_day_per_entity():
    plan = _plan(
        51,
        "For each batch, how many calendar days elapsed from its first scouring at Amber to its first "
        "tinting at Amber on a strictly later date? Report the sum of those day counts, skipping batches "
        "without both dates and returning zero if none qualify.",
        "days",
    )
    assert plan["steps"][1][1][-1] == ["gt", "day", "v0"]
    assert plan["steps"][2] == ["group", ["entity", "v0"], {"v1": ["min", "day"]}]
    assert plan["steps"][3] == ["derive", {"v2": ["days", "v0", "v1"]}]
    assert plan["result"] == ["sum", "v2"]


def test_global_span_uses_only_matching_events():
    plan = _plan(
        53,
        "How many calendar days elapsed between the earliest and latest leak checks anywhere in "
        "Ridge? Return 0 if there were fewer than two distinct leak dates.",
        "days",
    )
    assert plan["steps"][0] == ["filter", ["and", _state("W"), ["eq", "area", ["place", "Ridge"]]]]
    assert plan["steps"][1] == ["group", [], {"v0": ["min", "day"], "v1": ["max", "day"]}]
    assert plan["result"] == ["sum", "v2"]


def test_parent_date_differences_count_each_order_once_and_keep_negative_gaps():
    plan = _plan(
        52,
        "Across Orchard work orders with a Spindle operation, what is the sum of the calendar-day "
        "differences between each order’s first Spindle operation date and its request date? "
        "Subtract the request date from the operation date once per order, counting same-day service "
        "as zero and earlier service as negative. Return zero if no orders qualify.",
        "days",
    )
    assert plan["steps"][-2:] == [
        ["group", ["entity", "opened"], {"v0": ["min", "day"]}],
        ["derive", {"v1": ["days", "opened", "v0"]}],
    ]
    assert plan["result"] == ["sum", "v1"]


def test_parent_endpoint_is_bound_to_the_actual_parent_date_field():
    event = binding(51)
    assert not isinstance(event, RelatedRelease)
    release = bind(
        event,
        "registrations",
        ("batch_id", "registration_day", "allowance_cents", "zone"),
        ("West",),
        "registrations-01",
    )
    question = (
        "What is the sum of calendar day differences between each batch's last Bleached treatment "
        "date and its registration date? Subtract the registration date from the treatment date "
        "once per batch."
    )
    plan = build(terms(question, release), release, "days")
    assert plan is not None
    compile_program(plan, release)
    assert plan["steps"] == [
        ["filter", _state("B")],
        ["group", ["entity", "opened"], {"v0": ["max", "day"]}],
        ["derive", {"v1": ["days", "opened", "v0"]}],
    ]
    unknown = question.replace("registration", "request")
    assert build(terms(unknown, release), release, "days") is None


@pytest.mark.parametrize(
    ("prefix", "report", "result"),
    [
        ("On how many distinct calendar days did", "days", ["distinct", "day"]),
        ("How many distinct workshops had", "areas", ["distinct", "area"]),
        ("How many labour minutes in total on", "units", ["sum", "units"]),
        ("How many", "rows", ["count"]),
    ],
)
def test_scalar_report_does_not_change_the_entity_window(prefix, report, result):
    action = " occur" if report == "days" else ""
    question = (
        f"{prefix} completed operations{action} between 2 and 5 days after each order's first "
        "Started operation?"
    )
    plan = _plan(52, question, report)
    assert plan["result"] == result
    assert plan["steps"][0] == ["window", ["entity"], {"v0": ["min", ["if", _state("A"), "day"]]}]


def test_both_ends_excluded_between_first_and_last_occurrences():
    plan = _plan(
        51,
        "How many batches had a Scoured treatment on a day strictly between their first "
        "Bleached treatment and their last Bleached treatment?",
        "entities",
    )
    window, keep = plan["steps"]
    assert window[2] == {
        "v0": ["min", ["if", _state("B"), "day"]],
        "v1": ["max", ["if", _state("B"), "day"]],
    }
    assert keep[1][2:] == [["gt", "day", "v0"], ["lt", "day", "v1"]]


def test_same_day_events_have_a_total_order_only_when_requested():
    question = "How many batches had a Rinsed treatment after their last Fixed treatment?"
    plan = _plan(
        51,
        question + " Order each batch's treatments by treatment day then by increasing treatment ID.",
        "entities",
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["row_by", ["day", "asc"], ["id", "asc"]]}],
        ["window", ["entity"], {"v1": ["max", ["if", _state("X"), "v0"]]}],
        ["filter", ["and", _state("R"), ["gt", "v0", "v1"]]],
    ]
    release = binding(51)
    assert build(terms(question, release), release, "entities") is None


@pytest.mark.parametrize(
    ("duration", "predicate"),
    [
        ("at least 5", [["ge", ["days", "v0", "day"], 5]]),
        ("within 5", [["ge", ["days", "v0", "day"], 1], ["le", ["days", "v0", "day"], 5]]),
    ],
)
def test_lower_bound_and_upper_bound_have_distinct_meaning(duration, predicate):
    question = f"How many stations had a leak check {duration} calendar days after their last Drift check?"
    plan = _plan(53, question, "entities")
    assert plan["steps"][-1] == ["filter", ["and", _state("W"), *predicate]]


@pytest.mark.parametrize(
    "tail",
    [
        "strictly after its second @s0 @event",
        "after its first @s0 @event but only on weekdays",
        "after its first @s0 @event ? exclude @entity with no @s1 @event .",
        "after its first @s0 @event ? count each @entity twice .",
        "after its first @s0 @event with at least 3 @units",
        "after its first @s0 @event and before its last @s1 @event at a different @area",
        "7 to 1 days after its first @s0 @event",
        "2 and 8 days after its first @s0 @event",
        "between 2 to 8 days after its first @s0 @event",
        "0 days after its first @s0 @event",
        "2 days before its first @s99 @event",
        "2 days after its last @s0 @event at @a99",
        "1 day after its last @s0 @event ? order each @entity @event by day then by increasing @event id .",
        "after its last @s0 @event ? order each @entity @event by day then by decreasing @event id .",
        "2 business days after its first @s0 @event",
        "within 2 days of its first @s0 @event",
        "after its first @s0 @event in the same month",
        "after its first @s0 @event at @a0 or @a1",
        "at least 4 days before its last @s1 @event but only if @flag",
    ],
)
def test_refuse_unsupported_or_contradictory_semantics(tail):
    assert build(f"how many @entity had a @s2 @event {tail}", binding(51), "entities") is None
