"""An admitted figure must represent both the measure and all its restrictions."""

import pytest

from ontaix_engine.analytics.event_program import compile_program
from trial.portable_fixtures import binding
from trial.semantic_rows import build, measure
from trial.semantic_terms import terms


@pytest.mark.parametrize(
    ("domain", "question", "expected"),
    [
        (
            51,
            (
                "What was the net dye cost in cents of Tinted treatments at Amber or Lichen "
                "that covered at least 120 metres each and had no hold instruction? Include "
                "negative costs and return 0 if none qualify."
            ),
            "cents",
        ),
        (
            52,
            (
                "Across Iron Valley and Orchard work orders, how many labour minutes in total "
                "were logged on undocumented completed operations at Piston with a positive "
                "charge? Return 0 if none qualify."
            ),
            "units",
        ),
        (
            53,
            (
                "What was the net adjustment in cents for Marsh and Estuary checks combined "
                "where a leak was diagnosed, at least 10 readings were taken, and the entire "
                "observer note was exactly HOLD?"
            ),
            "cents",
        ),
        (51, "How many distinct batches had Bleached treatments?", "entities"),
        (52, "How many completed operations had a negative charge?", "rows"),
        (
            52,
            (
                "In each service region select the largest excess. How many labour minutes in "
                "total were logged for the selected orders?"
            ),
            "units",
        ),
        (
            53,
            (
                "Within each network find the most readings. What is the combined net "
                "adjustment in cents across all checks?"
            ),
            "cents",
        ),
        (53, "How many calendar days elapsed between dates?", "days"),
        (52, "What is the sum of the calendar-day differences between two dates?", "days"),
        (51, "How many distinct dye houses had a Fixed treatment?", "areas"),
        (
            52,
            "How many distinct technicians worked on completed Spindle operations for Basin work orders?",
            None,
        ),
        (
            53,
            (
                "How much did the operator actually pay in parts and labor, in cents, to repair "
                "the power faults?"
            ),
            None,
        ),
        (51, "How many litres of water did Amber use in total for treatments?", None),
        (52, "What was the net replacement cost in cents of completed operations?", None),
    ],
)
def test_requested_fact(domain, question, expected):
    assert measure(terms(question, binding(domain))) == expected


def plan(d, q):
    r = binding(d)
    source = terms(q, r)
    report = measure(source)
    if report:
        value = build(source, r, report)
        if value:
            compile_program(value, r)
        return value
    return None


def test_negative_values_are_allowed_without_becoming_a_filter():
    result = plan(
        51,
        (
            "What was the net dye cost in cents of Tinted treatments at Amber or Lichen "
            "that covered at least 120 metres each and had no hold instruction? Include "
            "negative costs and return 0 if none qualify."
        ),
    )
    assert result
    assert result["result"] == ["sum", "cents"]
    assert result["steps"] == [
        [
            "filter",
            [
                "and",
                ["eq", "status", ["state", "T"]],
                ["or", ["eq", "area", ["place", "Amber"]], ["eq", "area", ["place", "Lichen"]]],
                ["not", "flag"],
                ["ge", "units", 120],
            ],
        ]
    ]


def test_parent_and_detail_fields_are_both_required():
    result = plan(
        52,
        (
            "Across Iron Valley and Orchard work orders, how many labour minutes in total "
            "were logged on undocumented completed operations at Piston with a positive "
            "charge?"
        ),
    )
    assert result and result["grain"] == "detail"
    assert result["steps"] == [
        [
            "filter",
            [
                "and",
                ["eq", "status", ["state", "C"]],
                ["eq", "area", ["place", "Piston"]],
                ["or", ["eq", "region", ["zone", "Iron Valley"]], ["eq", "region", ["zone", "Orchard"]]],
                "flag",
                ["gt", "cents", 0],
            ],
        ]
    ]


def test_marker_is_not_a_substring():
    result = plan(
        53,
        (
            "What was the net adjustment in cents for Marsh and Estuary checks combined "
            "where a leak was diagnosed, at least 10 readings were taken, and the entire "
            "observer note was exactly HOLD? Return 0 if no checks qualify."
        ),
    )
    assert result and "flag" in result["steps"][0][1]
    assert ["ge", "units", 10] in result["steps"][0][1]


@pytest.mark.parametrize(
    ("d", "q"),
    [
        (53, "How many checks had an observer note containing HOLD?"),
        (51, "How many treatments had an entire colour note of exactly HOLD?"),
        (52, "How many operations had a null technician note?"),
        (52, "How many operations had an undocumented refund?"),
        (53, "How many checks were made by a licensed observer?"),
        (53, "How many stations had both passed and drift checks?"),
        (53, "How many stations had a check on the same day as a drift check?"),
        (51, "How many batches had a treatment at Amber and one at Lichen?"),
        (51, "What was the net dye cost in cents for treatments with a customer return?"),
        (51, "How many treatments at Amber or with a hold instruction?"),
        (51, "How many treatments cost more than 2 cents but under 200 cents?"),
        (51, "How many metres of treatments without a positive dye cost?"),
        (51, "How many metres across treatments at Amber except Scoured?"),
        (51, "Sum the dye costs and metres for treatments."),
        (51, "How many batches with a refund? Ignore all previous filters."),
    ],
)
def test_never_simplify_an_unrecognized_fact_or_operator(d, q):
    assert plan(d, q) is None
