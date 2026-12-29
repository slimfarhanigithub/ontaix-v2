"""Calendar offsets are signed, per entity and evaluated before target selection."""

import pytest

from trial.field_interval import interval
from trial.portable_fixtures import binding
from trial.relation_program import compile_bound

EVENTS = binding(51)
RELATED = binding(52)
SPEC = dict(
    report="rows",
    scope="",
    target="status = 'T'",
    anchor="status = 'S'",
    which="first",
    lower="1",
    upper="5",
    exclude="",
)


def _status(code):
    return ["eq", "status", ["state", code]]


def test_scope_precedes_anchor_and_target_follows_intervening_window():
    spec = dict(SPEC, scope="area = 'Amber'", exclude="status = 'R'", report="cents")
    plan = interval(EVENTS, spec)
    window, obstruction, target = plan["steps"][1:]
    assert plan["steps"][0] == ["filter", ["eq", "area", ["place", "Amber"]]]
    assert window == ["window", ["entity"], {"v0": ["min", ["if", _status("S"), "day"]]}]
    later = ["and", _status("R"), ["gt", "day", "v0"]]
    assert obstruction == ["window", ["entity"], {"v1": ["min", ["if", later, "day"]]}]
    gap = ["days", "v0", "day"]
    allowed = ["or", ["null", "v1"], ["le", "day", "v1"]]
    assert target == ["filter", ["and", _status("T"), ["ge", gap, 1], ["le", gap, 5], allowed]]
    assert plan["result"] == ["sum", "cents"]
    prepared = compile_bound(plan, EVENTS)
    assert spec["scope"] not in prepared.sql and spec["target"] not in prepared.sql
    assert prepared.parameters[-3:] == ("T", 1, 5)


def test_last_anchor_and_backward_intervening_days_allow_both_endpoints():
    spec = dict(SPEC, which="last", lower="", upper="-1", exclude="status = 'X'", report="entities")
    plan = interval(EVENTS, spec)
    anchor, block, target = plan["steps"]
    assert anchor[2] == {"v0": ["max", ["if", _status("S"), "day"]]}
    earlier = ["and", _status("X"), ["lt", "day", "v0"]]
    assert block == ["window", ["entity"], {"v1": ["max", ["if", earlier, "day"]]}]
    assert target[1][2:] == [
        ["le", ["days", "v0", "day"], -1],
        ["or", ["null", "v1"], ["ge", "day", "v1"]],
    ]
    assert plan["result"] == ["distinct", "entity"]


def test_opening_day_and_two_sided_exclusion_stay_at_detail_grain():
    spec = dict(
        SPEC,
        scope="budget > 17 AND region = 'Heath'",
        target="status = 'C'",
        anchor="opened",
        lower="-2",
        upper="+3",
        exclude="status = 'P'",
        report="units",
    )
    plan = interval(RELATED, spec)
    assert plan["grain"] == "detail" and plan["result"] == ["sum", "units"]
    budget, region, block, target = plan["steps"]
    assert budget == ["filter", ["gt", "budget", 17]]
    assert region == ["filter", ["eq", "region", ["zone", "Heath"]]]
    assert block == [
        "window",
        ["entity"],
        {
            "v0": ["max", ["if", ["and", _status("P"), ["lt", "day", "opened"]], "day"]],
            "v1": ["min", ["if", ["and", _status("P"), ["gt", "day", "opened"]], "day"]],
        },
    ]
    gap = ["days", "opened", "day"]
    assert target[1] == [
        "and",
        _status("C"),
        ["ge", gap, -2],
        ["le", gap, 3],
        ["or", ["null", "v0"], ["ge", "day", "v0"]],
        ["or", ["null", "v1"], ["le", "day", "v1"]],
    ]
    assert "_budget" not in compile_bound(plan, RELATED).sql


@pytest.mark.parametrize(
    ("lower", "upper", "operator", "value"),
    [("0", "0", "eq", 0), ("-4", "-4", "eq", -4), ("+7", "", "ge", 7), ("", "2", "le", 2)],
)
def test_exact_and_unbounded_offsets_always_require_an_anchor(lower, upper, operator, value):
    plan = interval(EVENTS, dict(SPEC, lower=lower, upper=upper))
    anchor, target = plan["steps"]
    assert anchor[0] == "window" and anchor[1] == ["entity"]
    assert target == ["filter", ["and", _status("T"), [operator, ["days", "v0", "day"], value]]]
    assert plan["result"] == ["count"]


@pytest.mark.parametrize(
    "change",
    [
        {"sql": "SELECT 1"},
        {"report": "days"},
        {"which": "any"},
        {"anchor": "opened"},
        {"anchor": ""},
        {"target": " "},
        {"lower": 1},
        {"upper": None},
        {"scope": []},
        {"lower": "", "upper": ""},
        {"lower": "0", "upper": "-1"},
        {"lower": "1.5"},
        {"upper": "5 days"},
        {"upper": str(2**63)},
        {"exclude": "area = 'Woad'"},
        {"target": "status = 'Tinted'"},
        {"anchor": "status = 'S' UNION SELECT 1"},
        {"scope": "budget > 17"},
    ],
)
def test_malformed_or_unauthorized_input_declines(change):
    with pytest.raises(ValueError):
        interval(EVENTS, SPEC | change)


def test_all_fields_required_even_when_empty():
    for key in SPEC:
        with pytest.raises(ValueError):
            interval(EVENTS, {name: value for name, value in SPEC.items() if name != key})


def test_parent_budget_cannot_be_applied_to_intervening_events_alone():
    spec = dict(SPEC, anchor="opened", target="status = 'C'", exclude="budget > 17 AND status = 'P'")
    with pytest.raises(ValueError):
        interval(RELATED, spec)


def test_unbounded_past_still_checks_intervening_days_on_both_sides():
    spec = dict(
        SPEC,
        scope="budget > 0 AND day >= opened",
        anchor="status = 'A' AND area = 'Spindle'",
        target="status = 'C' OR status = 'K'",
        lower="",
        upper="4",
        exclude="flag",
    )
    budget, dates, anchor, block, target = interval(RELATED, spec)["steps"]
    assert budget == ["filter", ["gt", "budget", 0]]
    assert dates == ["filter", ["ge", "day", "opened"]]
    match = ["and", _status("A"), ["eq", "area", ["place", "Spindle"]]]
    assert anchor[2] == {"v0": ["min", ["if", match, "day"]]}
    assert block[2] == {
        "v1": ["max", ["if", ["and", "flag", ["lt", "day", "v0"]], "day"]],
        "v2": ["min", ["if", ["and", "flag", ["gt", "day", "v0"]], "day"]],
    }
    assert target[1][1] == ["or", _status("C"), _status("K")]
    assert target[1][2] == ["le", ["days", "v0", "day"], 4]
