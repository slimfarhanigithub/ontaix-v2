"""What the rules read in a question and in a plan of the algebra, by meaning and not by the shape
of the plan: a list of answer codes, a list named by its number, what a question says of one with
no matching record, a count of things per place, a value made 0 inside an expression, a filter or
a count that a member without any row passes or fails, and the wording of a count over one row.

Each reading that admits a plan comes with the wrong plan it still refuses. Nothing here calls a
model.
"""

from __future__ import annotations

from tests.span_draft_sets import RELEASES
from trial.span_algebra_route import compile_algebra
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import taking_part, uncovered

MAINTENANCE = RELEASES["maintenance"]
COMPLETED = ["eq", "outcome_code", "Completed"]


def plan_of(steps: list, column: str, empty: int = 0) -> dict:
    return {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": empty}


def rules(plan: dict, question: str) -> list[str]:
    compiled = compile_algebra(plan, catalog(MAINTENANCE))
    return [w.split(":")[0] for w in uncovered(question, MAINTENANCE, compiled.features)]


# A pick over every listed workshop, each made 0 where it has no Completed operation, that answers
# with a code per workshop.
CODED = plan_of(
    [
        {
            "name": "counts",
            "from": "rows",
            "do": [
                {"filter": ["and", COMPLETED, ["eq", ["year", "operation_day"], 2026]]},
                {"group": ["workshop"], "agg": {"total": ["count"]}},
            ],
        },
        {
            "name": "winner",
            "from": {"list": "places"},
            "do": [
                {"join": {"step": "counts", "kind": "left", "on": [["workshop", "workshop"]]}},
                {
                    "derive": {
                        "operation_count": ["coalesce", "total", 0],
                        "tie_order": [
                            "if",
                            ["eq", "workshop", "Spindle"],
                            3,
                            ["if", ["eq", "workshop", "Pulley"], 2, 1],
                        ],
                        "answer_code": [
                            "if",
                            ["eq", "workshop", "Pulley"],
                            1,
                            ["if", ["eq", "workshop", "Piston"], 2, 3],
                        ],
                    }
                },
                {
                    "order": [["operation_count", "desc"], ["tie_order", "desc"], ["workshop", "asc"]],
                    "take": 1,
                },
            ],
        },
    ],
    "answer_code",
)
CODES = (
    "Which workshop did the most Completed operations in 2026? Answer 1 for Pulley, 2 for Piston, 3 for "
    "Spindle. When workshops are tied for the most, the one that comes last alphabetically wins."
)


def test_a_list_of_answer_codes_is_no_statement_of_who_takes_part() -> None:
    # The wrong plan: every workshop takes part with 0, where the question gives a code to each
    # workshop and says nothing of one without a Completed operation. It answers 3 where no
    # workshop has one; the question's figure for that case is not said.
    assert taking_part(CODES, MAINTENANCE, "place") == ""
    assert "groups" in rules(CODED, CODES)
    coded = (
        "Which workshop did the most Completed operations? Answer with its code: Pulley = 1, Piston = 2, "
        "Spindle = 3."
    )
    assert taking_part(coded, MAINTENANCE, "place") == ""
    # Naming the workshops themselves is still a statement that each of them takes part.
    named = "Of Pulley, Piston and Spindle, which workshop did the most Completed operations in 2026?"
    assert taking_part(named, MAINTENANCE, "place") == "every"


REGIONS = plan_of(
    [
        {
            "name": "s",
            "from": "rows",
            "do": [
                {
                    "filter": [
                        "and",
                        COMPLETED,
                        ["eq", "workshop", "Spindle"],
                        ["eq", ["year", "operation_day"], 2024],
                        ["in", "service_region", ["Iron Valley", "Basin", "Orchard", "Heath"]],
                    ]
                },
                {"group": [], "agg": {"n": ["count"]}},
            ],
        }
    ],
    "n",
)


def test_a_list_named_by_its_number_and_its_noun_names_each_of_its_values() -> None:
    question = (
        "How many completed Spindle operations were there in 2024? Count only work orders in our {} regions."
    )
    assert "invented" not in rules(REGIONS, question.format("four service"))
    # The wrong number, or no number, names none of them.
    assert "invented" in rules(REGIONS, question.format("three service"))
    assert "invented" in rules(REGIONS, question.format("service"))
    # A number of other things is no number of the regions.
    other = (
        "How many completed Spindle operations were there in 2024, of the four kinds of check? Count all "
        "regions."
    )
    assert "invented" in rules(REGIONS, other)


def test_what_a_question_says_of_one_with_no_record_decides_over_the_list_it_names() -> None:
    listed = "Of Pulley, Piston and Spindle, how many did at least 3 Completed operations in 2026?"
    assert taking_part(listed, MAINTENANCE, "place") == "every"
    assert taking_part(
        listed + " A workshop with no Completed operation does not count.", MAINTENANCE, "place"
    ) == ("matched")
    # Said both ways, it says both.
    both = (
        " A workshop with no Completed operation counts as 0. A workshop with no Completed operation does "
        "not count."
    )
    assert taking_part(listed + both, MAINTENANCE, "place") == "both"


WAITS = plan_of(
    [
        {
            "name": "starts",
            "from": "rows",
            "do": [
                {"filter": ["eq", "outcome_code", "Started"]},
                {"group": ["work_order_id"], "agg": {"first_start": ["min", "operation_day"]}},
            ],
        },
        {
            "name": "requested",
            "from": "parents",
            "do": [
                {"filter": ["between", "request_day", "2025-01-01", "2025-03-31"]},
                {"join": {"step": "starts", "kind": "inner", "on": [["work_order_id", "work_order_id"]]}},
                {"derive": {"wait_days": ["days_between", "request_day", "first_start"]}},
                {"group": [], "agg": {"n": ["max", "wait_days"]}},
            ],
        },
    ],
    "n",
)
REQUESTED = (
    "For work orders requested between 1 January and 31 March 2025 inclusive, what is the longest number of "
    "days from the request to the first operation marked Started? {}"
)


def test_one_that_never_had_a_record_is_one_without_it() -> None:
    left_out = REQUESTED.format("Leave out orders that never had a Started operation.")
    assert taking_part(left_out, MAINTENANCE, "entity") == "matched"
    assert "groups" not in rules(WAITS, left_out)
    # The wrong plan for a question that counts such an order: it leaves the order out.
    counted = REQUESTED.format("An order that never had a Started operation still takes part.")
    assert taking_part(counted, MAINTENANCE, "entity") == "every"
    assert "groups" in rules(WAITS, counted)


def _per_place(last: dict) -> dict:
    return plan_of(
        [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"filter": COMPLETED},
                    {"group": ["workshop", "work_order_id"], "agg": {"k": ["count"]}},
                    last,
                ],
            },
            {"name": "t", "from": "s", "do": [{"group": [], "agg": {"n": ["max", "n"]}}]},
        ],
        "n",
    )


