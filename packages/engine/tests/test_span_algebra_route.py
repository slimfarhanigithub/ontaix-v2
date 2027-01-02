"""The request "algebra" on the drafting route: a plan of the algebra read, checked, refused by a
target that lacks an identifier, worded for the comparison, and given the facts the rules read.

The rules are those of the route, read on facts of the algebra's operations: which members a pick,
an average or a count across places, regions or the things the rows belong to is taken over (by a
list, by the data, or the two at once), sums of a parent's value over its rows, counts of a step of
one row, the end days of a number of days, the month rules. Nothing here calls a model.
"""

from __future__ import annotations

import json

from tests.test_span_draft_plan import TEXTILE, TREATMENTS
from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_path, span_draft_prompt
from trial.framework_compare import payload
from trial.span_algebra_route import TargetRefused, compile_algebra, text_fields
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import uncovered
from trial.span_draft_path import CHOSEN, Path, read
from trial.span_staged_eval import execute

SERVICE = RELEASES["service"]


def plan_of(steps: list, column: str = "n", empty: int = 0) -> dict:
    return {"steps": steps, "answer": {"step": steps[-1]["name"], "column": column}, "empty": empty}


def rules(plan: dict, question: str, release=TEXTILE) -> list[str]:
    compiled = compile_algebra(plan, catalog(release))
    return [w.split(":")[0] for w in uncovered(question, release, compiled.features)]


BLEACHED = ["sum", "dye_cost_cents", ["eq", "process_code", "Bleached"]]
BY_HOUSE = {"name": "h", "from": "rows", "do": [{"group": ["dye_house"], "agg": {"t": BLEACHED}}]}
EVERY = (
    "Rank the four dye houses by their total Bleached dye cost, highest first. What rank does Lichen hold? "
    "Every one of the four houses takes part, and a house with no Bleached treatment takes part with a "
    "total of 0."
)


def _ranked(source: str | dict, extra: list) -> dict:
    rank = {"window": {"r": {"fn": "rank", "order": [["t", "desc"]]}}}
    lichen = {"filter": ["eq", "dye_house", "Lichen"]}
    one = {"group": [], "agg": {"n": ["max", "r"]}}
    return plan_of([BY_HOUSE, {"name": "s", "from": source, "do": [*extra, rank, lichen, one]}])


def test_a_rank_over_the_houses_with_rows_is_refused_where_every_house_takes_part() -> None:
    # The wrong reading: only the houses with a row take part.
    assert "groups" in rules(_ranked("h", []), EVERY)
    # The right one: every listed house, its total from the grouped rows, 0 where it has none.
    joined = [
        {"join": {"step": "h", "kind": "left", "on": [["dye_house", "dye_house"]]}},
        {"derive": {"total": ["coalesce", "t", 0]}},
    ]
    every = _ranked({"list": "places"}, joined)
    every["steps"][1]["do"][2]["window"]["r"]["order"] = [["total", "desc"]]
    assert "groups" not in rules(every, EVERY)
    # Without the coalesce the totals are those of the houses with rows, read onto every house.
    mixed = _ranked({"list": "places"}, joined[:1])
    assert "groups" in rules(mixed, EVERY)


def test_a_cross_of_two_lists_has_every_member_of_both() -> None:
    cross = {"cross": [{"list": "places"}, {"list": "states"}]}
    per = {"group": ["dye_house", "process_code"], "agg": {"m": ["sum", "fabric_metres"]}}
    cells = {"name": "c", "from": "rows", "do": [per]}
    grid = {
        "name": "s",
        "from": cross,
        "do": [
            {
                "join": {
                    "step": "c",
                    "kind": "left",
                    "on": [["dye_house", "dye_house"], ["process_code", "process_code"]],
                }
            },
            {"derive": {"v": ["coalesce", "m", 0]}},
            {"group": ["dye_house"], "agg": {"top": ["max", "v"]}},
            {"order": [["top", "desc"], ["dye_house", "asc"]], "take": 1},
            {"derive": {"n": "top"}},
        ],
    }
    question = (
        "For each of the four dye houses take the largest of its totals of fabric metres by process, a "
        "process "
        "with no row counting 0; every house takes part. What is the largest of these?"
    )
    assert not {"groups", "spread"} & set(rules(plan_of([cells, grid]), question))


