"""Stage graph readings over the synthetic release bindings. No model, database or holdout text.

Every question is invented for QA. Each expected plan is written from the
wording, then must be the exact typed plan the stage graph lowers, compile
with the released compiler, pass the shared screen and the shared admission.
"""

import pytest

from trial import stage_compiler
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact

TINTED = ["eq", "status", ["state", "T"]]
RINSED = ["eq", "status", ["state", "R"]]
LICHEN = ["eq", "area", ["place", "Lichen"]]
CANCELLED = ["eq", "status", ["state", "K"]]
COMPLETED = ["eq", "status", ["state", "C"]]
BASIN = ["eq", "region", ["zone", "Basin"]]
DRIFT = ["eq", "status", ["state", "D"]]
PULLEY = ["eq", "area", ["place", "Pulley"]]
COMPARE = "how many fabric batches had more Tinted treatments than Rinsed treatments?"
QUALIFIERS = (
    "For this quarter, ",
    "During this week, ",
    "For our priority customers, ",
    "For my department only, ",
    "In our factories with ISO certification, ",
)
NEGATIVE_VALUE = (
    "How many fabric batches had a treatment with a negative value and more than 10 fabric metres?"
)


def _plans(question, d):
    return [found["typed"] for found in stage_compiler.readings(question, binding(d))]


def _admitted(question, d, plan):
    r = binding(d)
    assert prepare(plan, r).explanation
    sql = widened(plan, r)
    assert screen(sql, r) is None
    wire = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    decision = assess(dict(arm="native", question=question, skip=None), wire, None, r)
    assert decision.kind == "sql" and decision.sql == sql


def test_scoped_parents_count_even_without_visible_children():
    q = "How many work orders in Basin, including those with no operations, had no Cancelled operation?"
    plan = dict(
        grain="parent",
        rollup={"v0": ["count_if", CANCELLED]},
        steps=[["filter", ["and", BASIN, ["eq", "v0", 0]]]],
        result=["count"],
    )
    assert _plans(q, 52) == [plan]
    _admitted(q, 52, plan)


def test_parent_measure_is_counted_once_per_qualifying_parent():
    q = "What is the total authorised amount of work orders that had at least one Cancelled operation?"
    plan = dict(
        grain="parent",
        rollup={"v0": ["count_if", CANCELLED]},
        steps=[["filter", ["ge", "v0", 1]]],
        result=["sum", "budget"],
    )
    assert _plans(q, 52) == [plan]
    _admitted(q, 52, plan)


def test_collective_qualification_and_a_separate_reported_condition():
    q = (
        "For fabric batches whose Tinted treatments cost more than 5000 cents in total, "
        "how many treatments were Rinsed?"
    )
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["sum", ["if", TINTED, "cents", 0]], "v1": ["count_if", RINSED]}],
            ["filter", ["gt", "v0", 5000]],
        ],
        result=["sum", "v1"],
    )
    assert _plans(q, 51) == [plan]
    _admitted(q, 51, plan)


def test_original_rows_of_qualifying_entities():
    q = (
        "For fabric batches with at least 2 Tinted treatments, "
        "what is the total dye cost of all their treatments?"
    )
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["sum", "cents"]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["sum", "v1"],
    )
    assert _plans(q, 51) == [plan]
    _admitted(q, 51, plan)


def test_both_conditions_are_separate_tests_of_one_parent():
    q = "How many work orders had both a Completed operation and a Cancelled operation?"
    plan = dict(
        grain="parent",
        rollup={"v0": ["count_if", COMPLETED], "v1": ["count_if", CANCELLED]},
        steps=[["filter", ["and", ["ge", "v0", 1], ["ge", "v1", 1]]]],
        result=["count"],
    )
    assert _plans(q, 52) == [plan]
    _admitted(q, 52, plan)


def test_side_by_side_signed_totals_offer_both_attachments():
    q = "What is the total dye cost of Tinted treatments minus Rinsed treatments at Lichen?"
    only_right = dict(
        steps=[
            [
                "group",
                [],
                {
                    "v0": ["sum", ["if", TINTED, "cents", 0]],
                    "v1": ["sum", ["if", ["and", RINSED, LICHEN], "cents", 0]],
                },
            ],
            ["derive", {"v2": ["sub", "v0", "v1"]}],
        ],
        result=["sum", "v2"],
    )
    shared = dict(
        steps=[
            ["filter", LICHEN],
            [
                "group",
                [],
                {"v0": ["sum", ["if", TINTED, "cents", 0]], "v1": ["sum", ["if", RINSED, "cents", 0]]},
            ],
            ["derive", {"v2": ["sub", "v0", "v1"]}],
        ],
        result=["sum", "v2"],
    )
    plans = _plans(q, 51)
    assert len(plans) == 2 and only_right in plans and shared in plans
    for plan in plans:
        _admitted(q, 51, plan)


def test_rank_keeps_ties_and_reports_ranked_rows():
    q = "What is the total adjustment of each station's last check, keeping ties?"
    plan = dict(
        steps=[["window", ["entity"], {"v0": ["max", "day"]}], ["filter", ["eq", "day", "v0"]]],
        result=["sum", "cents"],
    )
    assert _plans(q, 53) == [plan]
    _admitted(q, 53, plan)


def test_filter_before_ranking_differs_from_filter_after_ranking():
    before = "How many stations had their first Drift check at Ridge?"
    ridge = ["eq", "area", ["place", "Ridge"]]
    assert _plans(before, 53) == [
        dict(
            steps=[
                ["filter", DRIFT],
                ["window", ["entity"], {"v0": ["min", "day"]}],
                ["filter", ["and", ["eq", "day", "v0"], ridge]],
            ],
            result=["distinct", "entity"],
        )
    ]


