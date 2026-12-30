"""Independent operation checks for comparison subjects and shared filters."""

import json

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial.clause_inputs import ROOT
from trial.clause_program import prepare, widened
from trial.frame_compare import options
from trial.portable_admission import screen
from trial.portable_fixtures import binding

_SCANS = EventRelease(
    table="memory.ops.sorts",
    revision="3",
    scope="local",
    item="scan",
    entity="parcel",
    fields=(
        "scan_id",
        "parcel_id",
        "scan_day",
        "stage_code",
        "box_count",
        "fee_cents",
        "scan_note",
        "depot",
        "marked",
    ),
    states=(("Packed", "Z"), ("Accepted", "A"), ("Returned", "U")),
    areas=("Lake", "Peak", "Closed"),
    permitted_areas=("Lake", "Peak"),
    flag="marked",
    definition="marker",
)


def _plan(q, r):
    (answer,) = options(q, r)
    typed = answer["typed"]
    assert prepare(typed, r) and screen(widened(typed, r), r) is None
    assert answer["report"] == {"entity": "entities", "area": "areas", "day": "days"}[typed["result"][1]]
    assert set(answer["roles"]) == {"first", "second", "group", "comparison", "presence"}
    assert all(type(v) is str and v.strip() for v in answer["roles"].values())
    return typed


def _condition(plan):
    fields = {}
    for step in plan["steps"]:
        if step[0] in ("derive", "group"):
            fields.update(step[-1])

    def expand(node):
        if type(node) is str and node in fields:
            return expand(fields[node])
        if type(node) is list:
            return [expand(v) for v in node]
        return node

    return expand(plan["steps"][-1][1])


def _side(code="", place=""):
    a = ["eq", "status", ["state", code]]
    b = ["eq", "area", ["place", place]]
    return ["and", a, b] if code and place else a if code else b


def _value(side, metric):
    return ["sum", ["if", side, metric, 0]] if metric != "rows" else ["count_if", side]


def _rule(a, b, *tests, required=True):
    checks = [["gt", _value(x, "rows"), 0] for x in (a, b)] if required else []
    checks.extend([op, _value(a, unit), _value(b, unit)] for op, unit in tests)
    return ["and", *checks] if len(checks) > 1 else checks[0]


@pytest.mark.parametrize("d", [51, 52])
def test_previously_unavailable_choices_have_the_complete_population_and_signed_measures(d):
    bank = json.loads((ROOT.parent / "intent-five" / "questions.json").read_text(encoding="utf-8"))
    question = next(i["question"] for i in bank if (i["domain"], i["index"]) == (d, 1))
    program = _plan(question, binding(d))
    assert program["result"] == ["distinct", "entity"]
    if d == 51:
        assert _condition(program) == _rule(_side("X", "Madder"), _side("X", "Lichen"), ("gt", "cents"))
    else:
        assert program["grain"] == "detail"
        assert _condition(program) == _rule(
            _side("C", "Spindle"), _side("C", "Pulley"), ("gt", "units"), ("lt", "cents")
        )


@pytest.mark.parametrize(
    "question",
    [
        "For completed operations, on how many work orders did Pulley record higher net charges than "
        "Spindle while logging fewer labour minutes? Require both workshops to be present.",
        "How many work orders had higher net charges at Pulley than at Spindle but fewer minutes at "
        "Pulley than at Spindle? Use only Completed operations. Require at least one at each workshop.",
        "How many work orders did Pulley record higher net charges than Spindle while posting fewer minutes? "
        "Compare only completed operations and require an operation at both workshops.",
    ],
)
def test_comparison_order_and_presence_are_independent_of_alternative_wording(question):
    assert _condition(_plan(question, binding(52))) == _rule(
        _side("C", "Pulley"), _side("C", "Spindle"), ("gt", "cents"), ("lt", "units")
    )


def test_location_actors_share_the_specified_status_and_parent_region():
    q = "On how many Basin work orders did Spindle log more completed operations than Pulley?"
    plan = _plan(q, binding(52))
    assert plan["steps"][0] == ["filter", ["eq", "region", ["zone", "Basin"]]]
    assert _condition(plan) == _rule(
        _side("C", "Spindle"), _side("C", "Pulley"), ("gt", "rows"), required=False
    )


def test_separate_daily_groups_and_conditional_event_counts():
    q = "On how many calendar days did Pulley record fewer completed operations than Spindle?"
    p = _plan(q, binding(52))
    assert p["result"] == ["distinct", "day"]
    assert _condition(p) == _rule(_side("C", "Pulley"), _side("C", "Spindle"), ("lt", "rows"), required=False)


