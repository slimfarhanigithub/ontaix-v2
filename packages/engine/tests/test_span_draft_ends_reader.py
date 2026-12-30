"""The reader of the words that say both end days of a number of days count: a span from a day
that is not written as a date up to and including another day counts both of them.

A blind question asked for the working days from the day after a pledge's day up to and including
the parcel's day; the right plan counts both end days from the day after, and the rule `ends`
refused it because no words it read said both count. Nothing here calls a model.
"""

from __future__ import annotations

from tests.test_span_evidence_breadth import RELEASES
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import both_words, uncovered
from trial.span_draft_plan import compile_plan

SERVICE = RELEASES["service"]
QUESTION = (
    "For every Resolved visit at Heron in 2025, count the working days, Monday to Friday, from the day "
    "after its contract's start day up to and including the visit's own day. What is the sum?"
)


def _ends(plan_days: list) -> list[str]:
    plan = {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"filter": ["and", ["eq", "outcome_code", "Resolved"], ["eq", "depot", "Heron"]]},
                    {"filter": ["eq", ["year", "visit_day"], 2025]},
                    {"calc": {"n": plan_days}},
                ],
            }
        ],
        "answer": ["from", "s", ["sum", "n"]],
    }
    features = compile_plan(plan, catalog(SERVICE)).features
    return [w for w in uncovered(QUESTION, SERVICE, features) if w.startswith("ends:")]


def test_a_span_up_to_and_including_a_day_counts_both_end_days() -> None:
    assert both_words(QUESTION) == "from the day after its contract's start day up to and including"
    # The right plan: both end days from the day after the start day, weekdays only.
    right = ["calendar_days", ["add", "start_day", 1], "visit_day", [1, 2, 3, 4, 5]]
    assert _ends(right) == []
    # A wrong plan that takes the gap is still refused, now with the words of the question.
    wrong = ["days", "start_day", "visit_day", "gap"]
    assert _ends(wrong) and "up to and including" in _ends(wrong)[0]


def test_a_written_period_up_to_and_including_a_date_says_nothing_of_a_number_of_days() -> None:
    for written in (
        "From 1 March 2024 up to and including 28 February 2025, how many days passed between visits?",
        "From 2024-03-01 up to and including 2025-02-28, what is the total?",
        "From March 2024 up to and including May 2024, how many visits were there?",
    ):
        assert both_words(written) == "", written
    assert both_words("How many days from the visit to the next one?") == ""