def test_a_filter_that_zero_fails_keeps_the_same_members_in_both_readings() -> None:
    # Over the Bleached rows only, a batch without one has no row: the batches depend on the reading.
    bleached = {"filter": ["eq", "process_code", "Bleached"]}
    counts = {"group": ["batch_id"], "agg": {"k": ["count"], "m": ["sum", "fabric_metres"]}}
    two = {"filter": ["ge", "k", 2]}
    average = {"group": [], "agg": {"a": ["avg", "m"]}}
    rounded = {"derive": {"n": ["round", "a", "floor"]}}
    plan = plan_of([{"name": "s", "from": "rows", "do": [bleached, counts, two, average, rounded]}])
    question = (
        "Over the batches with at least 2 Bleached treatments, what is the average of their metres, "
        "rounded down?"
    )
    assert "spread" not in rules(plan, question)
    plan["steps"][0]["do"].remove(two)
    assert "spread" in rules(plan, "What is the average of the Bleached metres of a batch, rounded down?")


def test_the_largest_of_a_value_never_below_0_is_the_same_in_both_readings() -> None:
    counts = {
        "name": "c",
        "from": "rows",
        "do": [
            {"filter": ["eq", "process_code", "Bleached"]},
            {"group": ["dye_house"], "agg": {"k": ["count"]}},
        ],
    }
    largest = {"name": "s", "from": "c", "do": [{"group": [], "agg": {"n": ["max", "k"]}}]}
    question = "What is the largest number of Bleached treatments at one dye house?"
    assert "groups" not in rules(plan_of([counts, largest]), question)
    # With another default the readings differ where no house has a Bleached treatment.
    assert "groups" in rules(plan_of([counts, largest], empty=-1), question)


def test_the_facts_of_days_months_parents_and_one_row() -> None:
    days = {
        "derive": {
            "g": ["days_between", "treatment_day", "2025-06-01"],
            "b": ["count_days", "treatment_day", "2025-06-01"],
        }
    }
    f = compile_algebra(
        plan_of([{"name": "s", "from": "rows", "do": [days, {"group": [], "agg": {"n": ["sum", "g"]}}]}]),
        catalog(TEXTILE),
    ).features
    assert f.ends == {"gap", "both"} and "2025-06-01" in f.dates
    shifted = {
        "derive": {
            "d": ["add_months", "treatment_day", 1, "end"],
            "m": ["months_between", "treatment_day", "2025-06-01", "day"],
        }
    }
    f = compile_algebra(
        plan_of([{"name": "s", "from": "rows", "do": [shifted, {"group": [], "agg": {"n": ["sum", "m"]}}]}]),
        catalog(TEXTILE),
    ).features
    assert f.shifts == {"clamped"} and f.months == {"day"}
    fees = plan_of(
        [{"name": "s", "from": "rows", "do": [{"group": [], "agg": {"n": ["sum", "annual_fee_cents"]}}]}]
    )
    assert compile_algebra(fees, catalog(SERVICE)).features.repeated
    first = {
        "name": "f",
        "from": "rows",
        "do": [{"order": [["treatment_day", "asc"], ["treatment_id", "asc"]], "take": 1}],
    }
    counted = {"name": "s", "from": "f", "do": [{"group": [], "agg": {"n": ["count"]}}]}
    assert compile_algebra(plan_of([first, counted]), catalog(TEXTILE)).features.one_row


def test_the_route_compiles_an_algebra_plan_to_the_trino_statement() -> None:
    plan = plan_of(
        [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"filter": ["eq", "process_code", "Bleached"]},
                    {"group": [], "agg": {"n": ["sum", "fabric_metres"]}},
                ],
            }
        ]
    )
    compiled = compile_algebra(plan, catalog(TEXTILE))
    assert "memory.ops.portable_51_dye_treatments" in compiled.sql
    assert execute(compiled.sql, TEXTILE, TREATMENTS, None) == 140  # 40, 10 and 90 metres
    assert "Answer: n of the one row of step s." in compiled.text
    assert "process_code is Bleached" in compiled.text


