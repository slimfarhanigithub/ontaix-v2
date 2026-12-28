"""A milestone applies to its own release-bound set, before any outer filter."""

import json

import pytest

from trial import frame_sequence
from trial.clause_program import widened
from trial.intent_inputs import ROOT
from trial.portable_admission import screen
from trial.portable_fixtures import binding


def _find(q, domain):
    r = binding(domain)
    (choice,) = frame_sequence.options(q, r)
    assert choice["roles"]
    assert screen(widened(choice["typed"], r), r) is None
    return choice


@pytest.mark.parametrize("d,i,report", [(51, 2, "days"), (51, 3, "cents"), (52, 2, "entities")])
def test_whole_request_compiles_at_the_required_grain(d, i, report):
    bank = json.loads((ROOT.parent / "frame-calibration" / "questions.json").read_text(encoding="utf-8"))
    case = next(j for j in bank if (j["domain"], j["index"]) == (d, i))
    assert _find(case["question"], d)["report"] == report


def test_adjacent_dates_across_all_entities_keep_both_thresholds_and_sites():
    q = (
        "Count unique days with at least two Drift checks at Marsh "
        "followed by at least three Passed checks at Ridge on the following day."
    )
    plan = _find(q, 53)["typed"]
    assert plan["result"] == ["distinct", "day"]
    group, window, test = plan["steps"]
    assert group == [
        "group",
        ["day"],
        dict(
            v0=["count_if", ["and", ["eq", "status", ["state", "D"]], ["eq", "area", ["place", "Marsh"]]]],
            v1=["count_if", ["and", ["eq", "status", ["state", "V"]], ["eq", "area", ["place", "Ridge"]]]],
        ),
    ]
    assert window == ["window", [], dict(v2=["lag", "day", 1], v3=["lag", "v0", 1])]
    assert test == ["filter", ["and", ["ge", "v3", 2], ["ge", "v1", 3], ["eq", ["days", "v2", "day"], 1]]]


def test_shortened_marker_requires_the_released_term_in_the_same_clause():
    r = binding(51).model_copy(update={"flag": "quarantine instruction"})
    q = (
        "For each batch with a quarantine instruction, find its first quarantine day "
        "and its first Fixed day after that. "
        "Sum dye costs for Tinted treatments strictly between those dates."
    )
    (choice,) = frame_sequence.options(q, r)
    assert choice["typed"]["steps"][0][2]["v0"] == ["min", ["if", "flag", "day"]]
    assert screen(widened(choice["typed"], r), r) is None
    assert not frame_sequence.options(q.replace("quarantine day", "inspection day"), r)


def test_each_event_site_must_be_in_the_permitted_subset():
    r = binding(53).model_copy(update={"permitted_areas": ("Ridge",)})
    q = "Count days with Drift checks at Ridge followed by Passed checks at Marsh on the next day."
    assert not frame_sequence.options(q, r)
    assert not frame_sequence.options(q.replace("Ridge", "Marsh"), r)
    assert frame_sequence.options(q.replace("Marsh", "Ridge"), r)


def test_signed_totals_follow_two_strictly_ordered_milestones_per_entity():
    q = (
        "For each order, identify the earliest Started date and the first later Completed day. "
        "Sum labour minutes for Paused operations at Piston strictly between these days."
    )
    plan = _find(q, 52)["typed"]
    assert plan["grain"] == "detail" and plan["result"] == ["sum", "units"]
    opening, closing, between = plan["steps"]
    assert opening == [
        "window",
        ["entity"],
        dict(v0=["min", ["if", ["eq", "status", ["state", "A"]], "day"]]),
    ]
    assert closing == [
        "window",
        ["entity"],
        dict(v1=["min", ["if", ["and", ["eq", "status", ["state", "C"]], ["gt", "day", "v0"]], "day"]]),
    ]
    assert between == [
        "filter",
        [
            "and",
            ["and", ["eq", "status", ["state", "P"]], ["eq", "area", ["place", "Piston"]]],
            ["gt", "day", "v0"],
            ["lt", "day", "v1"],
        ],
    ]


def test_previous_days_use_signed_offsets_and_leave_the_parent_date_in_scope():
    q = "Count orders with first Paused operation on their request day or in the previous 3 days."
    plan = _find(q, 52)["typed"]
    assert plan["rollup"]["v0"][0] == "min"
    assert plan["steps"] == [
        ["filter", ["and", ["ge", ["days", "opened", "v0"], -3], ["le", ["days", "opened", "v0"], 0]]]
    ]


def test_last_occurrence_and_parent_region_precede_opening_window():
    q = (
        "Count distinct Basin orders whose last Queued operation at Pulley "
        "fell on their request day or in the next 10 days."
    )
    plan = _find(q, 52)["typed"]
    assert plan["grain"] == "parent" and plan["result"] == ["distinct", "entity"]
    assert plan["rollup"]["v0"] == [
        "max",
        ["if", ["and", ["eq", "status", ["state", "Q"]], ["eq", "area", ["place", "Pulley"]]], "day"],
    ]
    assert plan["steps"] == [
        [
            "filter",
            [
                "and",
                ["eq", "region", ["zone", "Basin"]],
                ["ge", ["days", "opened", "v0"], 0],
                ["le", ["days", "opened", "v0"], 10],
            ],
        ]
    ]


@pytest.mark.parametrize(
    "d,q",
    [
        (51, "How many distinct dates with Bleached treatments were followed by Fixed treatments?"),
        (
            51,
            "How many dates with a Bleached treatment "
            "were followed on the next active day by a Fixed treatment?",
        ),
        (
            51,
            "Count days with Rinsed treatments "
            "followed by Fixed treatments on the next day for the same batch.",
        ),
        (
            51,
            "Count days with Rinsed treatments at Amber "
            "followed by Fixed treatments on the next day except Sundays.",
        ),
        (
            51,
            "Count days with Rinsed treatments "
            "followed by Fixed treatments on the next day. Only include blue.",
        ),
        (51, "Count days with exactly two Rinsed treatments followed by Fixed treatments on the next day."),
        (
            51,
            "For each batch find the first hold day and its first Fixed day after that. "
            "Sum dye costs for Tinted treatments strictly between those dates.",
        ),
        (
            51,
            "For each batch with a hold instruction, "
            "find its first Bleached day and its first Fixed day after that. "
            "Sum dye costs for Tinted treatments strictly between those dates.",
        ),
        (
            51,
            "For each batch, find its first Bleached day and its first Fixed day. "
            "Sum dye costs for Tinted treatments strictly between those dates.",
        ),
        (
            51,
            "For each batch, "
            "find its first Bleached day and its first Fixed day after that. "
            "Sum dye costs for Tinted treatments between those dates.",
        ),
        (52, "How many orders had their first Started operation during the next six days?"),
        (
            52,
            "How many orders had their first Started operation "
            "on the request date or the following six weekdays?",
        ),
        (
            52,
            "How many orders had their first Started operation "
            "on the request date or one of the following 0 days?",
        ),
        (
            52,
            "How many orders had their first Started operation "
            "on the request date or in the next 6 days at Pulley?",
        ),
        (
            52,
            "How many orders had a Completed operation on the request date or one of the following six days?",
        ),
        (
            52,
            "How many orders had their first Completed operation "
            "on the request date or in the next two days? "
            "Skip orders with any cancellations.",
        ),
    ],
)
def test_incomplete_bounds_and_unbound_conditions_never_make_a_partial_plan(d, q):
    assert not frame_sequence.options(q, binding(d))
