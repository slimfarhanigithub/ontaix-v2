"""Two rules of the request "safe": no second look at a plan that averages or counts across groups
whose groups depend on the reading, and no rounding of a value that can be below 0 where the
question does not say how such a value is rounded.

The second look recovers right plans the comparison refused by misreading them. A plan that
averages or counts across groups (the networks that logged a check, every listed network) gives
another figure in each reading of which groups take part, and a first refusal may name just that:
the second look does not overturn it. A value below 0 has two defensible roundings for "rounded
down" (towards the lower number, or towards zero) and for "halves rounded up" (-2.5 to -2 or to
-3): the plan language takes one, so the figure is shown only where the question says which.
Every figure is computed by SQLite from the rows of `test_span_draft_plan`:

    row  batch  day         process  place   metres  cents
    1    1      2025-05-02  B        Amber   40      5000
    2    1      2025-05-03  B        Amber   10      -1250
    3    1      2025-05-04  X        Madder  25      7200
    4    2      2025-05-10  B        Madder  90      26000
    5    2      2025-05-11  R        Flax    12      0
"""

from __future__ import annotations

import json

from tests.span_draft_sets import RELEASES as SETS_RELEASES
from tests.test_span_draft_plan import TEXTILE, TREATMENTS, one
from trial import span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import UNSAID, uncovered
from trial.span_draft_path import CHOSEN, Path
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import execute

DIFFERS = '{"same": false, "difference": "it averages over houses without a Bleached treatment"}'
SAME = '{"same": true}'
PER_HOUSE = {"group": ["dye_house"], "agg": {"n": ["count", ["eq", "process_code", "Bleached"]]}}
AVERAGE = one([PER_HOUSE], ["round", ["from", "s", ["avg", "n"]], "floor"])
QUESTION = "On average, how many Bleached treatments did a dye house record, rounded down?"


def features(plan: dict):
    return compile_plan(plan, catalog(TEXTILE)).features


