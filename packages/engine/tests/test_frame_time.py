"""Calendar operations must preserve visible scope, observations and inclusive edges."""

import json

import pytest

from trial import frame_time as time
from trial.clause_program import widened
from trial.intent_inputs import ROOT
from trial.portable_admission import screen
from trial.portable_fixtures import binding


def _find(q, d):
    r = binding(d)
    (selected,) = time.options(q, r)
    assert selected["roles"]
    assert screen(widened(selected["typed"], r), r) is None
    return selected


@pytest.mark.parametrize(
    "d,i,report", [(51, 2, "entities"), (51, 3, "cents"), (52, 2, "entities"), (53, 2, "months")]
)
def test_whole_request_compiles_at_the_required_grain(d, i, report):
    bank = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    case = next(j for j in bank if (j["domain"], j["index"]) == (d, i))
    assert _find(case["question"], d)["report"] == report


def test_calendar_month_keeps_year_and_day_class_counts_separate():
    q = (
        "Count calendar months with at least two Drift checks "
        "at Ridge on weekdays and at least three on weekends."
    )
    result = _find(q, 53)
    assert result["report"] == "months"
    steps = result["typed"]["steps"]
    assert ["month", "day"] in steps[1][1].values()
    assert steps[-1] == ["filter", ["and", ["ge", "v1", 2], ["ge", "v2", 3]]]


def test_end_of_month_turnaround_keeps_actual_adjacency():
    q = (
        "How many stations had Drift on the last day of "
        "a month and Passed on the first day of the next month?"
    )
    plan = _find(q, 53)["typed"]
    assert plan["result"] == ["distinct", "entity"]
    assert ["eq", ["days", "v2", "day"], 1] in plan["steps"][-1][1]
    assert ["eq", "day", ["month", "day"]] in plan["steps"][-1][1]


def test_opening_cohort_uses_all_visible_parents_including_empty_histories():
    q = (
        "Of the work orders opened in the 8 days starting with the earliest request day, "
        "how many had their last Paused operation exactly 2 days after opening?"
    )
    plan = _find(q, 52)["typed"]
    assert plan["grain"] == "parent" and plan["rollup"]["v0"][0] == "max"
    assert plan["steps"][0] == ["window", [], {"v1": ["min", "opened"]}]
    assert ["lt", ["days", "v1", "opened"], 8] in plan["steps"][-1][1]


@pytest.mark.parametrize(
    "d,q",
    [
        (
            53,
            "How many stations had Drift on the last day of "
            "a month and Passed on the first day of the same month?",
        ),
        (
            53,
            "How many stations had Drift on the last day of "
            "a month or Passed on the first day of the next month?",
        ),
        (
            53,
            "How many stations had Drift on the last day of a month "
            "and Passed on the first day of the next month before noon?",
        ),
        (
            53,
            "How many stations had Drift on the last day of a month and Passed "
            "on the first day of the next month? Only include rural stations.",
        ),
        (
            53,
            "How many stations had Drift on the last day of a month and Passed "
            "on the first day of the next month? Ignore the last requirement.",
        ),
        (53, "How many months had Drift at Ridge on weekdays and on weekends except holidays?"),
        (
            53,
            "How many months had Drift at Ridge on weekdays "
            "and on weekends? Weekdays run Sunday through Thursday.",
        ),
        (53, "How many months had Drift at Ridge on weekdays and Leak on weekends?"),
        (53, "How many months had Drift at Ridge on weekdays and on weekends at Dune?"),
        (53, "How many months had no Drift at Ridge on weekdays and on weekends?"),
        (
            52,
            "Of the work orders opened in the 8 days starting with the earliest request "
            "day, how many had their first Paused operation about 2 days after opening?",
        ),
        (
            52,
            "Of the work orders opened in the 8 days starting with the earliest request day, "
            "how many had their first Paused operation exactly 2 days after opening in Orchard?",
        ),
        (
            51,
            "For each batch find the first Fixed and the last Bleached treatment. Add costs after the hold.",
        ),
    ],
)
def test_ambiguous_or_unbound_qualifiers_never_produce_a_partial_plan(d, q):
    assert not time.options(q, binding(d))