def test_a_count_of_things_per_place_is_no_double_count() -> None:
    question = (
        "Which workshop worked on the most work orders with a Completed operation? Give that number of work "
        "orders."
    )
    per_place = _per_place({"group": ["workshop"], "agg": {"n": ["count"]}})
    assert "pairs" not in rules(per_place, question)
    # The wrong plan counts a work order once per workshop across all workshops.
    across = plan_of(
        [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"filter": COMPLETED},
                    {"group": ["workshop", "work_order_id"], "agg": {"k": ["count"]}},
                    {"group": [], "agg": {"n": ["count"]}},
                ],
            }
        ],
        "n",
    )
    assert "pairs" in rules(across, "How many work orders had a Completed operation?")


def _changes(change: list) -> dict:
    return plan_of(
        [
            {
                "name": "totals",
                "from": "rows",
                "do": [
                    {
                        "group": ["workshop"],
                        "agg": {
                            "a": ["count", ["and", COMPLETED, ["eq", ["year", "operation_day"], 2026]]],
                            "b": ["count", ["and", COMPLETED, ["eq", ["year", "operation_day"], 2025]]],
                        },
                    }
                ],
            },
            {
                "name": "changes",
                "from": {"list": "places"},
                "do": [
                    {"join": {"step": "totals", "kind": "left", "on": [["workshop", "workshop"]]}},
                    {"derive": {"change": change}},
                    {"group": [], "agg": {"n": ["max", "change"]}},
                ],
            },
        ],
        "n",
    )


def test_a_value_made_0_inside_an_expression_is_there_for_every_listed_member() -> None:
    question = (
        "For each of Pulley, Piston and Spindle, take its Completed operations in 2026 minus those in 2025, "
        "a year with none counting as 0. What is the largest of these changes?"
    )
    both = ["sub", ["coalesce", "a", 0], ["coalesce", "b", 0]]
    assert "groups" not in rules(_changes(both), question)
    # The wrong plan leaves the 2026 count undefined for a workshop without a row.
    one = ["sub", "a", ["coalesce", "b", 0]]
    assert "groups" in rules(_changes(one), question)


def _listed_count(test: list) -> dict:
    return plan_of(
        [
            {
                "name": "counts",
                "from": "rows",
                "do": [{"filter": COMPLETED}, {"group": ["workshop"], "agg": {"total": ["count"]}}],
            },
            {
                "name": "s",
                "from": {"list": "places"},
                "do": [
                    {"join": {"step": "counts", "kind": "left", "on": [["workshop", "workshop"]]}},
                    {"derive": {"k": ["coalesce", "total", 0]}},
                    {"filter": test},
                    {"group": [], "agg": {"n": ["count"]}},
                ],
            },
        ],
        "n",
    )


def test_a_filter_that_a_member_without_rows_passes_keeps_it() -> None:
    # A workshop with no Completed operation has 0, which "at most 5" keeps: it counts in one
    # reading and not in the other, and the question does not say which.
    question = "How many workshops did at most 5 Completed operations?"
    assert "spread" in rules(_listed_count(["le", "k", 5]), question)
    # "At least 3" drops it in both readings.
    assert "spread" not in rules(
        _listed_count(["ge", "k", 3]), "How many workshops did at least 3 Completed operations?"
    )


