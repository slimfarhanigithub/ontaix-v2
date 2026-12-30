"""A home place per thing, and a row a number of days after another row of the same thing.

A home place is the place where a thing (a batch, a work order) has the largest total or the most
rows. The first value of an order inside each group names the order's columns other than the
group's own. A pick of a place inside each thing is a pick over places: it depends on which places
take part, those where the thing has a row or every listed one, unless it is the first by the
number of rows, where a place without a row counts 0 and never comes first. Which things take part
is a pick of its own wherever a thing can have no row.

`exists` takes a day window: ["exists", S, [columns], [day, low, high]] is true where step S has a
row with the same values whose day lies from low to high days after this row's day, both
included; a negative number counts days before. Under the request "near" the draft of a question
that relates a row to another a number of days before or after it describes the window; every
other draft is that of "groups". Every figure is computed by SQLite from the rows of
`test_span_draft_plan`:

    row  batch  day         process  place   metres  cents
    1    1      2025-05-02  B        Amber   40      5000
    2    1      2025-05-03  B        Amber   10      -1250
    3    1      2025-05-04  X        Madder  25      7200
    4    2      2025-05-10  B        Madder  90      26000
    5    2      2025-05-11  R        Flax    12      0
"""

from __future__ import annotations

import pytest

from tests.test_span_draft_plan import MAINTENANCE, OPERATIONS, ORDERS, TEXTILE, TREATMENTS, one
from trial import span_draft_prompt
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import taking_part
from trial.span_draft_path import findings
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import execute

PER_HOUSE = {"group": ["batch_id", "dye_house"], "agg": {"n": ["count"], "m": ["sum", "dye_cost_cents"]}}
FIRST_BY_ROWS = [["n", "desc"], ["dye_house", "asc"]]
FIRST_BY_COST = [["m", "desc"], ["dye_house", "asc"]]
COUNT_ROWS = ["from", "s", ["count"]]


def textile(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None)


def picks(plan: dict, release=TEXTILE) -> list[tuple[str, str]]:
    return [(shape, over) for shape, over, _ in compile_plan(plan, catalog(release)).features.picks]


def homes(order: list) -> dict:
    """The home dye house of each batch by an order, then the number of batches at home in Amber."""
    return {
        "steps": [
            {
                "name": "home",
                "from": "rows",
                "do": [PER_HOUSE, {"group": ["batch_id"], "agg": {"house": ["first", "dye_house", order]}}],
            },
        ],
        "answer": ["from", "home", ["count", ["eq", "house", "Amber"]]],
        "empty": 0,
    }


def test_the_first_value_inside_each_group_names_only_the_other_columns_of_its_order() -> None:
    # Batch 1 has two rows at Amber and one at Madder; batch 2 one at Madder and one at Flax, and
    # its tie goes to Flax.
    assert textile(homes(FIRST_BY_ROWS)) == 1
    # By cost: batch 1 spends 3750 at Amber and 7200 at Madder.
    assert textile(homes(FIRST_BY_COST)) == 0
    # The order still decides between the rows of one group.
    with pytest.raises(PlanError, match="the order does not decide"):
        compile_plan(homes([["m", "desc"]]), catalog(TEXTILE))


def test_a_home_place_by_the_most_rows_is_the_same_in_both_readings() -> None:
    assert picks(homes(FIRST_BY_ROWS)) == []
    ranked = {
        "steps": [
            {
                "name": "home",
                "from": "rows",
                "do": [
                    PER_HOUSE,
                    {"window": {"r": {"fn": "row_number", "per": ["batch_id"], "order": FIRST_BY_ROWS}}},
                    {"filter": ["eq", "r", 1]},
                    {"group": ["dye_house"], "agg": {"k": ["count"]}},
                ],
            },
        ],
        "answer": ["from", "home", ["max", "k"]],
        "empty": 0,
    }
    # Amber is home to batch 1 and Flax to batch 2.
    assert textile(ranked) == 1
    assert picks(ranked) == []
    # One row per batch remains: the count of homes counts each batch once.
    compiled = compile_plan(ranked, catalog(TEXTILE))
    assert not [w for w in findings("How many batches?", TEXTILE, compiled) if w.startswith("pairs:")]
    # A second position is no first: a place without a row comes in at 0 under one reading.
    second = {**ranked, "steps": [{**ranked["steps"][0]}]}
    second["steps"][0]["do"] = [*ranked["steps"][0]["do"][:2], {"filter": ["le", "r", 2]}]
    second["answer"] = ["from", "home", ["count"]]
    assert picks(second) == [("matched", "place")]


