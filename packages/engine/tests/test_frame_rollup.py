"""Plan, admission and arithmetic boundary checks for nested operations."""

import json

import pytest

from trial import intent_python, intent_sqlite
from trial.clause_program import prepare, widened
from trial.frame_rollup import options
from trial.framework_compare import payload
from trial.intent_inputs import ROOT
from trial.portable_admission import assess, screen
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def _approved(domain, question, report):
    r = binding(domain)
    (selected,) = options(question, r)
    assert selected["report"] == report
    assert all(type(v) is str and v for v in selected["roles"].values())
    plan = selected["typed"]
    assert prepare(plan, r).explanation
    sql = widened(plan, r)
    assert screen(sql, r) is None
    wire = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    decision = assess(dict(arm="native", question=question, skip=None), wire, None, r)
    assert decision.kind == "sql" and decision.sql == sql
    return plan


def _questions():
    return {
        (r["domain"], r["index"]): r["question"]
        for r in json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    }


def test_only_the_three_supported_requests_bind():
    qs = _questions()
    expected = {(53, 1): "rows", (53, 3): "cents", (52, 3): "cents"}
    for key, q in qs.items():
        d = key[0]
        if key in expected:
            _approved(d, q, expected[key])
            assert not options(q + " Only include priority accounts.", binding(d))
        else:
            assert not options(q, binding(d))


@pytest.mark.parametrize(
    "domain,question,key,op",
    [
        (
            51,
            "Count treatments on days when their batch recorded fewer treatments than its daily mean. "
            "Only use active days.",
            "entity",
            "lt",
        ),
        (
            52,
            "How many operations occurred on days above each workshop's mean daily count? "
            "Ignore days with no operations.",
            "area",
            "gt",
        ),
        (
            53,
            "How many checks happened on days when their network had a higher check count than its "
            "own average per active day?",
            "area",
            "gt",
        ),
        (
            51,
            "Count all treatments on days where the number of treatments exceeded the batch's mean "
            "per active day.",
            "entity",
            "gt",
        ),
        (
            53,
            "For each station, compare daily checks to its average over active days. "
            "How many checks fell on days above that average?",
            "entity",
            "gt",
        ),
    ],
)
def test_exact_mean_excludes_ties_and_preserves_every_event(domain, question, key, op):
    plan = _approved(domain, question, "rows")
    assert plan["steps"] == [
        ["group", [key, "day"], {"v0": ["count"]}],
        ["window", [key], {"v1": ["sum", "v0"], "v2": ["count"]}],
        ["filter", [op, ["mul", "v0", "v2"], "v1"]],
    ]
    assert plan["result"] == ["sum", "v0"]
    assert plan.get("grain") == ("detail" if domain == 52 else None)


@pytest.mark.parametrize(
    "d,q,key,measure,limit",
    [
        (
            51,
            "What is the sum of the excess above 50 metres in each batch's highest daily total of "
            "fabric metres? "
            "Use zero for batches not exceeding the threshold.",
            "entity",
            "units",
            50,
        ),
        (
            52,
            "For each workshop, find the maximum daily total labour minutes. Add up the amounts over "
            "200 minutes, "
            "counting only the excess.",
            "area",
            "units",
            200,
        ),
        (
            51,
            "For each batch take its largest daily net dye cost in cents, deduct 125 cents, "
            "floor at zero, then sum across all batches.",
            "entity",
            "cents",
            125,
        ),
    ],
)
def test_one_positive_contribution_per_group_after_day_totals(d, q, key, measure, limit):
    plan = _approved(d, q, measure)
    assert plan["steps"] == [
        ["group", [key, "day"], {"v0": ["sum", measure]}],
        ["group", [key], {"v1": ["max", "v0"]}],
        ["derive", {"v2": ["sub", "v1", limit]}],
        ["filter", ["gt", "v2", 0]],
    ]
    assert plan["result"] == ["sum", "v2"]


@pytest.mark.parametrize(
    "q,code",
    [
        (
            "Calculate each work order's net started charges minus the authorised amount once, "
            "treating missing charges as zero. Group by service region and sum only the positive "
            "regional balances.",
            "A",
        ),
        (
            "For each work order, subtract its authorised amount from the sum of its signed completed "
            "charges. "
            "Include work orders with no completed operations as zero charges. Total the differences by "
            "region and sum only the positive region totals in cents.",
            "C",
        ),
        (
            "Sum positive regional balances in cents. Compute each work order's cancelled charges less its "
            "authorised cents, treating missing charges as zero, before totaling by service region.",
            "K",
        ),
    ],
)
def test_signed_parent_used_once_including_an_empty_child_set(q, code):
    plan = _approved(52, q, "cents")
    assert plan["grain"] == "parent"
    assert plan["before"] == [["filter", ["eq", "status", ["state", code]]]]
    assert plan["rollup"] == {"v0": ["sum", "cents"]}
    assert plan["steps"] == [
        ["derive", {"v1": ["sub", "v0", "budget"]}],
        ["group", ["region"], {"v2": ["sum", "v1"]}],
        ["filter", ["gt", "v2", 0]],
    ]
    assert plan["result"] == ["sum", "v2"]


