"""The typed plan of the drafting route: what each construct computes and what the compiler
refuses. Every figure is computed by SQLite from rows written here."""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved
from trial.span_draft_path import Path
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import detail, execute, parent

TEXTILE = RELEASES["textile"]
MAINTENANCE = RELEASES["maintenance"]

# Days: 2 May 2025 is a Friday. The last row stands at a place the release does not permit.
TREATMENTS = [
    detail(1, "2025-05-02", "B", "Amber", 40, 5000, False),
    detail(1, "2025-05-03", "B", "Amber", 10, -1250, True),
    detail(1, "2025-05-04", "X", "Madder", 25, 7200, False),
    detail(2, "2025-05-10", "B", "Madder", 90, 26000, False),
    detail(2, "2025-05-11", "R", "Flax", 12, 0, False),
    detail(3, "2025-06-01", "B", "Elsewhere", 500, 99999, False),
]
# Work order 3 has no operation; work order 4 stands in a region the release does not permit.
ORDERS = [
    parent(1, "2025-04-30", 9000, "Basin"),
    parent(2, "2025-05-01", 100, "Orchard"),
    parent(3, "2025-05-01", 100, "Basin"),
    parent(4, "2025-05-01", 100, "Nowhere"),
]
OPERATIONS = [
    detail(1, "2025-05-02", "C", "Pulley", 40, 5000, False),
    detail(1, "2025-05-08", "A", "Spindle", 10, 6000, True),
    detail(2, "2025-05-03", "C", "Piston", 5, 50, False),
    detail(4, "2025-05-03", "C", "Piston", 5, 50, False),
]


def one(do: list, answer: object, empty: object = 0, source: str = "rows") -> dict:
    return {"steps": [{"name": "s", "from": source, "do": do}], "answer": answer, "empty": empty}


def textile(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None)


def maintenance(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(MAINTENANCE)).sql, MAINTENANCE, OPERATIONS, ORDERS)