def test_a_home_place_by_the_largest_total_is_a_pick_over_places() -> None:
    assert picks(homes(FIRST_BY_COST)) == [("matched", "place")]
    window_max = {
        "steps": [
            {
                "name": "home",
                "from": "rows",
                "do": [
                    PER_HOUSE,
                    {"window": {"top": {"fn": "max", "of": "m", "per": ["batch_id"]}}},
                    {"filter": ["eq", "m", "top"]},
                ],
            },
        ],
        "answer": ["from", "home", ["count"]],
        "empty": 0,
    }
    assert picks(window_max) == [("matched", "place")]
    stated = (
        "Give each batch a home: the dye house where it spent most, at each house where it has at "
        "least one treatment."
    )
    assert taking_part(stated, TEXTILE, "place") == "matched"
    assert [
        w
        for w in findings(stated, TEXTILE, compile_plan(homes(FIRST_BY_COST), catalog(TEXTILE)))
        if w.startswith("groups:")
    ] == []


def test_which_things_take_part_is_a_pick_where_a_thing_can_have_no_row() -> None:
    by_workshop = {"group": ["work_order_id", "workshop"], "agg": {"n": ["count"]}}
    order = [["n", "desc"], ["workshop", "asc"]]
    plan = one(
        [by_workshop, {"group": ["work_order_id"], "agg": {"home": ["first", "workshop", order]}}],
        ["from", "s", ["count", ["eq", "home", "Pulley"]]],
    )
    # Work order 1 has one operation at Pulley and one at Spindle: Pulley comes first.
    assert execute(compile_plan(plan, catalog(MAINTENANCE)).sql, MAINTENANCE, OPERATIONS, ORDERS) == 1
    # A work order can have no operation: one reading gives it a home among workshops at 0.
    assert picks(plan, MAINTENANCE) == [("matched", "entity")]


def window(spec: list) -> dict:
    return {
        "steps": [
            {"name": "bleached", "from": "rows", "do": [{"filter": ["eq", "process_code", "Bleached"]}]},
            {"name": "s", "from": "rows", "do": [{"filter": ["exists", "bleached", ["batch_id"], spec]}]},
        ],
        "answer": ["from", "s", ["count"]],
        "empty": 0,
    }


def test_exists_keeps_the_rows_with_a_row_of_the_other_step_inside_a_day_window() -> None:
    # A Bleached row of the same batch 1 to 3 days before: rows 2, 3 and 5.
    assert textile(window(["treatment_day", -3, -1])) == 3
    # The same day: each Bleached row has itself, rows 1, 2 and 4.
    assert textile(window(["treatment_day", 0, 0])) == 3
    # A Bleached row of the same batch the next day: row 1 only, followed by row 2 on 3 May.
    assert textile(window(["treatment_day", 1, 1])) == 1
    shown = compile_plan(window(["treatment_day", -7, -1]), catalog(TEXTILE)).text
    assert (
        "step bleached has a row with the same batch_id whose treatment_day is from 7 days before to "
        "1 day before this row's treatment_day, both included"
    ) in shown
    for bad in (["treatment_day", -1, -3], ["treatment_day", 1], ["fabric_metres", 0, 1], ["nothing", 0, 1]):
        with pytest.raises(PlanError):
            compile_plan(window(bad), catalog(TEXTILE))


def test_the_request_near_describes_the_window_only_where_the_question_relates_rows_by_days() -> None:
    near, groups = "near", "groups"
    plain = "How many treatments are there?"
    related = "How many Rinsed treatments came 1 to 3 days after a Bleached treatment of the same batch?"
    draft = span_draft_prompt.draft
    assert draft(plain, TEXTILE, naming=near) == draft(plain, TEXTILE, naming=groups)
    assert draft(related, TEXTILE, naming=near) != draft(related, TEXTILE, naming=groups)
    assert "[day, low, high]" in draft(related, TEXTILE, naming=near)["messages"][0]["content"]
    assert "[day, low, high]" not in draft(related, TEXTILE, naming=groups)["messages"][0]["content"]
    repair = span_draft_prompt.repair(related, TEXTILE, "{}", "why", naming=near)
    assert repair["messages"][0] == draft(related, TEXTILE, naming=near)["messages"][0]
    for question in ("within 7 days of a Rinsed treatment", "two weeks earlier", "3 days before it"):
        assert span_draft_prompt._DAY_WINDOW.search(question), question
    compiled = compile_plan(window(["treatment_day", -3, -1]), catalog(TEXTILE))
    assert span_draft_prompt.rendering(compiled, near) == span_draft_prompt.rendering(compiled, groups)