def test_an_algebra_reply_on_the_route() -> None:
    plan = plan_of([{"name": "s", "from": "rows", "do": [{"group": [], "agg": {"n": ["count"]}}]}])
    question = "How many treatments are there?"
    bodies: list[dict] = []

    def model(body: dict) -> dict | None:
        bodies.append(body)
        return payload('{"same": true}')

    found = Path(model, CHOSEN, naming="algebra").decide(
        question, payload(json.dumps({"plan": plan})), TEXTILE
    )
    assert found.kind == "sql" and execute(found.sql or "", TEXTILE, TREATMENTS, None) == 5
    (compared,) = bodies
    assert "Answer: n of the one row of step s." in compared["messages"][1]["content"]
    assert "colour_note: the free text of the note" in compared["messages"][1]["content"]
    # A route plan is not an algebra plan: the reply is read as invalid, with the algebra's reason.
    route_plan = {"steps": [], "answer": ["from", "rows", ["count"]], "empty": 0}
    assert read(json.dumps({"plan": route_plan}), TEXTILE, compiler=compile_algebra).kind == "invalid"


def test_a_target_that_refuses_ends_the_position_with_its_own_text() -> None:
    def narrow(plan: object, cat: object) -> object:
        raise TargetRefused("the target trino cannot evaluate op:join.mark")

    found = read(json.dumps({"plan": {"steps": []}}), TEXTILE, compiler=narrow)  # type: ignore[arg-type]
    assert found.kind == "cannot" and found.reasons == ("the target trino cannot evaluate op:join.mark",)


def test_the_algebra_request_and_the_earlier_ones() -> None:
    # The module's route and a path built without a request draft under "algebra"; "periods" is
    # chosen by name.
    assert span_draft_path._SAVED.naming == "algebra"
    assert span_draft_path._SAVED.repair and span_draft_path._SAVED.compiler is compile_algebra
    assert Path(span_draft_path._SAVED.model).naming == "algebra"
    assert Path(span_draft_path._SAVED.model, naming="periods").compiler is not compile_algebra
    question = "How many treatments are there?"
    algebra = span_draft_prompt.draft(question, TEXTILE, "none", "algebra")
    system, user = (m["content"] for m in algebra["messages"])
    assert '{"list": "places"}' in system and '"answer": {"step": S, "column": C}' in system
    assert "colour_note: free text" in user and text_fields(TEXTILE) == ("colour_note",)
    periods = span_draft_prompt.draft(question, TEXTILE, "none", "periods")
    assert (
        '{"list"' not in periods["messages"][0]["content"]
        and "colour_note: free text" not in periods["messages"][1]["content"]
    )
    assert len(system) < len(periods["messages"][0]["content"])
    assert Path(lambda body: None).naming == "algebra"


def test_a_condition_inside_an_aggregate_gives_every_member_a_value() -> None:
    # The three batches with the most Bleached treatments, ties to the lower batch: a batch with
    # treatments but none Bleached has 0 and can be picked, which only one reading allows.
    counts = {"group": ["batch_id"], "agg": {"k": ["count", ["eq", "process_code", "Bleached"]]}}
    top = {"order": [["k", "desc"], ["batch_id", "asc"]], "take": 3}
    plan = plan_of(
        [{"name": "s", "from": "rows", "do": [counts, top, {"group": [], "agg": {"n": ["sum", "k"]}}]}]
    )
    question = "What is the total of Bleached treatments of the three batches with the most of them?"
    assert "groups" in rules(plan, question)


