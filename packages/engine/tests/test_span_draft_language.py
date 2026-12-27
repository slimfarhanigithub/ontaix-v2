"""The plan language on days, windows and the shapes a rule of the platform refuses.

Every figure is computed by SQLite from the rows of `test_span_draft_plan` and was worked out by
hand from them first. The permitted textile rows, in the order of their day and identifier:

    row  batch  day         weekday   process  place   metres  cents  marker
    1    1      2025-05-02  Friday    B        Amber   40      5000   no
    2    1      2025-05-03  Saturday  B        Amber   10      -1250  yes
    3    1      2025-05-04  Sunday    X        Madder  25      7200   no
    4    2      2025-05-10  Saturday  B        Madder  90      26000  no
    5    2      2025-05-11  Sunday    R        Flax    12      0      no
"""

from __future__ import annotations

import pytest

from tests.test_span_draft_plan import COUNT, MAINTENANCE, OPERATIONS, ORDERS, TEXTILE, TREATMENTS, one
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import uncovered
from trial.span_draft_path import ONE_CALL, covered, findings
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import execute

BY_DAY = [["treatment_day", "asc"], ["treatment_id", "asc"]]
PER_BATCH = {"group": ["batch_id"], "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]}}


def textile(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None)


def maintenance(plan: dict) -> int:
    return execute(compile_plan(plan, catalog(MAINTENANCE)).sql, MAINTENANCE, OPERATIONS, ORDERS)


def window(spec: dict, answer: object, more: tuple = ()) -> dict:
    return one([{"window": {"w": spec}}, *more], answer)


def refusal(plan: object, release=TEXTILE) -> str:
    with pytest.raises(PlanError) as error:
        compile_plan(plan, catalog(release))
    return str(error.value)


def held(question: str, plan: dict, rule: str, release=TEXTILE) -> list[str]:
    compiled = compile_plan(plan, catalog(release))
    return [w for w in findings(question, release, compiled) if w.startswith(rule + ":")]


def test_a_number_of_days_says_how_its_end_days_count() -> None:
    def span(ends: str) -> dict:
        return one([PER_BATCH, {"calc": {"d": ["days", "a", "b", ends]}}], ["from", "s", ["sum", "d"]])

    # Batch 1 runs from 2 to 4 May and batch 2 from 10 to 11 May: gaps of 2 and 1, and 3 and 2
    # days when both end days count.
    assert textile(span("gap")) == 3
    assert textile(span("both")) == 5
    gap, both = compile_plan(span("gap"), catalog(TEXTILE)), compile_plan(span("both"), catalog(TEXTILE))
    assert gap.features.ends == {"gap"} and both.features.ends == {"both"}
    assert "the same day is 0, the next day 1" in gap.text
    assert "both included" in both.text
    for bad in (["days", "a", "b"], ["days", "a", "b", "inclusive"], ["days", "a", "b", 1]):
        plan = one([PER_BATCH, {"calc": {"d": bad}}], ["from", "s", ["sum", "d"]])
        assert '["days", d1, d2, "gap"]' in refusal(plan)
    # The days of a written period are counted when the plan is compiled.
    written = {"steps": [], "answer": ["days", "2025-05-02", "2025-05-11", "both"], "empty": 0}
    assert textile(written) == 10
    assert compile_plan(written, catalog(TEXTILE)).features.ends == {"period"}


def test_one_is_never_added_to_a_gap() -> None:
    for d in (
        ["add", ["days", "a", "b", "gap"], 1],
        ["add", 1, ["days", "a", "b", "gap"]],
        ["sub", ["days", "a", "b", "gap"], -1],
    ):
        plan = one([PER_BATCH, {"calc": {"d": d}}], ["from", "s", ["sum", "d"]])
        assert '"both"' in refusal(plan)
    # Also where the gap has a name of its own, and where it went through an aggregate.
    named = one(
        [PER_BATCH, {"calc": {"g": ["days", "a", "b", "gap"]}}, {"calc": {"d": ["add", "g", 1]}}],
        ["from", "s", ["sum", "d"]],
    )
    assert '"both"' in refusal(named)
    summed = one(
        [PER_BATCH, {"calc": {"g": ["days", "a", "b", "gap"]}}], ["add", ["from", "s", ["max", "g"]], 1]
    )
    assert '"both"' in refusal(summed)
    # One less than a gap is the days strictly between, and any other number may be added.
    between = one(
        [PER_BATCH, {"calc": {"d": ["sub", ["days", "a", "b", "gap"], 1]}}], ["from", "s", ["sum", "d"]]
    )
    assert textile(between) == 1
    later = one(
        [PER_BATCH, {"calc": {"d": ["add", ["days", "a", "b", "gap"], 7]}}], ["from", "s", ["sum", "d"]]
    )
    assert textile(later) == 17


def test_the_rule_on_end_days_follows_the_words_of_the_question() -> None:
    def plan(ends: str) -> dict:
        return one([PER_BATCH, {"calc": {"d": ["days", "a", "b", ends]}}], ["from", "s", ["max", "d"]])

    undecided = "What is the longest number of days from the first to the last treatment of a batch?"
    said = "What is the longest span of a batch, counting both the first and the last day?"
    assert held(undecided, plan("gap"), "ends") == []
    assert len(held(undecided, plan("both"), "ends")) == 1
    assert held(said, plan("both"), "ends") == []
    assert held(said, plan("gap"), "ends") == [
        "ends: the question says that both end days count and the plan takes only gaps"
    ]
    assert "ends" in ONE_CALL.cover
    assert covered(undecided, TEXTILE, compile_plan(plan("both"), catalog(TEXTILE)), ONE_CALL.cover)


@pytest.mark.parametrize(
    ("spec", "answer", "figure"),
    [
        # every row holds the metres of the first row of its batch, 40 three times and 90 twice,
        # or of the last, 25 three times and 12 twice
        ({"fn": "first", "of": "fabric_metres", "per": ["batch_id"], "order": BY_DAY}, ["sum", "w"], 300),
        ({"fn": "last", "of": "fabric_metres", "per": ["batch_id"], "order": BY_DAY}, ["sum", "w"], 99),
        # the row two places before: rows 3, 4 and 5 see 40, 10 and 25
        ({"fn": "lag", "of": "fabric_metres", "offset": 2, "order": BY_DAY}, ["sum", "w"], 75),
        ({"fn": "lead", "of": "fabric_metres", "offset": 4, "order": BY_DAY}, ["sum", "w"], 12),
        # this row and the two before it: 40, 50, 75, 125, 127
        ({"fn": "sum", "of": "fabric_metres", "order": BY_DAY, "frame": 3}, ["max", "w"], 127),
        ({"fn": "sum", "of": "fabric_metres", "order": BY_DAY, "frame": 3}, ["sum", "w"], 417),
        # the rows before this one, without it: nothing, 40, 40, 40, 90
        ({"fn": "max", "of": "fabric_metres", "order": BY_DAY, "frame": "before"}, ["sum", "w"], 210),
        ({"fn": "count", "order": BY_DAY, "frame": "before"}, ["sum", "w"], 10),
        # a running total: 40, 50, 75, 165, 177
        ({"fn": "sum", "of": "fabric_metres", "order": BY_DAY}, ["count", ["ge", "w", 75]], 3),
    ],
)
def test_a_window_reads_other_rows_as_it_says(spec: dict, answer: list, figure: int) -> None:
    assert textile(window(spec, ["from", "s", answer])) == figure


def test_an_average_in_a_window_is_a_decimal_and_a_later_entry_reads_an_earlier_one() -> None:
    # The average of the rows before: -, 40, 25, 25, 41.25; rows above it: 3 and 4.
    spec = {"fn": "avg", "of": "fabric_metres", "order": BY_DAY, "frame": "before"}
    assert textile(window(spec, ["from", "s", ["count", ["gt", "fabric_metres", "w"]]])) == 1
    chained = one(
        [
            {
                "window": {
                    "before": {"fn": "lag", "of": "fabric_metres", "order": BY_DAY},
                    "twice": {"fn": "lag", "of": "before", "order": BY_DAY},
                }
            }
        ],
        ["from", "s", ["sum", "twice"]],
    )
    assert textile(chained) == 75


@pytest.mark.parametrize(
    ("spec", "words"),
    [
        ({"fn": "first", "of": "fabric_metres", "order": BY_DAY}, 'name the group in "per"'),
        ({"fn": "last", "of": "fabric_metres", "order": BY_DAY}, 'name the group in "per"'),
        ({"fn": "lag", "of": "fabric_metres", "order": BY_DAY, "offset": 0}, "offset"),
        ({"fn": "lag", "of": "fabric_metres", "order": BY_DAY, "rows": 2}, "found"),
        ({"fn": "sum", "of": "fabric_metres", "order": BY_DAY, "frame": 0}, "frame"),
        ({"fn": "sum", "of": "fabric_metres", "frame": 3}, "frame"),
        ({"fn": "rank", "order": BY_DAY}, "a rank orders by the ranked value only"),
        ({"fn": "median", "of": "fabric_metres", "order": BY_DAY}, "window"),
    ],
)
def test_a_window_the_language_does_not_have_is_refused_with_what_it_takes(spec: dict, words: str) -> None:
    assert words in refusal(window(spec, COUNT))


@pytest.mark.parametrize(
    ("plan", "words"),
    [
        (one([{"filter": ["eq", "batch_id", "batch_id"]}], COUNT), "itself"),
        (one([{"group": []}], COUNT), "group"),
        (
            {
                "steps": [{"name": "s", "from": "rows", "do": [{"name": "t", "from": "rows", "do": []}]}],
                "answer": 1,
            },
            "step",
        ),
    ],
)
def test_a_plan_that_says_nothing_is_refused(plan: dict, words: str) -> None:
    assert words in refusal(plan)


def test_written_numbers_are_worked_out_when_the_plan_is_compiled() -> None:
    plan = {"steps": [], "answer": ["add", ["mul", 100000, 100000], ["from", "rows", ["count"]]], "empty": 0}
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert "10000000000" in compiled.sql and "100000 * 100000" not in compiled.sql
    assert textile(plan) == 10000000005


def test_an_if_on_an_undefined_value_that_decides_the_answer_on_no_rows_is_found() -> None:
    # With no row the largest value is undefined, the test is neither true nor false, and the
    # plan answers 3.
    plan = {
        "steps": [],
        "answer": ["if", ["gt", ["from", "rows", ["max", "fabric_metres"]], 50], 1, 3],
        "empty": 0,
    }
    question = "Answer 1 if any treatment used more than 50 metres and 3 otherwise."
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert execute(compiled.sql, TEXTILE, [], None) == 3 and execute(compiled.strict, TEXTILE, [], None) == 0
    assert (
        execute(compiled.sql, TEXTILE, TREATMENTS, None)
        == execute(compiled.strict, TEXTILE, TREATMENTS, None)
        == 1
    )
    assert len(held(question, plan, "nothing")) == 1
    counted = {"steps": [], "answer": ["if", ["gt", ["from", "rows", ["count"]], 50], 1, 3], "empty": 0}
    assert held(question, counted, "nothing") == []
    assert "nothing" in ONE_CALL.cover


def test_a_smallest_value_over_the_places_that_occur_leaves_out_a_place_with_nothing() -> None:
    question = "What is the smallest total of metres of a dye house?"
    occurring = one(
        [{"group": ["dye_house"], "agg": {"m": ["sum", "fabric_metres"]}}], ["from", "s", ["min", "m"]]
    )
    listed = one(
        [{"calc": {"m": ["rows", ["sum", "fabric_metres"]]}}], ["from", "s", ["min", "m"]], source="places"
    )
    # Lichen has no row: 12 among the places that occur, 0 among the listed places.
    assert textile(occurring) == 12 and textile(listed) == 0
    assert len(held(question, occurring, "left_out")) == 1
    assert held(question, listed, "left_out") == []
    largest = one(
        [{"group": ["dye_house"], "agg": {"m": ["sum", "fabric_metres"]}}], ["from", "s", ["max", "m"]]
    )
    assert held(question, largest, "left_out") == []


def test_a_count_of_things_once_per_place_is_found_unless_the_question_asks_for_it() -> None:
    plan = one([{"group": ["batch_id", "dye_house"], "agg": {"n": ["count"]}}], COUNT)
    # Batch 1 has rows at Amber and Madder, batch 2 at Madder and Flax.
    assert textile(plan) == 4
    assert len(held("How many batches had a treatment?", plan, "pairs")) == 1
    assert held("How many combinations of batch and dye house had a treatment?", plan, "pairs") == []
    assert (
        held("How many batches had a treatment?", one([{"group": ["batch_id"], "agg": {}}], COUNT), "pairs")
        == []
    )


def test_a_value_of_the_record_summed_over_its_rows_is_found() -> None:
    question = "What is the total authorised amount of all work orders?"
    over_rows = {"steps": [], "answer": ["from", "rows", ["sum", "authorised_cents"]], "empty": 0}
    over_records = {"steps": [], "answer": ["from", "parents", ["sum", "authorised_cents"]], "empty": 0}
    # Work order 1 has two operations: 9000 twice and 100, against 9000, 100 and 100.
    assert maintenance(over_rows) == 18100 and maintenance(over_records) == 9200
    assert len(held(question, over_rows, "repeated", MAINTENANCE)) == 1
    assert held(question, over_records, "repeated", MAINTENANCE) == []
    once = one(
        [{"group": ["work_order_id", "authorised_cents"], "agg": {}}],
        ["from", "s", ["sum", "authorised_cents"]],
    )
    assert maintenance(once) == 9100
    assert held(question, once, "repeated", MAINTENANCE) == []
    largest = {"steps": [], "answer": ["from", "rows", ["max", "authorised_cents"]], "empty": 0}
    tested = {
        "steps": [],
        "answer": ["from", "rows", ["sum", "charge_cents", ["gt", "authorised_cents", 500]]],
        "empty": 0,
    }
    for plan in (largest, tested):
        assert held(question, plan, "repeated", MAINTENANCE) == []
    assert "repeated" in ONE_CALL.cover


def test_a_count_over_a_step_that_keeps_one_row_is_found() -> None:
    question = "For how many batches was the latest treatment Bleached?"
    top = {"top": {"order": [["treatment_day", "desc"], ["treatment_id", "desc"]], "n": 1}}
    plan = one([top], ["from", "s", ["count", ["eq", "process_code", "Bleached"]]])
    assert textile(plan) == 0
    assert len(held(question, plan, "one_row")) == 1
    read = one([top], ["from", "s", ["max", "fabric_metres"]])
    assert textile(read) == 12 and held(question, read, "one_row") == []
    three = one([{"top": {"order": BY_DAY, "n": 3}}], COUNT)
    assert held(question, three, "one_row") == []
    assert "one_row" in ONE_CALL.cover


def test_a_value_of_a_grouped_step_reaches_the_listed_places_without_a_join() -> None:
    plan = {
        "steps": [
            {
                "name": "g",
                "from": "rows",
                "do": [{"group": ["dye_house"], "agg": {"m": ["sum", "fabric_metres"]}}],
            },
            {"name": "s", "from": "places", "do": [{"join": {"step": "g", "on": ["dye_house"]}}]},
        ],
        "answer": ["sub", ["from", "s", ["count"]], ["from", "s", ["count", ["null", "m"]]]],
        "empty": 0,
    }
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert " JOIN " not in compiled.sql
    # Four listed places, three with rows; the metres of each reach its row: 50 + 115 + 12.
    assert textile(plan) == 3
    assert textile({**plan, "answer": ["from", "s", ["sum", "m"]]}) == 177
    rows = {
        "steps": [
            {
                "name": "g",
                "from": "rows",
                "do": [{"group": ["dye_house"], "agg": {"m": ["sum", "fabric_metres"]}}],
            },
            {"name": "s", "from": "rows", "do": [{"join": {"step": "g", "on": ["dye_house"]}}]},
        ],
        "answer": ["from", "s", ["sum", "m"]],
        "empty": 0,
    }
    assert " JOIN " in compile_plan(rows, catalog(TEXTILE)).sql
    assert textile(rows) == 50 * 2 + 115 * 2 + 12


def test_every_rule_of_the_one_call_path_is_a_rule_the_platform_knows() -> None:
    plan = one([], COUNT)
    compiled = compile_plan(plan, catalog(TEXTILE))
    assert uncovered("How many treatments are there?", TEXTILE, compiled.features) == ()
    assert findings("How many treatments are there?", TEXTILE, compiled) == ()
