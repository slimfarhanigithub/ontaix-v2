"""A pick of a group over records that meet a condition, and which groups take part in it.

"Find the dye house with the largest total of X among the treatments that meet a condition, then
compute something about that house" has two readings. Only the groups with at least one matching
record take part (the groups that occur among the matching rows), or every group the release
lists takes part and one with no matching record counts as 0 (it can win when every other total
is negative, or tie at 0 and win by its name). The two give different figures on some data, so a
figure may be shown only where the question says which reading it means.

The plan walk finds every order and every largest or smallest value taken over groups (places,
regions, the parent records, the things the rows belong to) and says over which groups it is
taken: those that have a matching row ("matched"), every listed one ("every"), or a mixture of
the two ("mixed"). The rule `groups` admits such a plan only where the question states the
reading the plan takes, in its own words about the groups. Under the request "groups" the route
applies it; a question that does not say goes back to nobody and is refused. Every figure below
is computed by SQLite from the rows of `test_span_draft_plan`.
"""

from __future__ import annotations

import json

import pytest

from tests.test_span_draft_plan import MAINTENANCE, OPERATIONS, ORDERS, TEXTILE, TREATMENTS, one
from trial import span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import UNSAID, taking_part
from trial.span_draft_path import CHOSEN, ONE_CALL, Checks, Path, covered, findings
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import execute

SAME = '{"same": true}'
BY_SUM = [["m", "desc"], ["dye_house", "asc"]]


def picks(plan: dict, release=TEXTILE) -> list[tuple[str, str]]:
    return [(shape, over) for shape, over, _ in compile_plan(plan, catalog(release)).features.picks]


def textile(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None)


def maintenance(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(MAINTENANCE)).sql, MAINTENANCE, OPERATIONS, ORDERS)


def held(question: str, plan: dict, release=TEXTILE) -> list[str]:
    compiled = compile_plan(plan, catalog(release))
    return [w for w in findings(question, release, compiled) if w.startswith("groups:")]


def picked_then_counted(first: dict) -> dict:
    """The house a first step picks, then the number of its treatments of any process."""
    return {
        "steps": [
            first,
            {"name": "rows_of_it", "from": "rows", "do": [{"filter": ["exists", "s", ["dye_house"]]}]},
        ],
        "answer": ["from", "rows_of_it", ["count"]],
        "empty": 0,
    }


# The house with the largest total cost of its Rinsed treatments, then its number of treatments.
# Only Flax has a Rinsed treatment, of 0 cents: among the houses that have one, Flax is picked (1
# treatment); among the four listed houses all four stand at 0 and Amber comes first (2).
MATCHED = picked_then_counted(
    {
        "name": "s",
        "from": "rows",
        "do": [
            {"filter": ["eq", "process_code", "Rinsed"]},
            {"group": ["dye_house"], "agg": {"m": ["sum", "dye_cost_cents"]}},
            {"top": {"order": BY_SUM, "n": 1}},
        ],
    }
)
EVERY = picked_then_counted(
    {
        "name": "s",
        "from": "places",
        "do": [
            {"calc": {"m": ["rows", ["sum", "dye_cost_cents", ["eq", "process_code", "Rinsed"]]]}},
            {"top": {"order": BY_SUM, "n": 1}},
        ],
    }
)
SILENT = (
    "Which dye house has the largest total dye cost of its Rinsed treatments, ties to the house first in "
    "alphabetical order? How many treatments of any process did that house carry out?"
)
SAYS_MATCHED = SILENT.replace("? How", ", among the houses that have at least one Rinsed treatment? How")
SAYS_EVERY = SILENT.replace("? How", "? A house with no Rinsed treatment counts as 0. How")


def test_the_two_readings_give_different_figures_on_the_same_rows() -> None:
    assert textile(MATCHED) == 1
    assert textile(EVERY) == 2
    assert picks(MATCHED) == [("matched", "place")]
    assert picks(EVERY) == [("every", "place")]