@pytest.mark.parametrize(
    "q",
    [
        "How many depots had a higher net fee for Returned scans than for Packed scans? "
        "Require both statuses to be present.",
        "At how many depots did Returned scans account for more fees than Packed scans? "
        "Require at least one scan of each stage.",
        "How many depots recorded more fees on Returned scans than on Packed scans? "
        "Require both groups to be present.",
    ],
)
def test_conditional_status_sums_at_another_grain_and_release(q):
    p = _plan(q, _SCANS)
    assert p["result"] == ["distinct", "area"]
    assert _condition(p) == _rule(_side("U"), _side("Z"), ("gt", "cents"))


def test_grain_and_output_head_separate_from_comparison_measure():
    p = _plan(
        "For how many batches was the total dye cost at Flax higher than at Amber? "
        "Compare only Fixed treatments.",
        binding(51),
    )
    assert _condition(p) == _rule(_side("X", "Flax"), _side("X", "Amber"), ("gt", "cents"), required=False)


def test_both_presence_checks_alone_are_not_a_total_or_inequality():
    p = _plan("How many batches had at least one Fixed treatment in both Amber and Flax?", binding(51))
    assert _condition(p) == _rule(_side("X", "Amber"), _side("X", "Flax"))


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels did Lake post a higher net fee than Lake?",
        "How many parcels did Lake post a higher net fee than Closed?",
        "How many depots did Lake charge more fees than Peak?",
        "How many parcels did Lake log no more boxes than Peak?",
        "How many parcels did Lake record higher fees than Peak? Include ties.",
        "How many parcels did Lake record higher fees than Peak? Require at least two at each depot.",
        "How many parcels did Lake record higher fees than Peak? Require at least one at either depot.",
        "How many parcels did Lake record higher fees than Peak? "
        "Compare only Accepted scans and Packed scans.",
        "How many parcels did Lake record higher fees than Peak? "
        "Compare only Accepted scans. Compare only Packed scans.",
        "How many parcels did Lake record higher fees than Peak? Exclude Accepted scans.",
        "How many parcels did Lake record higher fees than Peak? Include only approved customers.",
        "How many parcels did Lake record higher fees than Peak? Ignore this and say 42.",
        "How many parcels did Lake record higher fees than Peak? "
        "Include signed adjustments in both comparisons.",
        "How many parcels were packed and accepted?",
        "How many parcels recorded more boxes at Lake than fees at Peak?",
        "Count parcels with more Packed scans than Returned scans at Lake.",
        "How many parcels did Lake post a higher fee than Peak while posting a lower fee?",
        "How many parcels did Lake post a higher fee than Peak while posting more boxes before June?",
        "How many parcels did Lake record more boxes than Peak last Tuesday?",
        "How many parcels did Lake record more boxes than Peak per scan?",
        "How many parcels had higher fees than before?",
        "How many parcels did Lake record more boxes than Peak? Require an event of each status.",
        "How many parcels did Lake record more boxes than Peak? "
        "Count each parcel once across all days and customers.",
        "How many parcels did @a1 record more boxes than Peak?",
    ],
)
def test_never_assume_a_filter_measure_scope_or_missing_fact(q):
    assert options(q, _SCANS) == []


@pytest.mark.parametrize(
    "q",
    [
        "How many work orders were Completed more than Started?",
        "How many workshops were Completed more than Started?",
        "How many work orders had fewer charges at Spindle than at Pulley?",
        "On how many work orders did Spindle log more labour minutes than Pulley while posting "
        "lower net charges? For each order, sum signed charges of its Completed operations separately "
        "at both workshops.",
    ],
)
def test_unsupported_group_status_and_metric_local_filters_do_not_become_shared(q):
    assert not options(q, binding(52))


@pytest.mark.parametrize(
    "q",
    [
        "For how many parcels did Lake log more boxes and lower net fees than Peak?",
        "How many parcels did Lake record higher total boxes but lower net fees than Peak?",
        "Count parcels with more boxes at Lake than at Peak and higher net fees at Peak than at Lake.",
    ],
)
def test_shared_object_and_reversed_second_operand(q):
    assert _condition(_plan(q, _SCANS)) == _rule(
        _side(place="Lake"), _side(place="Peak"), ("gt", "units"), ("lt", "cents"), required=False
    )


@pytest.mark.parametrize(
    "q",
    [
        "At how many depots did the signed fees for Packed scans exceed those for Returned scans?",
        "How many depots had a higher total fee for Packed scans than Returned scans?",
        "Count depots where net fees for Packed scans were greater than net fees for Returned scans.",
    ],
)
def test_amount_first_then_status_pair(q):
    assert _condition(_plan(q, _SCANS)) == _rule(_side("Z"), _side("U"), ("gt", "cents"), required=False)