def test_count_comparison_within_each_entity():
    q = "How many fabric batches had more Tinted treatments than Rinsed treatments?"
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["count_if", RINSED]}],
            ["filter", ["gt", "v0", "v1"]],
        ],
        result=["distinct", "entity"],
    )
    assert _plans(q, 51) == [plan]
    _admitted(q, 51, plan)


def test_negative_detail_condition_and_measured_threshold():
    q = "How many checks were not Drift and had more than 10 readings?"
    plan = dict(steps=[["filter", ["and", ["not", DRIFT], ["gt", "units", 10]]]], result=["count"])
    assert _plans(q, 53) == [plan]
    _admitted(q, 53, plan)


def test_empty_behaviour_restates_the_compiled_zero():
    base = "What is the total authorised amount of work orders that had at least one Cancelled operation?"
    assert _plans(base + " Return 0 if none.", 52) == _plans(base, 52) != []


def test_whole_parent_exclusion_is_not_a_row_filter():
    q = "How many operations did work orders without any operations at Pulley have?"
    plan = dict(
        grain="parent",
        rollup={"v0": ["count_if", PULLEY], "v1": ["count"]},
        steps=[["filter", ["eq", "v0", 0]]],
        result=["sum", "v1"],
    )
    assert _plans(q, 52) == [plan]
    _admitted(q, 52, plan)


def test_whole_entity_exclusion_on_an_event_release():
    q = "How many treatments did fabric batches without any treatments at Lichen have?"
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", LICHEN], "v1": ["count"]}],
            ["filter", ["eq", "v0", 0]],
        ],
        result=["sum", "v1"],
    )
    assert _plans(q, 51) == [plan]
    _admitted(q, 51, plan)


def test_events_in_different_places_count_distinct_places():
    q = "How many fabric batches had at least 2 treatments in different dye houses?"
    plan = dict(
        steps=[["group", ["entity"], {"v0": ["distinct", "area"]}], ["filter", ["ge", "v0", 2]]],
        result=["distinct", "entity"],
    )
    assert _plans(q, 51) == [plan]
    _admitted(q, 51, plan)


def test_values_of_one_described_event_stay_one_test():
    q = NEGATIVE_VALUE.replace("negative value", "negative dye cost")
    both = ["and", ["lt", "cents", 0], ["gt", "units", 10]]
    plan = dict(
        steps=[["group", ["entity"], {"v0": ["count_if", both]}], ["filter", ["ge", "v0", 1]]],
        result=["distinct", "entity"],
    )
    assert _plans(q, 51) == [plan]


def test_one_described_event_is_never_a_collective_total():
    q = "How many fabric batches had a treatment totalling more than 5000 cents?"
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["gt", "cents", 5000]]}],
            ["filter", ["ge", "v0", 1]],
        ],
        result=["distinct", "entity"],
    )
    assert _plans(q, 51) == [plan]


def test_only_a_provable_purpose_clause_is_dropped():
    base = _plans("How many fabric batches had more Tinted treatments than Rinsed treatments?", 51)
    assert base != []
    assert _plans("For our audit, " + COMPARE, 51) == base
    for prefix in QUALIFIERS:
        assert _plans(prefix + COMPARE, 51) == []


def test_every_reading_is_deterministic_and_audited():
    q = "What is the total dye cost of Tinted treatments minus Rinsed treatments at Lichen?"
    r = binding(51)
    first = stage_compiler.audit(q, r)
    assert first == stage_compiler.audit(q, r)
    assert first["grounded"] and len([x for x in first["readings"] if x["verdict"] == "offered"]) == 2
    for item in first["readings"]:
        assert set(item) >= {"spec", "verdict"}
        if item["verdict"] == "offered":
            assert item["typed"] and item["explanation"] == prepare(item["typed"], r).explanation


@pytest.mark.parametrize(
    "d,q",
    [
        # Unknown open-class words may be unreleased facts.
        (52, "How many urgent work orders had a Cancelled operation?"),
        # An average is not a released stage.
        (51, "What is the average dye cost of Tinted treatments?"),
        # A disjunction across kinds is not a membership test.
        (51, "How many treatments were Tinted or at Lichen?"),
        # Universal wording over a history.
        (53, "How many stations only ever recorded Drift checks?"),
        # A number with no comparator.
        (51, "How many fabric batches had 2 Tinted treatments?"),
        # A per-entity list is not one scalar.
        (51, "For each fabric batch, what is the total dye cost?"),
        # Notes are not grounded by this path.
        (51, "How many treatments had a colour note?"),
        # Either of two thresholds is not a conjunction.
        (51, "How many fabric batches had at least 2 Tinted treatments or 3 Rinsed treatments?"),
        # A relative calendar period.
        (53, "What is the total adjustment of checks in the last month?"),
        # A place outside the release.
        (51, "How many Tinted treatments happened at woad dye house?"),
        # No parent table, so no batch without visible treatments can be counted.
        (51, "How many fabric batches had no treatments?"),
        # A global first day is not a per-entity ranking.
        (53, "How many checks occurred on the first day overall, keeping ties?"),
        (53, "How many checks occurred on the first day, keeping ties?"),
        # A tie used as a condition is not a kept tie.
        (51, "How many fabric batches had treatments with ties on their earliest day?"),
        # "different" must be read as a distinct count, never dropped.
        (51, "How many treatments were recorded at different dye houses?"),
        # One described treatment with a value whose field is not released.
        (51, NEGATIVE_VALUE),
        # Owner-led qualifiers that no released field expresses.
        *((51, prefix + COMPARE) for prefix in QUALIFIERS),
    ],
)
def test_unsupported_or_unsafe_wording_offers_nothing(d, q):
    assert stage_compiler.readings(q, binding(d)) == []