@pytest.mark.parametrize(
    "domain,index,source,replacement",
    [
        (53, 1, "more checks", "no more checks"),
        (53, 1, "their station", "their network and station"),
        (53, 1, "more checks", "more readings"),
        (53, 1, "unrounded", "rounded"),
        (53, 1, "at least one", "at least two"),
        (53, 1, "using only days", "using all calendar days"),
        (53, 1, "how many checks", "how many days"),
        (53, 1, "combining all networks", "excluding Marsh"),
        (53, 1, "daily", "weekly"),
        (53, 3, "largest daily", "largest individual"),
        (53, 3, "portion", "full total"),
        (53, 3, "above 100", "above 200"),
        (53, 3, "above 100 cents", "above 100 readings"),
        (53, 3, "net adjustment", "absolute adjustment"),
        (53, 3, "all checks", "Passed checks"),
        (53, 3, "contributes zero", "contributes 100"),
        (53, 3, "largest", "two largest"),
        (52, 3, "once", "for every operation"),
        (52, 3, "positive regional", "positive work order"),
        (52, 3, "positive regional", "negative regional"),
        (52, 3, "net Completed", "net Paused and Completed"),
        (52, 3, "using zero charges", "using one cent"),
        (52, 3, "region?", "region at Spindle?"),
        (52, 3, "work order,", "work order in Basin,"),
    ],
)
def test_conflicting_or_unreleased_conditions_block(domain, index, source, replacement):
    q = _questions()[domain, index]
    assert source in q
    assert not options(q.replace(source, replacement), binding(domain))


def test_new_signed_and_tied_examples_against_independent_references():
    # One station has daily counts 1, 2, 3. Count three checks above the mean.
    # Its two largest daily totals tie at 130, so only 30 contributes once.
    # A second station never beats its own mean or the monetary threshold.
    weather = [
        (i, station, f"2024-01-{day:02d}", "V", 3, cents, None, "Dune", False)
        for i, (station, day, cents) in enumerate(
            [(1, 1, 80), (1, 3, 200), (1, 3, -70), (1, 5, 50), (1, 5, 50), (1, 5, 30), (2, 5, 100)], 1
        )
    ]
    # An order with no activity offsets the first order within its region.
    # A separate negative region cannot offset the remaining positive balance.
    orders = [(1, "2024-01-01", 50, "Heath"), (2, "2024-01-01", 20, "Heath"), (3, "2024-01-01", 60, "Basin")]
    events = [
        (i, 1, "2024-01-01", code, 10, cents, None, "Piston", True)
        for i, (code, cents) in enumerate([("C", 100), ("C", -20), ("P", 75)], 1)
    ]
    for ref in intent_python, intent_sqlite:
        assert ref.answer(53, 1, (weather,)) == 3
        assert ref.answer(53, 3, (weather,)) == 30
        assert ref.answer(52, 3, (orders, events)) == 10


@pytest.mark.parametrize(
    "d, q",
    [
        (
            52,
            "How many operations took place on days when their work order logged more operations than "
            "its daily mean? Use only days with at least one operation.",
        ),
        (51, "For each dye house, count treatments on days above its average over active days."),
    ],
)
def test_per_group_count_not_global_average(d, q):
    plan = _approved(d, q, "rows")
    assert plan["steps"][1][1] == (["entity"] if d == 52 else ["area"])


def test_two_sums_have_different_grains():
    q = "Sum the excess above 75 cents in each station's highest daily sum of adjustments."
    plan = _approved(53, q, "cents")
    assert plan["steps"][2][1]["v2"] == ["sub", "v1", 75]


@pytest.mark.parametrize(
    "d,q",
    [
        (
            52,
            "For each work order, subtract its authorised amount from its net completed charges, treating "
            "missing charges as zero. Sum positive differences by service region and sum only positive "
            "regional totals.",
        ),
        (
            52,
            "For each work order, subtract its authorised amount from its net completed charges, treating "
            "missing charges as zero. Sum the differences within each region and add only positive "
            "regional totals. Count each region only.",
        ),
        (
            53,
            "For each station, sum its largest daily net adjustments, then deduct 100 cents "
            "and floor at zero.",
        ),
        (53, "For each station, deduct 100 cents, floor at zero, then sum its largest daily net adjustment."),
        (
            53,
            "How many checks fell on days above the mean of the daily average "
            "for each station over active days?",
        ),
        (53, "Count checks on days above all stations' mean daily count. Use active days."),
        (
            51,
            "For each batch, sum the excess above 40 metres in the highest daily total of fabric metres. "
            "Find the maximum total.",
        ),
    ],
)
def test_extra_aggregations_and_wrong_deduction_order_are_unsafe(d, q):
    assert not options(q, binding(d))