COUNT = ["from", "s", ["count"]]
WEEKEND = ["in", ["weekday", "treatment_day"], [6, 7]]
RUNS = [
    {"group": ["treatment_day"], "agg": {}},
    {"window": {"pos": {"fn": "row_number", "order": [["treatment_day", "asc"]]}}},
    {"calc": {"run": ["sub", ["daynum", "treatment_day"], "pos"]}},
    {"group": ["run"], "agg": {"length": ["count"]}},
]
TOP_PLACE = [
    {"calc": {"n": ["rows", ["count"]]}},
    {"top": {"order": [["n", "desc"], ["dye_house", "asc"]], "n": 1, "skip": 0}},
    {"calc": {"cost": ["rows", ["sum", "dye_cost_cents"]]}},
]
QUIET_BATCHES = [
    {"group": ["batch_id"], "agg": {"n": ["count"], "held": ["count", "hold_instruction"]}},
    {"filter": ["and", ["ge", "n", 2], ["eq", "held", 0]]},
]
SPAN = [
    {"group": ["batch_id"], "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]}},
    {"calc": {"d": ["days", "a", "b", "gap"]}},
]
OVERRUN = [
    {"calc": {"net": ["rows", ["sum", "charge_cents"]]}},
    {"filter": ["gt", "net", "authorised_cents"]},
    {"calc": {"over": ["sub", "net", "authorised_cents"]}},
]


@pytest.mark.parametrize(
    ("plan", "figure"),
    [
        # rows outside the permitted places do not exist; a state is named by its listed name
        (one([{"filter": ["eq", "process_code", "Bleached"]}], COUNT), 3),
        # a bound is exclusive or inclusive as written
        (one([{"filter": ["gt", "dye_cost_cents", 5000]}], ["from", "s", ["sum", "fabric_metres"]]), 115),
        (one([{"filter": ["ge", "dye_cost_cents", 5000]}], ["from", "s", ["sum", "fabric_metres"]]), 155),
        # a period holds both of its ends
        (one([{"filter": ["between", "treatment_day", "2025-05-03", "2025-05-10"]}], COUNT), 3),
        # a correction is a negative row, so a sum is net
        (one([{"filter": ["eq", "dye_house", "Amber"]}], ["from", "s", ["sum", "dye_cost_cents"]]), 3750),
        # an undefined answer becomes the default
        (one([{"filter": ["eq", "dye_house", "Lichen"]}], ["from", "s", ["max", "fabric_metres"]], -1), -1),
        # negation of the marker, and a count of different values
        (one([{"filter": ["not", "hold_instruction"]}], ["from", "s", ["distinct", "batch_id"]]), 2),
        # a place without any row takes part with 0
        (
            one(
                [{"calc": {"m": ["rows", ["sum", "fabric_metres"]]}}],
                ["sub", ["from", "s", ["max", "m"]], ["from", "s", ["min", "m"]]],
                source="places",
            ),
            115,
        ),
        # a pick with a tie rule, then a measure within it
        (one(TOP_PLACE, ["from", "s", ["max", "cost"]], source="places"), 3750),
        # a condition on a group after it is made
        (one(QUIET_BATCHES, COUNT), 1),
        # a share, rounded down
        (
            one([], ["percent", ["from", "rows", ["count", WEEKEND]], ["from", "rows", ["count"]], "floor"]),
            80,
        ),
        # the longest run of consecutive days
        (one(RUNS, ["from", "s", ["max", "length"]]), 3),
        # whole days between two days
        (one(SPAN, ["from", "s", ["max", "d"]]), 2),
    ],
)
def test_a_construct_computes_what_it_says(plan: dict, figure: int) -> None:
    assert textile(plan) == figure


def test_parents_take_part_without_rows_and_outside_regions_do_not_exist() -> None:
    none_completed = [
        {"calc": {"done": ["rows", ["count", ["eq", "outcome_code", "Completed"]]]}},
        {"filter": ["eq", "done", 0]},
    ]
    assert maintenance(one(none_completed, COUNT, source="parents")) == 1
    assert maintenance(one(OVERRUN, ["from", "s", ["sum", "over"]], source="parents")) == 2000
    per_region = one(
        [{"calc": {"n": ["parents", ["count"]]}}],
        ["sub", ["from", "s", ["max", "n"]], ["from", "s", ["min", "n"]]],
        source="regions",
    )
    assert maintenance(per_region) == 2


def test_a_condition_over_the_parents_of_a_region_reads_over_those_records_each_once() -> None:
    # The rendering is what the comparison call sees: it reads "over the rows where" inside an
    # aggregate over the parents of a region as a sum over detail rows, each parent once per row.
    in_2025 = ["eq", ["year", "request_day"], 2025]
    plan = one(
        [
            {
                "calc": {
                    "total": ["parents", ["sum", "authorised_cents", in_2025]],
                    "n": ["parents", ["count", in_2025]],
                }
            }
        ],
        ["from", "s", ["max", ["add", "total", "n"]]],
        source="regions",
    )
    text = compile_plan(plan, catalog(MAINTENANCE)).text
    step = text.split("\n")[0]
    assert "over the rows" not in step and "number of rows" not in step
    assert (
        "over the work order records of this region, each once: the sum of authorised_cents over these"
        in text
    )
    assert "work order records where the year of request_day is 2025" in text
    # Basin holds work orders 1 and 3 of 2025: 9,000 and 100 cents; work order 4 is outside.
    assert maintenance(plan) == 9102


def test_the_comparison_sees_the_rendering_of_its_request_and_only_records_names_the_records() -> None:
    in_2025 = ["eq", ["year", "request_day"], 2025]
    over_parents = one(
        [{"calc": {"total": ["parents", ["sum", "authorised_cents", in_2025]]}}],
        ["from", "s", ["max", "total"]],
        source="regions",
    )
    compiled = compile_plan(over_parents, catalog(MAINTENANCE))
    assert span_draft_prompt.rendering(compiled, "records") == compiled.text
    earlier = (
        "over the work order records of this region: the sum of authorised_cents over the rows where the "
        "year of request_day is 2025"
    )
    for naming in ("days", "ends", "words", "own"):
        assert earlier in span_draft_prompt.rendering(compiled, naming), naming
    assert compiled.rows_text != compiled.text
    # A plan without an aggregate over the parents of a region reads the same under every request.
    plain = compile_plan(one(OVERRUN, ["from", "s", ["sum", "over"]], source="parents"), catalog(MAINTENANCE))
    assert plain.rows_text == plain.text
    # The request "records" drafts as "days" does, so every saved draft of "days" replays under it.
    for draft in (span_draft_prompt.draft, span_draft_prompt.second):
        assert draft("q", MAINTENANCE, naming="records") == draft("q", MAINTENANCE, naming="days")
    assert Path(Saved()).naming == "records"


def test_a_row_carries_the_day_of_its_parent_and_a_day_moves_by_whole_days() -> None:
    within_a_week = one(
        [{"filter": ["le", "operation_day", ["add", "request_day", 7]]}],
        ["from", "s", ["sum", "labour_minutes"]],
    )
    assert maintenance(within_a_week) == 45


@pytest.mark.parametrize(
    "plan",
    [
        one([{"filter": ["eq", "process_code", "Shredded"]}], COUNT),
        one([{"filter": ["eq", "dye_house", "Elsewhere"]}], COUNT),
        one([{"filter": ["eq", "colour_note", 1]}], COUNT),
        one([{"filter": ["eq", "dye_house", "Amber' OR '1'='1"]}], COUNT),
        one([{"filter": ["gt", "dye_cost_cents) OR (1", 0]}], COUNT),
        one([{"sql": "SELECT 1"}], COUNT),
        one([], ["from", "portable_51_dye_treatments", ["count"]]),
        one([], ["from", "s", ["avg", "fabric_metres"]]),
        one([], ["div", ["from", "s", ["sum", "fabric_metres"]], 3, "exact"]),
        one([{"calc": {"x": ["rows", ["count"]]}}], COUNT),
        one([], COUNT, empty="0"),
        one([], "1; DROP TABLE x"),
        {"steps": [], "answer": 1, "empty": 0, "sql": "SELECT 1"},
        [],
        "SELECT 1",
    ],
)
def test_a_plan_that_does_not_check_gives_no_statement(plan: object) -> None:
    with pytest.raises(PlanError):
        compile_plan(plan, catalog(TEXTILE))


def test_a_pick_needs_an_order_that_decides_between_any_two_rows() -> None:
    by_count = {"group": ["dye_house"], "agg": {"n": ["count"]}}
    answer = ["from", "s", ["max", "n"]]
    with pytest.raises(PlanError, match="does not decide"):
        compile_plan(one([by_count, {"top": {"order": [["n", "desc"]], "n": 1}}], answer), catalog(TEXTILE))
    decided = {"top": {"order": [["n", "desc"], ["dye_house", "asc"]], "n": 1}}
    assert textile(one([by_count, decided], answer)) == 2


def test_the_statement_names_only_the_release_and_the_rendering_says_every_step() -> None:
    plan = one([{"filter": ["and", ["not", "hold_instruction"], ["eq", "process_code", "Bleached"]]}], COUNT)
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert (
        "portable_51_dye_treatments WHERE dye_house IN ('Amber', 'Madder', 'Lichen', 'Flax')" in compiled.sql
    )
    assert "colour_note" not in compiled.sql
    assert compiled.text.splitlines() == [
        "Step s: take the dye treatment rows; then keep only the rows where "
        "(hold_instruction is false and process_code is Bleached).",
        "Answer: over the rows of step s: the number of rows. When that is undefined, the answer is 0.",
    ]
    assert compiled.features.states == {"B"} and compiled.features.flag


def test_an_aggregate_may_take_the_name_of_a_field_that_is_not_grouped_on() -> None:
    per_batch = [
        {
            "group": ["batch_id"],
            "agg": {"treatment_day": ["min", "treatment_day"], "last_day": ["max", "treatment_day"]},
        },
        {"calc": {"span": ["days", "treatment_day", "last_day", "gap"]}},
    ]
    assert textile(one(per_batch, ["from", "s", ["max", "span"]])) == 2
    renamed = one(
        [
            {"calc": {"m": ["rows", ["sum", "fabric_metres"]]}},
            {"calc": {"fabric_metres": "m"}},
        ],
        ["from", "s", ["max", "fabric_metres"]],
        source="places",
    )
    assert textile(renamed) == 115


@pytest.mark.parametrize(
    "do",
    [
        [{"group": ["batch_id"], "agg": {"batch_id": ["count"]}}],
        [{"group": ["batch_id"], "agg": {"rows": ["count"]}}],
        [{"calc": {"fabric_metres": ["add", "fabric_metres", 1]}}],
        [{"calc": {"a": 1, "a2": 2}}, {"calc": {"a": 3}}],
        [{"window": {"treatment_day": {"fn": "row_number", "order": [["treatment_id", "asc"]]}}}],
    ],
)
def test_a_name_is_never_given_to_two_columns_of_one_step(do: list) -> None:
    with pytest.raises(PlanError, match="used twice|taken"):
        compile_plan(one(do, COUNT), catalog(TEXTILE))


def test_a_step_name_holds_up_to_forty_eight_characters() -> None:
    long = "a" * 48
    plan = {"steps": [{"name": long, "from": "rows"}], "answer": ["from", long, ["count"]]}
    assert textile(plan) == 5
    plan["steps"][0]["name"] = "a" * 49
    with pytest.raises(PlanError, match="step name"):
        compile_plan(plan, catalog(TEXTILE))


def test_the_day_of_the_month_is_its_own_expression_and_a_day_number_is_no_figure() -> None:
    third = one([{"filter": ["eq", ["day", "treatment_day"], 3]}], COUNT)
    assert textile(third) == 1
    month_end = one(
        [{"filter": ["ne", ["month", "treatment_day"], ["month", ["add", "treatment_day", 22]]]}], COUNT
    )
    assert textile(month_end) == 2
    for wrong in (
        one([{"filter": ["eq", ["daynum", "treatment_day"], 3]}], COUNT),
        one([{"filter": ["in", ["daynum", "treatment_day"], [3, 4]]}], COUNT),
        one([{"filter": ["between", ["daynum", "treatment_day"], 1, 31]}], COUNT),
        one([], ["daynum", ["from", "rows", ["max", "treatment_day"]]]),
    ):
        with pytest.raises(PlanError, match="day number"):
            compile_plan(wrong, catalog(TEXTILE))
    apart = one([{"filter": ["eq", ["daynum", "treatment_day"], ["daynum", ["date", "2025-05-04"]]]}], COUNT)
    assert textile(apart) == 1


def test_calendar_days_between_two_days_of_a_row_count_both_ends_and_the_listed_weekdays() -> None:
    # Operation 1: requested Wednesday 30 April, done Friday 2 May: 3 days, 3 working days.
    # Operation 2: requested 30 April, done Thursday 8 May: 9 days, 7 working days.
    # Operation 3: requested Thursday 1 May, done Saturday 3 May: 3 days, 2 working days.
    every = [{"calc": {"n": ["calendar_days", "request_day", "operation_day"]}}]
    assert maintenance(one(every, ["from", "s", ["sum", "n"]])) == 15
    working = [{"calc": {"n": ["calendar_days", "request_day", "operation_day", [1, 2, 3, 4, 5]]}}]
    assert maintenance(one(working, ["from", "s", ["sum", "n"]])) == 12
    weekend = [{"calc": {"n": ["calendar_days", "request_day", "operation_day", [6, 7]]}}]
    assert maintenance(one(weekend, ["from", "s", ["sum", "n"]])) == 3
    backwards = [{"calc": {"n": ["calendar_days", "operation_day", "request_day", [1, 2, 3, 4, 5]]}}]
    assert maintenance(one(backwards, ["from", "s", ["sum", "n"]])) == 0
    from_a_written_day = [{"calc": {"n": ["calendar_days", "2025-05-01", "operation_day"]}}]
    assert maintenance(one(from_a_written_day, ["from", "s", ["sum", "n"]])) == 2 + 8 + 3
    written = ["calendar_days", "2025-04-01", "2025-04-30", [1, 2, 3, 4, 5]]
    assert textile(one([], ["sub", written, ["from", "rows", ["count"]]])) == 22 - 5


@pytest.mark.parametrize(
    ("first", "last"),
    [("2025-05-02", "2025-05-02"), ("2025-05-03", "2025-05-04"), ("2024-12-25", "2025-03-09")],
)
def test_calendar_days_of_columns_agree_with_calendar_days_of_written_days(first: str, last: str) -> None:
    for days in ([1, 2, 3, 4, 5], [6, 7], [3], [1, 2, 3, 4, 5, 6, 7]):
        written = one([], ["add", ["calendar_days", first, last, days], ["from", "rows", ["count"]]])
        per_row = one(
            [
                {"calc": {"a": ["date", first], "b": ["date", last]}},
                {"calc": {"n": ["calendar_days", "a", "b", days]}},
            ],
            ["add", ["from", "s", ["max", "n"]], ["from", "rows", ["count"]]],
        )
        assert textile(written) == textile(per_row)


def test_the_last_line_reads_one_figure_through_one_aggregate() -> None:
    counted = compile_plan(one([{"filter": ["eq", "process_code", "Bleached"]}], COUNT), catalog(TEXTILE))
    assert counted.sql.endswith("SELECT COALESCE(COUNT(*), 0) AS answer FROM s_s AS x")
    share = one([], ["percent", ["from", "rows", ["count", WEEKEND]], ["from", "rows", ["count"]], "floor"])
    assert " AS answer FROM src_rows AS x" in compile_plan(share, catalog(TEXTILE)).sql
    spread = one(
        [{"calc": {"m": ["rows", ["sum", "fabric_metres"]]}}],
        ["sub", ["from", "s", ["max", "m"]], ["from", "s", ["min", "m"]]],
        source="places",
    )
    assert compile_plan(spread, catalog(TEXTILE)).sql.endswith(
        "SELECT COALESCE(SUM(a.c_answer), 0) AS answer FROM s_answer AS a"
    )
    two = {
        "steps": [{"name": "s", "from": "rows"}],
        "answer": ["sub", ["from", "s", ["count"]], ["from", "rows", ["count", "hold_instruction"]]],
    }
    assert compile_plan(two, catalog(TEXTILE)).sql.endswith("FROM s_answer AS a")
    assert textile(two) == 4
