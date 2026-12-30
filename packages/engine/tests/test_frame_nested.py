"""Nested operations must preserve both intermediate grains and the final unit."""

import json

import pytest

from trial.clause_program import prepare, widened
from trial.frame_nested import options
from trial.framework_compare import payload
from trial.intent_inputs import ROOT
from trial.portable_admission import assess, screen
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact


def _questions():
    path = ROOT.parent / "frame-calibration" / "questions.json"
    return {
        (item["domain"], item["index"]): item["question"]
        for item in json.loads(path.read_text(encoding="utf-8"))
    }


def _plan(d, q, report):
    r = binding(d)
    (selected,) = options(q, r)
    assert selected["report"] == report
    assert all(type(v) is str and v for v in selected["roles"].values())
    plan = selected["typed"]
    assert prepare(plan, r).explanation
    sql = widened(plan, r)
    assert screen(sql, r) is None
    wire = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    decision = assess(dict(arm="native", question=q, skip=None), wire, None, r)
    assert decision.kind == "sql" and decision.sql == sql
    return plan


def test_released_nested_tasks_only():
    targets = {(52, 3), (53, 1), (53, 3)}
    for key, q in _questions().items():
        if key in targets:
            _plan(key[0], q, "units")
            assert not options(q + " Only include priority accounts.", binding(key[0]))
        else:
            assert not options(q, binding(key[0]))


@pytest.mark.parametrize(
    "q,measure,ordering",
    [
        (_questions()[52, 3], "units", "max"),
        (
            "For every service region, select all orders with the largest positive net charges minus "
            "their authorised amount. Retain all ties. Sum the labour minutes of those orders.",
            "units",
            "max",
        ),
        (
            "Within each region, find all orders with the smallest positive overrun of net charges over "
            "their authorised amount. Keep ties. Sum the signed charges of the selected orders.",
            "cents",
            "min",
        ),
        (
            "In each service region select orders with the highest positive difference between "
            "total charges and their authorised cents. Include all ties and omit regions "
            "with no overrun. "
            "What is the total labour minutes across these orders?",
            "units",
            "max",
        ),
    ],
)
def test_parent_once_before_regional_ranking_ties_survive(q, measure, ordering):
    plan = _plan(52, q, measure)
    assert plan["grain"] == "parent" and "before" not in plan
    assert plan["rollup"]["v0"] == ["sum", "cents"]
    assert plan["steps"] == [
        ["derive", dict(v2=["sub", "v0", "budget"])],
        ["filter", ["gt", "v2", 0]],
        ["window", ["region"], dict(v3=[ordering, "v2"])],
        ["filter", ["eq", "v2", "v3"]],
    ]
    assert plan["rollup"][plan["result"][1]] == ["sum", measure]
    assert plan["result"][0] == "sum"


@pytest.mark.parametrize(
    "domain,q,measure,count",
    [
        (53, _questions()[53, 1], "units", 5),
        (
            52,
            "For each workshop, sum the net charges. Treat workshops without operations as zero. "
            "Calculate the difference between the greatest and the smallest workshop totals.",
            "cents",
            3,
        ),
        (
            51,
            "What is the range of total dye costs by dye house? Use zero for houses without treatments.",
            "cents",
            4,
        ),
        (
            52,
            "Find the difference between the largest and smallest workshop totals in labour minutes. "
            "Use 0 for each workshop with no operations.",
            "units",
            3,
        ),
        (
            51,
            "Sum fabric metres for each dye house. What is the difference in metres between the maximum "
            "and minimum house totals? Count houses with no treatments as zero.",
            "units",
            4,
        ),
    ],
)
def test_missing_area_extends_only_one_sided_range(domain, q, measure, count):
    plan = _plan(domain, q, measure)
    assert plan.get("grain") == ("detail" if domain == 52 else None)
    assert plan["steps"] == [
        ["group", ["area"], dict(v0=["sum", measure])],
        ["group", [], dict(v1=["min", "v0"], v2=["max", "v0"], v3=["count"])],
    ]
    absent = ["lt", "v3", count]
    assert plan["result"] == [
        "sum",
        [
            "sub",
            ["if", ["and", absent, ["lt", "v2", 0]], 0, "v2"],
            ["if", ["and", absent, ["gt", "v1", 0]], 0, "v1"],
        ],
    ]