def test_a_pick_over_groups_is_found_in_each_form_of_the_plan_language() -> None:
    grouped = {"group": ["dye_house"], "agg": {"m": ["sum", "dye_cost_cents"]}}
    largest = ["from", "s", ["max", "m"]]
    # The largest or smallest total itself, as the answer.
    assert picks(one([grouped], largest)) == [("matched", "place")]
    assert picks(one([grouped], ["from", "s", ["min", "m"]])) == [("matched", "place")]
    # A sum, a count or an average over the groups is no pick.
    assert picks(one([grouped], ["from", "s", ["sum", "m"]])) == []
    assert picks(one([grouped], ["from", "s", ["count"]])) == []
    # The first or last value of an order over the groups.
    first = ["from", "s", ["first", "m", BY_SUM]]
    assert picks(one([grouped], first)) == [("matched", "place")]
    # Top N, a skip, the smallest first, and an order on the name of the group alone.
    for top in (
        {"order": BY_SUM, "n": 2},
        {"order": BY_SUM, "n": 1, "skip": 1},
        {"order": [["m", "asc"], ["dye_house", "asc"]], "n": 1},
        {"order": [["dye_house", "asc"]], "n": 1},
    ):
        assert picks(one([grouped, {"top": top}], ["from", "s", ["count"]])) == [("matched", "place")], top
    # A rank or a position over the groups, then the first of them kept by a filter.
    for fn in ("row_number", "rank", "dense_rank"):
        ranked = {"window": {"r": {"fn": fn, "order": BY_SUM if fn == "row_number" else [["m", "desc"]]}}}
        plan = one([grouped, ranked, {"filter": ["eq", "r", 1]}], ["from", "s", ["count"]])
        assert picks(plan) == [("matched", "place")], fn
    # A total per house carried onto every row by a window, then the top row by it.
    per_house = {"window": {"m": {"fn": "sum", "of": "dye_cost_cents", "per": ["dye_house"]}}}
    rows_top = {"top": {"order": [["m", "desc"], ["treatment_id", "asc"]], "n": 1}}
    assert picks(one([per_house, rows_top], ["from", "s", ["count"]])) == [("matched", "place")]
    # The largest of a group of groups, taken across them in a second group.
    across = {"group": [], "agg": {"best": ["max", "m"]}}
    assert picks(one([grouped, across], ["from", "s", ["sum", "best"]])) == [("matched", "place")]