def test_an_average_or_a_count_across_groups_is_noted_where_the_groups_depend_on_the_reading() -> None:
    # Amber 2, Madder 1, Flax 0 over the houses with a row: 1 on average.
    assert execute(compile_plan(AVERAGE, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None) == 1
    assert features(AVERAGE).spread
    assert features(one([PER_HOUSE], ["from", "s", ["count", ["ge", "n", 0]]])).spread
    # A sum across groups is the same in both readings: a group without a record adds 0.
    assert not features(one([PER_HOUSE], ["from", "s", ["sum", "n"]])).spread
    # Kept by a test that 0 fails, the groups are the same in both readings.
    kept = one(
        [PER_HOUSE, {"filter": ["gt", "n", 0]}],
        ["round", ["from", "s", ["avg", "n"]], "floor"],
    )
    assert not features(kept).spread
    # An average over rows is no average across groups.
    assert not features(one([], ["round", ["from", "rows", ["avg", "fabric_metres"]], "floor"])).spread


class Calls:
    """A model whose first comparison names a difference and whose second look says the same."""

    def __init__(self, plan: dict):
        self.plan = json.dumps({"plan": plan})
        self.bodies: list[dict] = []

    def __call__(self, body: dict) -> dict:
        self.bodies.append(body)
        if body["max_completion_tokens"] != span_draft_prompt.SAME_TOKENS:
            return payload(self.plan)
        return payload(DIFFERS if len(body["messages"]) == 2 else SAME)


def test_under_safe_a_refusal_of_an_average_across_groups_gets_no_second_look() -> None:
    model = Calls(AVERAGE)
    found = Path(model, CHOSEN, naming="safe").outcome(QUESTION, payload(model.plan), TEXTILE)
    assert (
        found.kind == "refused"
        and found.reasons[-1] == "same: it averages over houses without a Bleached treatment"
    )
    # The question does not say which houses take part either: the rule `spread` refuses it.
    assert found.reasons[0].startswith("spread: ") and UNSAID in found.reasons[0]
    assert len(model.bodies) == 1
    # Under "near" the second look takes it.
    earlier = Calls(AVERAGE)
    assert (
        Path(earlier, CHOSEN, naming="near").outcome(QUESTION, payload(earlier.plan), TEXTILE).kind == "sql"
    )
    # A plan without such an average still has its second look.
    rows_only = one([], ["from", "rows", ["count"]])
    plain = Calls(rows_only)
    question = "How many treatments are there?"
    assert Path(plain, CHOSEN, naming="safe").outcome(question, payload(plain.plan), TEXTILE).kind == "sql"
    assert len(plain.bodies) == 2


def test_an_average_across_groups_stands_only_where_the_question_says_which_groups_take_part() -> None:
    compiled = compile_plan(AVERAGE, catalog(TEXTILE))
    assert [(shape, over) for shape, over, _ in compiled.features.spread] == [("mixed", "place")]
    matched = compile_plan(
        one(
            [
                {"filter": ["eq", "process_code", "Bleached"]},
                {"group": ["dye_house"], "agg": {"n": ["count"]}},
            ],
            ["round", ["from", "s", ["avg", "n"]], "floor"],
        ),
        catalog(TEXTILE),
    )
    assert [(shape, over) for shape, over, _ in matched.features.spread] == [("matched", "place")]
    said = (
        "On average, how many Bleached treatments did a dye house record, among the houses with at least one?"
    )
    assert not [w for w in uncovered(said, TEXTILE, matched.features) if w.startswith("spread:")]
    (silent,) = [w for w in uncovered(QUESTION, TEXTILE, matched.features) if w.startswith("spread:")]
    assert UNSAID in silent
    # Neither reading takes houses with a row and no Bleached one at 0 and the others not at all.
    assert [w for w in uncovered(said, TEXTILE, compiled.features) if w.startswith("spread:")]
    # A count of the houses with more than one is the same in both readings.
    counted = compile_plan(one([PER_HOUSE], ["from", "s", ["count", ["gt", "n", 1]]]), catalog(TEXTILE))
    assert not counted.features.spread


def test_a_rounding_of_a_value_that_can_be_below_0_is_noted() -> None:
    signed = one([], ["round", ["from", "rows", ["avg", "dye_cost_cents"]], "floor"])
    assert features(signed).rounded
    shared = one(
        [], ["percent", ["from", "rows", ["sum", "dye_cost_cents"]], ["from", "rows", ["count"]], "nearest"]
    )
    assert features(shared).rounded
    # A count, an average of counts, a share of two counts and an exact comparison are never rounded below 0.
    assert not features(AVERAGE).rounded
    counts = one(
        [],
        [
            "percent",
            ["from", "rows", ["count", ["eq", "process_code", "Bleached"]]],
            ["from", "rows", ["count"]],
            "nearest",
        ],
    )
    assert not features(counts).rounded
    spans = one(
        [
            {"group": ["batch_id"], "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]}},
            {"calc": {"d": ["days", "a", "b", "gap"]}},
        ],
        ["round", ["from", "s", ["avg", "d"]], "nearest"],
    )
    assert not features(spans).rounded
    # The average cost is (5000 - 1250 + 7200 + 26000 + 0) / 5 = 7390: rounded either way the same here.
    assert execute(compile_plan(signed, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None) == 7390


def test_a_rounding_below_0_stands_only_where_the_question_says_how() -> None:
    signed = compile_plan(
        one([], ["round", ["from", "rows", ["avg", "dye_cost_cents"]], "floor"]), catalog(TEXTILE)
    )
    for silent in (
        "What is the average dye cost per treatment, rounded down?",
        "What is the average dye cost, halves rounded up? Negative costs count as written.",
    ):
        (found,) = [w for w in uncovered(silent, TEXTILE, signed.features) if w.startswith("negative:")]
        assert UNSAID in found, silent
    for said in (
        "What is the average dye cost, rounded down, towards the lower number when it is negative?",
        "What is the average dye cost, rounded towards zero?",
        "What is the average dye cost? A negative average is rounded down to the lower whole number.",
    ):
        assert not [w for w in uncovered(said, TEXTILE, signed.features) if w.startswith("negative:")], said


def test_under_safe_the_rounding_rule_refuses_without_a_repair_turn() -> None:
    plan = one([], ["round", ["from", "rows", ["avg", "dye_cost_cents"]], "floor"])
    model = Calls(plan)
    question = "What is the average dye cost per treatment, rounded down?"
    found = Path(model, CHOSEN, repair=True, naming="safe").outcome(question, payload(model.plan), TEXTILE)
    assert found.kind == "refused" and any(r.startswith("negative:") for r in found.reasons)
    assert not [
        b
        for b in model.bodies
        if len(b["messages"]) > 2 and b["max_completion_tokens"] != span_draft_prompt.SAME_TOKENS
    ]
    assert (
        Path(Calls(plan), CHOSEN, repair=True, naming="near")
        .outcome(question, payload(model.plan), TEXTILE)
        .kind
        == "sql"
    )


def test_the_request_safe_drafts_and_compares_as_near() -> None:
    for question in ("How many treatments are there?", "How many came 1 to 3 days after a Bleached one?"):
        assert span_draft_prompt.draft(question, TEXTILE, naming="safe") == span_draft_prompt.draft(
            question, TEXTILE, naming="near"
        )
    compiled = compile_plan(AVERAGE, catalog(TEXTILE))
    assert span_draft_prompt.rendering(compiled, "safe") == span_draft_prompt.rendering(compiled, "near")
    assert Path(Calls(AVERAGE)).naming == "algebra"
    assert (
        "negative" in Path(Calls(AVERAGE), CHOSEN, naming="periods").cover and "negative" not in CHOSEN.cover
    )


def test_a_gap_from_the_day_before_and_a_written_negative_example_are_read() -> None:
    days = {"group": ["treatment_day"], "agg": {"k": ["count"]}}
    before = {"window": {"p": {"fn": "lag", "of": "treatment_day", "order": [["treatment_day", "asc"]]}}}
    gap = {"calc": {"g": ["days", "p", "treatment_day", "gap"]}}
    plan = one([days, before, gap], ["round", ["from", "s", ["avg", "g", ["not", ["null", "p"]]]], "floor"])
    # Two May 2025 runs of days: 2, 3, 4, 10, 11 give gaps 1, 1, 6, 1, an average of 2.
    assert execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None) == 2
    assert not features(plan).rounded
    reverse = {"window": {"p": {"fn": "lag", "of": "treatment_day", "order": [["treatment_day", "desc"]]}}}
    assert features(one([days, reverse, gap], ["round", ["from", "s", ["avg", "g"]], "floor"])).rounded
    signed = compile_plan(
        one([], ["round", ["from", "rows", ["avg", "dye_cost_cents"]], "floor"]), catalog(TEXTILE)
    )
    example = "What is the average dye cost, rounded down (so 7.5 is 7 and -7.5 is -8)?"
    assert not [w for w in uncovered(example, TEXTILE, signed.features) if w.startswith("negative:")]
    dated = "What is the average dye cost from 2025-01-01, rounded down?"
    assert [w for w in uncovered(dated, TEXTILE, signed.features) if w.startswith("negative:")]


def test_a_truncation_or_a_cut_towards_zero_says_how_a_value_below_0_is_rounded() -> None:
    signed = compile_plan(
        one([], ["round", ["from", "rows", ["avg", "dye_cost_cents"]], "floor"]), catalog(TEXTILE)
    )
    for said in (
        "What is the average dye cost, keeping the whole cents and truncating toward zero?",
        "What is the average dye cost, truncated (so 250.7 becomes 250 and -250.7 becomes -250)?",
        "What is the average dye cost, cut towards zero?",
    ):
        assert not [w for w in uncovered(said, TEXTILE, signed.features) if w.startswith("negative:")], said
    for silent in (
        "What is the average dye cost? Keep the whole cents.",
        "What is the average dye cost, truncated to whole cents?",
        "What is the average dye cost? Cut the list to the Bleached treatments.",
        "What is the average dye cost of the treatments before the cutoff day minus 3 days?",
        "What is the average dye cost? The cutoff is -3 days from the last treatment.",
        "What is the average dye cost per cutting board, with credits minus their fee?",
        "What is the average dye cost per cutting board, -3 for each credit?",
    ):
        (found,) = [w for w in uncovered(silent, TEXTILE, signed.features) if w.startswith("negative:")]
        assert UNSAID in found, silent


def test_an_average_of_listed_groups_as_a_sum_over_a_count_is_an_average_across_groups() -> None:
    # A draft of set G6 averaged the wings as the sum of their counts over the number of wings: the
    # number of listed wings is the divisor, every wing at 0 included.
    counts = {"calc": {"n": ["rows", ["count", ["eq", "process_code", "Bleached"]]]}}
    plan = one(
        [counts], ["div", ["from", "s", ["sum", "n"]], ["from", "s", ["count"]], "floor"], source="places"
    )
    # Amber 2, Madder 1, Lichen 0, Flax 0 Bleached treatments over four houses: 0.75, rounded down.
    assert execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, TREATMENTS, None) == 0
    assert [(shape, over) for shape, over, _ in features(plan).spread] == [("every", "place")]
    silent = "What is the average number of Bleached treatments per dye house, rounded down?"
    assert [
        w
        for w in uncovered(silent, TEXTILE, compile_plan(plan, catalog(TEXTILE)).features)
        if w.startswith("spread:")
    ]
    # The listed houses counted with no value per house are a number the readings share.
    assert not features(one([], ["from", "places", ["count"]])).spread


def test_a_count_of_listed_records_with_a_value_per_region_is_no_count_across_groups() -> None:
    # A draft of set G2: the contracts of the chosen region above the average of their region,
    # counted each once. The value is per region and the count is of contracts: no number of
    # groups is in it.
    chosen = {"filter": ["eq", ["year", "start_day"], 2024]}
    by_region = {"group": ["sales_region"], "agg": {"total_fee": ["sum", "annual_fee_cents"]}}
    top = {"top": {"order": [["total_fee", "desc"], ["sales_region", "asc"]], "n": 1, "skip": 0}}
    average = {"window": {"region_average": {"fn": "avg", "of": "annual_fee_cents", "per": ["sales_region"]}}}
    plan = {
        "steps": [
            {"name": "fees", "from": "parents", "do": [chosen, by_region, top]},
            {
                "name": "chosen",
                "from": "parents",
                "do": [
                    {"filter": ["exists", "fees", ["sales_region"]]},
                    average,
                    {"filter": ["gt", "annual_fee_cents", "region_average"]},
                ],
            },
        ],
        "answer": ["from", "chosen", ["count"]],
        "empty": 0,
    }
    service = SETS_RELEASES["service"]
    assert not compile_plan(plan, catalog(service)).features.spread


def test_groups_kept_by_a_threshold_the_question_writes_are_the_same_in_both_readings() -> None:
    # Two right plans of the developer sets keep the batches with at least 2, or at least 4,
    # treatments, as their questions say; a batch without a treatment fails the test in both
    # readings.
    for bound in (2, 4):
        totals = {"group": ["batch_id"], "agg": {"n": ["count"], "m": ["sum", "fabric_metres"]}}
        plan = one([totals, {"filter": ["ge", "n", bound]}], ["from", "s", ["max", "m"]])
        compiled = compile_plan(plan, catalog(TEXTILE))
        assert not compiled.features.picks and not compiled.features.spread, bound


def test_a_count_of_listed_records_by_a_value_of_each_is_no_count_across_groups() -> None:
    # A right plan of the twelfth bank: per region, the leases without any call, from a value per
    # lease over every listed lease. The records counted are the listed records themselves, each
    # once, as the question asks: no number of groups is in it.
    per_contract = {"calc": {"visits": ["rows", ["count"]], "depots": ["rows", ["distinct", "depot"]]}}
    by_region = {
        "group": ["sales_region"],
        "agg": {"all_depots": ["count", ["eq", "depots", 3]], "none": ["count", ["eq", "visits", 0]]},
    }
    plan = {
        "steps": [
            {"name": "per_contract", "from": "parents", "do": [per_contract]},
            {"name": "by_region", "from": "per_contract", "do": [by_region]},
            {
                "name": "counted",
                "from": "regions",
                "do": [
                    {"join": {"step": "by_region", "on": ["sales_region"]}},
                    {"calc": {"a": ["coalesce", "all_depots", 0], "b": ["coalesce", "none", 0]}},
                ],
            },
        ],
        "answer": ["from", "counted", ["count", ["gt", "a", "b"]]],
        "empty": 0,
    }
    assert not compile_plan(plan, catalog(SETS_RELEASES["service"])).features.spread