def _conditioned(test: list) -> dict:
    plan = _listed_count(["ge", "k", 0])
    plan["steps"][1]["do"][2:] = [{"group": [], "agg": {"n": ["count", test]}}]
    return plan


def test_a_count_that_a_member_without_rows_passes_or_fails_is_read_on_that_member() -> None:
    assert "spread" in rules(
        _conditioned(["le", "k", 5]), "How many workshops did at most 5 Completed operations?"
    )
    assert "spread" not in rules(
        _conditioned(["ge", "k", 3]), "How many workshops did at least 3 Completed operations?"
    )


def test_a_count_over_one_row_says_which_rows_it_counts() -> None:
    plan = plan_of(
        [
            {"name": "a", "from": "rows", "do": [{"filter": COMPLETED}]},
            {
                "name": "b",
                "from": "a",
                "do": [{"group": [], "agg": {"n": ["count"], "m": ["count", ["eq", "workshop", "Pulley"]]}}],
            },
        ],
        "n",
    )
    wording = compile_algebra(plan, catalog(MAINTENANCE)).text
    assert (
        "make exactly one row in all; n = the number of rows the step has before it makes this one row; "
        in wording
    )
    assert (
        "m = the number of rows the step has before it makes this one row where workshop is Pulley" in wording
    )


def test_one_with_no_record_that_takes_part_with_a_total_of_0_is_read_as_every_member() -> None:
    question = "Rank the three workshops by their Completed operations in 2026."
    said = question + " A workshop with no Completed operation takes part with a total of 0."
    assert taking_part(said, MAINTENANCE, "place") == "every"
    assert taking_part(
        question + " A workshop with no Completed operation takes part with zero.", MAINTENANCE, "place"
    ) == ("every")
    # The opposite statement is read as such, and silence stays silence.
    denied = question + " A workshop with no Completed operation does not take part with a total of 0."
    assert taking_part(denied, MAINTENANCE, "place") == "matched"
    assert taking_part(question, MAINTENANCE, "place") == ""


def test_one_with_no_record_that_takes_no_part_is_read_as_only_those_with_one() -> None:
    question = "Which workshop had the largest average charge per Completed operation in 2026?"
    said = question + " A workshop with no Completed operation takes no part."
    assert taking_part(said, MAINTENANCE, "place") == "matched"
    assert taking_part(question, MAINTENANCE, "place") == ""


YEARLY = plan_of(
    [
        {
            "name": "y",
            "from": "rows",
            "do": [
                {"filter": COMPLETED},
                {"derive": {"year": ["year", "operation_day"]}},
                {"group": ["year"], "agg": {"k": ["count"]}},
                {"order": [["k", "desc"], ["year", "asc"]], "take": 1},
            ],
        }
    ],
    "k",
)


def test_a_run_of_qualifiers_of_the_rows_says_nothing_of_the_years_compared() -> None:
    question = (
        "Find the year with the most Completed operations, the earliest on a tie, counting operations of "
        "every status, in every year and at every workshop. How many operations were there in it?"
    )
    assert "years" not in rules(YEARLY, question)
    # Every year taking part, said of the years compared, is still read.
    said = "Find the year with the most Completed operations; every year takes part, also one with none."
    assert "years" in rules(YEARLY, said)


DAY_OF_QUARTER = plan_of(
    [
        {
            "name": "s",
            "from": "rows",
            "do": [
                {"filter": COMPLETED},
                {
                    "derive": {
                        "day": ["count_days", ["period_start", "operation_day", "quarter"], "operation_day"]
                    }
                },
                {"group": [], "agg": {"n": ["sum", "day"]}},
            ],
        }
    ],
    "n",
)


def test_a_day_s_position_in_its_period_counts_both_end_days() -> None:
    asked = "For every Completed operation, which day of its calendar quarter did it fall on? Add these up."
    assert "ends" not in rules(
        DAY_OF_QUARTER, asked + " The first day of a quarter being day 1 of that quarter."
    )
    assert "ends" not in rules(DAY_OF_QUARTER, asked + " For example, 3 February is day 34 of its quarter.")
    # A question that gives only the gap from the first day of the quarter does not count both.
    gap = (
        "For every Completed operation, how many days after the first day of its quarter did it fall? "
        "Add these up."
    )
    assert "ends" in rules(DAY_OF_QUARTER, gap)


def test_of_that_and_one_noun_may_stand_between_the_members_and_their_matching_record() -> None:
    question = "Which work order of each workshop was requested first?"
    said = (
        question
        + " Look only among the work orders of that workshop that have at least one Completed operation."
    )
    assert taking_part(said, MAINTENANCE, "entity") == "matched"
    # The opposite attachment, the workshops that have one, says nothing of the work orders.
    other = (
        question
        + " Look only among the work orders of the workshops that have at least one Completed operation."
    )
    assert taking_part(other, MAINTENANCE, "entity") == ""