def test_the_largest_count_over_groups_as_the_answer_is_the_same_in_both_readings() -> None:
    # A count is never below 0 and a group with a matching record counts at least 1: a group
    # without one changes the largest count only where no group has a matching record, and the
    # answer is 0 then in both readings.
    rinsed = {"filter": ["eq", "process_code", "Rinsed"]}
    counted = {"group": ["dye_house"], "agg": {"n": ["count"]}}
    assert picks(one([rinsed, counted], ["from", "s", ["max", "n"]])) == []
    inside = {"group": ["dye_house"], "agg": {"n": ["count", ["eq", "process_code", "Rinsed"]]}}
    assert picks(one([inside], ["from", "s", ["max", "n"]])) == []
    listed = {"calc": {"n": ["rows", ["distinct", "batch_id", ["eq", "process_code", "Rinsed"]]]}}
    assert picks(one([listed], ["from", "s", ["max", "n"]], source="places")) == []
    # Every other form stays a pick: another figure when nothing matches, the smallest count, a
    # largest total, a count read in arithmetic, and the group the count picks.
    assert picks(one([rinsed, counted], ["from", "s", ["max", "n"]], empty=5)) == [("matched", "place")]
    assert picks(one([rinsed, counted], ["from", "s", ["min", "n"]])) == [("matched", "place")]
    summed = {"group": ["dye_house"], "agg": {"n": ["sum", "fabric_metres"]}}
    assert picks(one([rinsed, summed], ["from", "s", ["max", "n"]])) == [("matched", "place")]
    doubled = ["mul", ["from", "s", ["max", "n"]], 2]
    assert picks(one([rinsed, counted], doubled)) == [("matched", "place")]
    # The first house in the descending order of its count, read as that count, is the largest
    # count; read by a later step it picks a house.
    top = {"top": {"order": [["n", "desc"], ["dye_house", "asc"]], "n": 1}}
    for read in (
        ["from", "s", ["sum", "n"]],
        ["from", "s", ["max", "n"]],
        ["coalesce", ["from", "s", ["max", "n"]], 0],
    ):
        assert picks(one([rinsed, counted, top], read)) == [], read
    assert picks(one([rinsed, counted, top], ["from", "s", ["min", "n"]])) == [("matched", "place")] * 2
    assert picks(picked_then_counted({"name": "s", "from": "rows", "do": [rinsed, counted, top]})) == [
        ("matched", "place")
    ]
    smallest_first = {"top": {"order": [["n", "asc"], ["dye_house", "asc"]], "n": 1}}
    assert picks(one([rinsed, counted, smallest_first], ["from", "s", ["sum", "n"]])) == [
        ("matched", "place")
    ]
    # The days from the earliest to the latest day of one batch are never below 0 either; the
    # days between two other values may be.
    spans = {"group": ["batch_id"], "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]}}
    span = {"calc": {"d": ["days", "a", "b", "gap"]}}
    assert picks(one([rinsed, spans, span], ["from", "s", ["max", "d"]])) == []
    clamped = {"calc": {"d": ["greatest", 0, ["days", "b", "a", "gap"]]}}
    assert picks(one([rinsed, spans, clamped], ["from", "s", ["max", "d"]])) == []
    reversed_span = {"calc": {"d": ["days", "b", "a", "gap"]}}
    assert picks(one([rinsed, spans, reversed_span], ["from", "s", ["max", "d"]])) == [("matched", "entity")]


def test_an_order_inside_each_group_is_no_pick_of_a_group() -> None:
    by_day = [["treatment_day", "asc"], ["treatment_id", "asc"]]
    numbered = {"window": {"n": {"fn": "row_number", "per": ["dye_house"], "order": by_day}}}
    assert picks(one([numbered, {"filter": ["eq", "n", 1]}], ["from", "s", ["count"]])) == []
    months = {"group": ["dye_house", "month"], "agg": {"m": ["sum", "dye_cost_cents"]}}
    month = {"calc": {"month": ["month", "treatment_day"]}}
    order = [["m", "desc"], ["dye_house", "asc"], ["month", "asc"]]
    best = {"group": ["dye_house"], "agg": {"top_month": ["first", "month", order]}}
    assert picks(one([month, months, best], ["from", "s", ["sum", "top_month"]])) == []
    # The first row of an order over rows picks a row, not a group.
    assert picks(one([{"top": {"order": by_day, "n": 1}}], ["from", "s", ["count"]])) == []
    # A pick of the first listed house by its name reads no record.
    by_name = {"top": {"order": [["dye_house", "asc"]], "n": 1}}
    assert picks(one([by_name], ["from", "s", ["count"]], source="places")) == []


def test_which_groups_take_part_follows_the_rows_and_the_condition_of_the_total() -> None:
    top = {"top": {"order": BY_SUM, "n": 1}}
    count = ["from", "s", ["count"]]
    # Over every row, the condition inside the total: houses with rows but none that matches
    # take part as 0, houses without any row do not.
    rinsed = ["eq", "process_code", "Rinsed"]
    inside = {"group": ["dye_house"], "agg": {"m": ["sum", "dye_cost_cents", rinsed]}}
    assert picks(one([inside, top], count)) == [("mixed", "place")]
    flagged = {"group": ["dye_house"], "agg": {"m": ["sum", ["if", "hold_instruction", "dye_cost_cents", 0]]}}
    assert picks(one([flagged, top], count)) == [("mixed", "place")]
    # The listed houses kept by a test on their own records take part only with such a record.
    counted = {"calc": {"m": ["rows", ["sum", "dye_cost_cents"]], "k": ["rows", ["count"]]}}
    kept = {"filter": ["ge", "k", 0]}
    assert picks(one([counted, kept, top], count, source="places")) == [("matched", "place")]
    # Kept by a test that a house without a record fails, they are the same houses in both
    # readings: the listed houses with a row.
    with_a_row = {"filter": ["gt", "k", 0]}
    assert picks(one([counted, with_a_row, top], count, source="places")) == []
    # The listed houses kept by their name only still take part without a record.
    named = {"filter": ["in", "dye_house", ["Amber", "Lichen"]]}
    assert picks(one([counted, named, top], count, source="places")) == [("every", "place")]
    # A total over a group of the matching rows, joined onto the listed houses: undefined where a
    # house has none, so the two readings are mixed.
    joined = {
        "steps": [
            {
                "name": "t",
                "from": "rows",
                "do": [{"group": ["dye_house"], "agg": {"m": ["sum", "dye_cost_cents"]}}],
            },
            {"name": "s", "from": "places", "do": [{"join": {"step": "t", "on": ["dye_house"]}}, top]},
        ],
        "answer": count,
        "empty": 0,
    }
    assert picks(joined) == [("mixed", "place")]


def test_a_pick_of_a_thing_the_rows_belong_to_depends_on_the_rows_it_is_taken_over() -> None:
    by_batch = [["m", "desc"], ["batch_id", "asc"]]
    top = {"top": {"order": by_batch, "n": 1}}
    count = ["from", "s", ["count"]]
    # On a release without parent records a batch exists through its rows: over every row the
    # batches are the same in both readings.
    every_row = {"group": ["batch_id"], "agg": {"m": ["count"]}}
    assert picks(one([every_row, top], count)) == []
    # Over the matching rows only the batches with one take part; with the condition inside the
    # count every batch takes part.
    rinsed = {"filter": ["eq", "process_code", "Rinsed"]}
    assert picks(one([rinsed, every_row, top], count)) == [("matched", "entity")]
    inside = {"group": ["batch_id"], "agg": {"m": ["count", ["eq", "process_code", "Rinsed"]]}}
    assert picks(one([inside, top], count)) == [("every", "entity")]
    # With parent records, a group over the rows leaves out the work orders without any.
    order_top = {"top": {"order": [["m", "desc"], ["work_order_id", "asc"]], "n": 1}}
    grouped = {"group": ["work_order_id"], "agg": {"m": ["count"]}}
    assert picks(one([grouped, order_top], count), MAINTENANCE) == [("matched", "entity")]
    per_order = {"calc": {"m": ["rows", ["count"]]}}
    assert picks(one([per_order, order_top], count, source="parents"), MAINTENANCE) == [("every", "entity")]
    # The work orders with the largest authorised amount of their own: no record of theirs is read.
    own = {"top": {"order": [["authorised_cents", "desc"], ["work_order_id", "asc"]], "n": 2}}
    assert picks(one([own], count, source="parents"), MAINTENANCE) == []


def test_a_pick_of_a_region_over_parent_records_and_over_the_listed_regions() -> None:
    year = ["eq", ["year", "request_day"], 2025]
    by_total = {"top": {"order": [["m", "desc"], ["service_region", "asc"]], "n": 1}}
    occurring = one(
        [
            {"filter": year},
            {"group": ["service_region"], "agg": {"m": ["sum", "authorised_cents"]}},
            by_total,
        ],
        ["from", "s", ["count"]],
        source="parents",
    )
    listed = one(
        [{"calc": {"m": ["parents", ["sum", "authorised_cents", year]]}}, by_total],
        ["from", "s", ["count"]],
        source="regions",
    )
    assert picks(occurring, MAINTENANCE) == [("matched", "region")]
    assert picks(listed, MAINTENANCE) == [("every", "region")]
    assert maintenance(occurring) == maintenance(listed) == 1


def test_the_question_is_read_for_which_groups_take_part() -> None:
    cases = {
        "": (
            SILENT,
            "Which dye house treated the most metres? Answer 0 if there is no treatment at all.",
            "Which dye house has the largest total? Count each batch once, even one with no Rinsed "
            "treatment.",
            "For the dye house with the largest total, answer 0 if the house has no treatment.",
            "Which dye house has the largest Rinsed total? Every batch counts, also one with nothing.",
            # The size of the list, or some of its names, say which groups are compared and not
            # what a group without a record counts: readers differ on them.
            "Look at all four dye houses and take the one with the largest Rinsed total.",
            "For each of the four dye houses, sum the Rinsed cost; which house has the largest?",
            "Amber or Lichen, whichever has the larger Rinsed total: how many treatments did it have?",
        ),
        "matched": (
            SAYS_MATCHED,
            "Only dye houses with a Rinsed treatment take part; which has the largest total?",
            "Of the dye houses that recorded at least one Rinsed treatment, take the one with the largest "
            "total.",
            "Which dye house has the largest Rinsed total? A house without any Rinsed treatment does not "
            "count.",
            "Which dye house has the largest Rinsed total? Leave out houses with no Rinsed treatment.",
            "Only consider dye houses that have at least one Rinsed treatment.",
        ),
        "every": (
            SAYS_EVERY,
            "Look at all four dye houses, a house with no Rinsed treatment counting as 0; take the largest.",
            "Which dye house has the largest Rinsed total, including any house with no Rinsed treatment?",
            "Which dye house has the largest Rinsed total? A house with none still takes part, at 0.",
            "Counting a house without any Rinsed treatment as 0, which house has the largest Rinsed total?",
            "Of Amber, Madder, Lichen and Flax, which has the largest Rinsed total?",
        ),
        "both": ("Only dye houses with a Rinsed treatment take part, and a house with none counts as 0.",),
    }
    for said, questions in cases.items():
        for question in questions:
            assert taking_part(question, TEXTILE, "place") == said, question
    # Words about another kind of thing say nothing of the groups.
    assert taking_part("Only batches with a Rinsed treatment take part.", TEXTILE, "place") == ""
    assert taking_part("Only batches with a Rinsed treatment take part.", TEXTILE, "entity") == "matched"
    assert taking_part("A region with no work order in 2025 counts as 0.", MAINTENANCE, "region") == "every"
    assert taking_part("A work order without any operation does not take part.", MAINTENANCE, "entity") == (
        "matched"
    )


def test_the_rule_admits_a_pick_only_where_the_question_says_which_groups_take_part() -> None:
    for plan in (MATCHED, EVERY):
        (silent,) = held(SILENT, plan)
        assert UNSAID in silent
    assert held(SAYS_MATCHED, MATCHED) == []
    assert held(SAYS_EVERY, EVERY) == []
    (wrong_way,) = held(SAYS_EVERY, MATCHED)
    assert "start from the listed" in wrong_way and UNSAID not in wrong_way
    (other_way,) = held(SAYS_MATCHED, EVERY)
    assert "only those with one take part" in other_way and UNSAID not in other_way
    mixed = one(
        [
            {
                "group": ["dye_house"],
                "agg": {"m": ["sum", "dye_cost_cents", ["eq", "process_code", "Rinsed"]]},
            },
            {"top": {"order": BY_SUM, "n": 1}},
        ],
        ["from", "s", ["count"]],
    )
    for question in (SILENT, SAYS_MATCHED, SAYS_EVERY):
        assert len(held(question, mixed)) == 1, question
    # A plan without a pick of a group is never held by this rule.
    assert held(SILENT, one([], ["from", "rows", ["count"]])) == []


class Calls:
    """A model that drafts one plan, answers every comparison with `SAME` and keeps every request."""

    def __init__(self, plan: dict):
        self.plan = json.dumps({"plan": plan})
        self.bodies: list[dict] = []

    def __call__(self, body: dict) -> dict:
        self.bodies.append(body)
        if body["max_completion_tokens"] == span_draft_prompt.SAME_TOKENS:
            return payload(SAME)
        return payload(self.plan)


def test_under_the_request_groups_a_silent_question_is_refused_without_a_repair_turn() -> None:
    model = Calls(MATCHED)
    path = Path(model, CHOSEN, repair=True, naming="groups")
    found = path.decide(SILENT, payload(model.plan), TEXTILE)
    assert found.kind == "blocked" and found.sql is None
    reasons = path.outcome(SILENT, payload(model.plan), TEXTILE).reasons
    assert any(r.startswith("groups:") and UNSAID in r for r in reasons)
    # No repair turn: no plan answers a question that does not say which groups take part.
    assert not [b for b in model.bodies if len(b["messages"]) > 2]
    # The same reply under the request "remains" is admitted, as it was drafted.
    earlier = Path(Calls(MATCHED), CHOSEN, repair=True, naming="remains")
    assert earlier.decide(SILENT, payload(model.plan), TEXTILE).kind == "sql"


def test_under_the_request_groups_a_stated_reading_is_admitted_or_sent_back_once() -> None:
    assert (
        Path(Calls(MATCHED), CHOSEN, repair=True, naming="groups")
        .decide(SAYS_MATCHED, payload(json.dumps({"plan": MATCHED})), TEXTILE)
        .kind
        == "sql"
    )
    assert (
        Path(Calls(EVERY), CHOSEN, repair=True, naming="groups")
        .decide(SAYS_EVERY, payload(json.dumps({"plan": EVERY})), TEXTILE)
        .kind
        == "sql"
    )
    # The reading the question states and the plan does not take goes back once with what the
    # rule found, and the reply to that turn is admitted when it takes the stated reading.
    model = Calls(EVERY)
    mended = Path(model, CHOSEN, repair=True, naming="groups").decide(
        SAYS_EVERY, payload(json.dumps({"plan": MATCHED})), TEXTILE
    )
    assert mended.kind == "sql"
    (turn,) = [b for b in model.bodies if len(b["messages"]) > 2]
    assert "groups:" in turn["messages"][-1]["content"]
    # Without the rule chosen the request applies nothing of it.
    assert (
        Path(Calls(MATCHED), Checks(), naming="groups")
        .decide(SILENT, payload(json.dumps({"plan": MATCHED})), TEXTILE)
        .kind
        == "sql"
    )


def test_the_request_groups_drafts_and_compares_as_remains() -> None:
    draft = span_draft_prompt.draft
    assert draft("q", TEXTILE, naming="groups") == draft("q", TEXTILE, naming="remains")
    assert span_draft_prompt.second("q", TEXTILE, naming="groups") == span_draft_prompt.second(
        "q", TEXTILE, naming="remains"
    )
    compiled = compile_plan(MATCHED, catalog(TEXTILE))
    assert span_draft_prompt.rendering(compiled, "groups") == span_draft_prompt.rendering(compiled, "remains")
    assert Path(Calls(MATCHED)).naming == "periods"
    # The checks themselves are those of every earlier request: the request adds the rule.
    assert "groups" not in ONE_CALL.cover and "groups" not in CHOSEN.cover


def test_the_request_groups_admits_no_wrong_plan_that_remains_refuses() -> None:
    from tests.span_draft_sets import sets
    from tests.test_span_draft_wrong import SAVED, wrong_plans
    from tests.test_span_evidence_breadth import RELEASES

    cases = {case.key: case for found in sets().values() for case in found}
    grouped = Path(SAVED, CHOSEN, naming="groups")
    held, admitted = [], []
    for plan in wrong_plans():
        case = cases[plan["key"]]
        r = RELEASES[case.release]
        compiled = compile_plan(plan["wrong"], catalog(r))
        reasons = grouped.refusals(case.question, r, compiled)
        if not covered(case.question, r, compiled, ONE_CALL.cover) and any(
            w.startswith("groups:") for w in reasons
        ):
            held.append(plan["key"])
        if not reasons:
            admitted.append(plan["key"])
    # The two the chosen checks admit under "remains", and no other; of the plans the other rules
    # pass, the rule holds five wrong picks besides, a tie rule or a direction reversed on a
    # question that does not say which groups take part. The wrong tie rule of P1-12 picks among
    # the networks with a matching check, kept by a count above 0, the same networks in both
    # readings: the comparison refuses it.
    assert admitted == ["O-36", "T-13"]
    assert sorted(held) == ["B82-3", "U-5", "V-1", "Y52-14", "Y53-9"]


@pytest.mark.parametrize("over", ["place", "region", "entity"])
def test_a_question_with_nothing_on_the_groups_is_unsaid_for_every_kind_of_group(over: str) -> None:
    release = TEXTILE if over == "place" else MAINTENANCE
    assert taking_part("How many treatments are there?", release, over) == ""