@pytest.mark.parametrize(
    "d,q,axis,code,op,n,metric,extreme,excluded",
    [
        (53, _questions()[53, 3], "entity", "V", "ge", 2, "units", "min", True),
        (
            53,
            "For every network, find days where all checks reported Drift and no note was exactly HOLD. "
            "For networks with more than 3 such days, take the highest daily net adjustment total "
            "on those days. "
            "Sum the network maxima.",
            "area",
            "D",
            "gt",
            3,
            "cents",
            "max",
            True,
        ),
        (
            51,
            "For each batch find dates when every treatment was Fixed. For batches with "
            "exactly four such dates "
            "take the minimum daily total of fabric metres. Add up the batch minima.",
            "entity",
            "X",
            "eq",
            4,
            "units",
            "min",
            False,
        ),
        (
            52,
            "For each workshop, identify days when all operations were Started. For workshops with at least "
            "one such day, find the largest daily labour minutes total. Sum those workshop maximums.",
            "area",
            "A",
            "ge",
            1,
            "units",
            "max",
            False,
        ),
    ],
)
def test_universal_condition_checked_before_counting_dates(
    d, q, axis, code, op, n, metric, extreme, excluded
):
    plan = _plan(d, q, metric)
    fields = dict(v0=["count"], v1=["count_if", ["eq", "status", ["state", code]]], v3=["sum", metric])
    test = ["eq", "v0", "v1"]
    if excluded:
        fields["v2"] = ["count_if", "flag"]
        test = ["and", test, ["eq", "v2", 0]]
    assert plan["steps"] == [
        ["group", [axis, "day"], fields],
        ["filter", test],
        ["group", [axis], dict(v4=["count"], v5=[extreme, "v3"])],
        ["filter", [op, "v4", n]],
    ]
    assert plan["result"] == ["sum", "v5"]


@pytest.mark.parametrize(
    "domain,index,source,replacement",
    [
        (52, 3, "positive", "negative"),
        (52, 3, " and skip regions without an overrun", ""),
        (53, 1, "Sum the reading counts", "Count the reading counts"),
        (52, 3, "charges and the authorised amount", "authorised amount and the charges"),
        (52, 3, "Include all ties", "Exclude all ties"),
        (52, 3, "Include all ties and ", ""),
        (52, 3, "largest positive", "largest absolute"),
        (52, 3, "each service region", "each workshop"),
        (52, 3, "total charges", "total Completed charges"),
        (52, 3, "selected orders", "unselected orders"),
        (52, 3, "labour minutes", "parts"),
        (53, 1, "highest and lowest", "highest and second lowest"),
        (53, 1, "highest and lowest", "lowest and highest"),
        (53, 1, "reading counts", "adjustments"),
        (53, 1, "all checks", "all Drift checks"),
        (53, 1, "the five", "the four"),
        (53, 1, "using zero", "using ten"),
        (53, 1, ", using zero for any network with no checks", ""),
        (53, 3, "every check", "at least one check"),
        (53, 3, "equalled HOLD", "contained HOLD"),
        (53, 3, "equalled HOLD", "equalled hold"),
        (53, 3, "no observer note", "an observer note"),
        (53, 3, "lowest daily", "lowest weekly"),
        (53, 3, "station minimums", "station maximums"),
        (53, 3, "at least two", "at most two"),
        (53, 3, "For stations", "For networks"),
        (53, 3, "those dates", "all dates"),
        (53, 3, "one check", "two checks"),
        (53, 3, "station minimums", "minimums in Dune"),
    ],
)
def test_reject_ambiguous_axes_reversed_directions_or_extra_predicates(domain, index, source, replacement):
    q = _questions()[domain, index]
    assert source in q
    assert not options(q.replace(source, replacement), binding(domain))