def test_the_first_place_of_each_thing_by_a_count_of_its_rows_is_the_same_in_both_readings() -> None:
    # A home house per batch: the house with the most of its treatments, kept at position 1.
    counts = {"group": ["batch_id", "dye_house"], "agg": {"k": ["count"]}}
    order = [["k", "desc"], ["dye_house", "asc"]]
    ranked = {"window": {"p": {"fn": "row_number", "per": ["batch_id"], "order": order}}}
    homes = {"name": "h", "from": "rows", "do": [counts, ranked]}
    kept = {
        "name": "s",
        "from": "h",
        "do": [{"filter": ["eq", "p", 1]}, {"filter": ["eq", "dye_house", "Amber"]}],
    }
    counted = {"group": [], "agg": {"n": ["count"]}}
    kept["do"].append(counted)
    question = "How many batches have Amber as their home house, the house with most of their treatments?"
    found = rules(plan_of([homes, kept]), question)
    assert "groups" not in found and "pairs" not in found
    # Keeping the second position is a pick of its own.
    kept["do"][0] = {"filter": ["eq", "p", 2]}
    assert "groups" in rules(plan_of([homes, kept]), question)


def test_one_added_to_a_number_of_months_counts_both_end_months() -> None:
    spans = {"group": ["batch_id"], "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]}}
    months = {"derive": {"m": ["add", ["months_between", "a", "b", "calendar"], 1]}}
    plan = plan_of(
        [{"name": "s", "from": "rows", "do": [spans, months, {"group": [], "agg": {"n": ["max", "m"]}}]}]
    )
    silent = "What is the largest number of calendar months from a batch's first month to its last month?"
    assert "ends" in rules(plan, silent)
    stated = (
        "What is the largest number of calendar months a batch covers, counting both its first and its last "
        "month?"
    )
    assert "ends" not in rules(plan, stated)


def test_a_count_of_rows_less_1_is_never_below_0() -> None:
    counts = {"group": ["batch_id"], "agg": {"k": ["count"]}}
    halves = {"derive": {"pairs": ["div", ["mul", "k", ["sub", "k", 1]], 2, "floor"]}}
    plan = plan_of(
        [{"name": "s", "from": "rows", "do": [counts, halves, {"group": [], "agg": {"n": ["sum", "pairs"]}}]}]
    )
    assert "negative" not in rules(plan, "How many pairs of treatments of the same batch are there?")
    signed = {"derive": {"pairs": ["div", ["sub", "k", 3], 2, "floor"]}}
    plan["steps"][0]["do"][1] = signed
    assert "negative" in rules(plan, "What is the sum of half of each batch's count less 3, rounded down?")


def test_a_left_join_on_no_columns_reads_the_one_row_of_the_other_step() -> None:
    plan = plan_of(
        [
            {"name": "t", "from": "rows", "do": [{"group": [], "agg": {"total": ["count"]}}]},
            {
                "name": "s",
                "from": {"list": "places"},
                "do": [
                    {"join": {"step": "t", "kind": "left", "on": []}},
                    {"group": [], "agg": {"n": ["max", "total"]}},
                ],
            },
        ]
    )
    text = compile_algebra(plan, catalog(TEXTILE)).text
    assert "give each row the columns total of the one row of step t (undefined where it has none)" in text
    assert "the same  " not in text and "the same (" not in text


def test_a_left_join_with_a_condition_says_the_condition() -> None:
    plan = plan_of(
        [
            {"name": "t", "from": "rows", "do": [{"group": ["dye_house"], "agg": {"total": ["count"]}}]},
            {
                "name": "s",
                "from": {"list": "places"},
                "do": [
                    {
                        "join": {
                            "step": "t",
                            "kind": "left",
                            "on": [["dye_house", "dye_house"]],
                            "where": ["gt", ["their", "total"], 2],
                        }
                    },
                    {"group": [], "agg": {"n": ["count", ["is_undefined", "total"]]}},
                ],
            },
        ]
    )
    text = compile_algebra(plan, catalog(TEXTILE)).text
    assert "give each row the columns total of the row of step t that has the same dye_house where " in text
    assert "total" in text.split("that has the same dye_house where ", 1)[1].split("(undefined")[0]
    assert " 2" in text.split("that has the same dye_house where ", 1)[1].split("(undefined")[0]