def test_the_first_position_may_be_kept_with_another_condition_or_by_the_next_step() -> None:
    ranked = {"window": {"r": {"fn": "row_number", "per": ["batch_id"], "order": FIRST_BY_ROWS}}}
    both = one(
        [PER_HOUSE, ranked, {"filter": ["and", ["eq", "r", 1], ["eq", "dye_house", "Amber"]]}], COUNT_ROWS
    )
    assert textile(both) == 1 and picks(both) == []
    later = {
        "steps": [
            {"name": "r", "from": "rows", "do": [PER_HOUSE, ranked]},
            {"name": "s", "from": "r", "do": [{"filter": ["eq", "r", 1]}]},
        ],
        "answer": ["from", "s", ["count", ["eq", "dye_house", "Amber"]]],
        "empty": 0,
    }
    assert textile(later) == 1 and picks(later) == []
    # Read by a second step as well, the positions are a pick: that step sees every position.
    read_twice = {
        **later,
        "steps": [*later["steps"], {"name": "t", "from": "r", "do": [{"filter": ["le", "n", 5]}]}],
        "answer": ["add", ["from", "s", ["count"]], ["from", "t", ["count"]]],
    }
    assert ("matched", "place") in picks(read_twice)
    # One row per batch remains after the first position: an order inside each batch picks nothing.
    first_of_one = {
        **later,
        "steps": [
            later["steps"][0],
            {
                "name": "s",
                "from": "r",
                "do": [
                    {"filter": ["eq", "r", 1]},
                    {"group": ["batch_id"], "agg": {"h": ["first", "dye_house", [["batch_id", "asc"]]]}},
                ],
            },
        ],
        "answer": ["from", "s", ["count", ["eq", "h", "Amber"]]],
    }
    assert textile(first_of_one) == 1 and picks(first_of_one) == []


def test_the_question_says_which_things_take_part_in_their_own_words() -> None:
    for question in (
        "For each work order with at least one operation, its home workshop is the busiest one.",
        "A work order without any operation has no home workshop.",
    ):
        assert taking_part(question, MAINTENANCE, "entity") == "matched", question
    assert taking_part("Among the workshops where it has at least one operation.", MAINTENANCE, "place") == (
        "matched"
    )
    assert taking_part("A work order with no operation has both totals at 0.", MAINTENANCE, "entity") == ""


def test_groups_kept_by_a_test_their_zero_fails_are_the_same_groups_in_both_readings() -> None:
    # Over the Bleached rows only, a batch without one takes part in one reading only.
    bleached = {"filter": ["eq", "process_code", "Bleached"]}
    by_pair = {"group": ["dye_house", "batch_id"], "agg": {"m": ["sum", "dye_cost_cents"]}}
    order = [["m", "desc"], ["batch_id", "asc"]]
    ranked = {"window": {"r": {"fn": "row_number", "per": ["dye_house"], "order": order}}}
    count = ["from", "s", ["count", ["eq", "r", 2]]]
    # The batches inside each house, and the houses themselves: a house without a Bleached row has
    # its batches at 0 in one reading.
    both_kinds = [("matched", "entity"), ("matched", "place")]
    assert picks(one([bleached, by_pair, ranked], count)) == both_kinds
    # A group without a matching record has a total of 0, and a test above 0 leaves it out in both
    # readings; a test at or above 0, below 100 or other than 5 keeps it in one of them.
    for gone in (["gt", "m", 0], ["and", ["lt", 0, "m"], ["ne", "batch_id", 9]], ["le", "m", -1]):
        assert picks(one([bleached, by_pair, {"filter": gone}, ranked], count)) == [], gone
    for kept in (["ge", "m", 0], ["lt", "m", 100], ["ne", "m", 5]):
        assert picks(one([bleached, by_pair, {"filter": kept}, ranked], count)) == both_kinds, kept
