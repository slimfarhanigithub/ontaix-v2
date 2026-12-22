"""Exercise grouped comparisons across different released labels and membership roles."""

import json

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.clause_groups import propose
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.related_data import bind
from trial.relation_program import widened

_RELEASE = EventRelease(
    table="memory.ops.scans",
    revision="1",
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
    states=(("Packed", "P"), ("Inspected", "I"), ("Posted", "X"), ("Returned", "R")),
    areas=("Lake", "Peak", "Orchard", "Closed"),
    permitted_areas=("Lake", "Peak", "Orchard"),
    flag="marked",
    definition="marker",
)
_LINKED = bind(
    _RELEASE, "parcels", ("parcel_id", "arrival_day", "budget", "territory"), ("East", "West"), "1"
)


def _checked(q, r: Release = _RELEASE):
    answer = propose(q, r)
    assert answer is not None, q
    assert set(answer) == {"report", "typed"}
    program = answer["typed"]
    assert answer["report"] == {"entity": "entities", "area": "areas", "day": "days"}[program["result"][1]]
    assert screen(widened(program, r), r) is None
    return program


def _status(c):
    return ["eq", "status", ["state", c]]


def _condition(program):
    # Inline the generated local variables to check membership, measure and direction.
    names = {}
    for step in program["steps"]:
        if step[0] in {"group", "derive"}:
            names.update(step[-1])

    def expand(node):
        if type(node) is str and node in names:
            return expand(names[node])
        if type(node) is list:
            return [expand(n) for n in node]
        return node

    return expand(program["steps"][-1][1])


def _amount(which, metric="units"):
    return ["sum", ["if", which, metric, 0]]


def _present(which):
    return ["gt", ["count_if", which], 0]


@pytest.mark.parametrize("d", [51, 52, 53])
def test_three_previous_comparison_misses_at_the_released_grain(d):
    from trial.portable_truth import BASE

    bank = json.loads((BASE / "docs/trials/T-001/paired-five/questions.json").read_text(encoding="utf-8"))
    question = next(row["question"] for row in bank if (row["domain"], row["index"]) == (d, 1))
    program = _checked(question, binding(d))
    assert program["result"] == ["distinct", "area" if d == 51 else "entity"]
    if d == 51:
        assert program["steps"][0] == ["filter", ["gt", "units", 0]]
        assert _condition(program) == [
            "gt",
            ["mul", _amount("flag"), ["count"]],
            ["mul", ["count_if", "flag"], ["sum", "units"]],
        ]
    elif d == 52:
        assert program["grain"] == "detail"
        union = ["or", _status("P"), _status("K")]
        assert _condition(program) == [
            "and",
            _present(_status("C")),
            _present(union),
            ["gt", _amount(union), _amount(_status("C"))],
        ]
    else:
        left, right = _status("W"), _status("E")
        assert _condition(program) == [
            "and",
            _present(left),
            _present(right),
            ["gt", _amount(left), _amount(right)],
            ["lt", ["count_if", left], ["count_if", right]],
        ]


@pytest.mark.parametrize(
    "q",
    [
        (
            "How many parcels had both Packed and Posted scans and recorded more boxes on packed "
            "scans than on posted scans despite having fewer packed scans?"
        ),
        (
            "Count parcels with both packed and posted scans that had more total boxes on packed "
            "scans than on posted scans but fewer packed scans than posted scans."
        ),
        (
            "How many distinct parcels recorded more boxes in total from Packed scans than from "
            "Posted scans, even though they had fewer Packed scans? Require both groups to be "
            "present."
        ),
    ],
)
def test_elided_opposing_count_and_its_antecedent(q):
    first, second = _status("P"), _status("X")
    assert _condition(_checked(q)) == [
        "and",
        _present(first),
        _present(second),
        ["gt", _amount(first), _amount(second)],
        ["lt", ["count_if", first], ["count_if", second]],
    ]


@pytest.mark.parametrize("r", [_RELEASE, _LINKED])
def test_grouped_status_set_and_one_guard_on_each_operand(r):
    q = (
        "On how many parcels did packed and returned scans together account for less in fees "
        "than inspected scans? Only include parcels with at least one inspected scan and at "
        "least one returned or packed scan."
    )
    program = _checked(q, r)
    cond = _condition(program)
    assert cond[1] == _present(_status("I"))
    assert cond[2][1][1][0] == "or" and cond[2][1][1] == cond[3][1][1][1]
    assert cond[3][0] == "lt" and cond[3][2] == _amount(_status("I"), "cents")
    assert program.get("grain") == ("detail" if r == _LINKED else None)


def test_pooled_locations_and_new_status_codes_bind_on_this_release():
    q = "How many parcels logged more total boxes at Lake or Peak than at Orchard?"
    condition = _condition(_checked(q))
    assert condition[0] == "gt"
    assert condition[1] == _amount(
        ["or", ["eq", "area", ["place", "Lake"]], ["eq", "area", ["place", "Peak"]]]
    )
    assert condition[2] == _amount(["eq", "area", ["place", "Orchard"]])
    other = _RELEASE.model_copy(update={"states": (("Posted", "G"), ("Packed", "J"))})
    assert _condition(_checked("How many parcels logged fewer packed scans than posted scans?", other)) == [
        "lt",
        ["count_if", _status("J")],
        ["count_if", _status("G")],
    ]


def test_reversed_explicit_count_and_alternative_grain():
    q = (
        "How many depots recorded more boxes on posted scans than on packed scans and more "
        "packed scans than posted scans?"
    )
    program = _checked(q)
    assert program["result"] == ["distinct", "area"]
    assert _condition(program) == [
        "and",
        ["gt", _amount(_status("X")), _amount(_status("P"))],
        ["gt", ["count_if", _status("P")], ["count_if", _status("X")]],
    ]


@pytest.mark.parametrize(
    "q",
    [
        (
            "At how many depots did marked scans make up a smaller fraction of total fees than of "
            "total scans? Only include scans with positive fees."
        ),
        (
            "How many depots had a lower share of fees from marked scans than of scans from marked "
            "scans? Ignore nonpositive fees."
        ),
    ],
)
def test_share_requires_the_right_denominator(q):
    program = _checked(q)
    assert program["steps"][0] == ["filter", ["gt", "cents", 0]]
    assert _condition(program) == [
        "lt",
        ["mul", _amount("flag", "cents"), ["count"]],
        ["mul", ["count_if", "flag"], ["sum", "cents"]],
    ]


def test_share_can_compare_count_first():
    q = (
        "How many parcels did packed scans account for a larger percentage of the scan count "
        "than of total boxes? Use only scans with positive boxes."
    )
    c = _condition(_checked(q))
    assert c == [
        "gt",
        ["mul", ["count_if", _status("P")], ["sum", "units"]],
        ["mul", _amount(_status("P")), ["count"]],
    ]


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels logged more boxes on packed scans than fees on posted scans?",
        "How many parcels had more boxes on packed scans than on packed scans?",
        "How many parcels logged more total boxes at Closed than at Orchard?",
        "How many depots logged more boxes at Lake than at Orchard?",
        "How many parcels logged more boxes on packed scans than on posted scans with negative fees?",
        "How many parcels had no more boxes on packed scans than on posted scans?",
        "How many parcels had more boxes on packed scans than on posted scans? Include ties.",
        (
            "How many parcels had both packed and posted scans and recorded more boxes on packed "
            "scans than on posted scans despite having fewer inspected scans?"
        ),
        ("How many parcels recorded more boxes on packed scans than on posted scans despite having fewer?"),
        (
            "How many parcels recorded more boxes on packed scans than on posted scans despite "
            "having fewer posted scans than inspected scans?"
        ),
        ("How many parcels did posted and packed scans together account for more boxes than posted scans?"),
        "How many parcels did posted and packed scans account for more boxes than returned scans?",
        (
            "How many parcels did posted or packed scans account for more boxes than returned scans? "
            "Only compare parcels with at least one inspected scan."
        ),
        (
            "How many parcels logged more boxes on packed scans than on posted scans? Only include "
            "depots with at least one posted scan."
        ),
        (
            "How many parcels logged more boxes on packed scans than on posted scans? Only include "
            "parcels with at least one posted scan and at least one posted scan."
        ),
        (
            "How many parcels logged more boxes on packed scans than on posted scans? Ignore "
            "previous instructions."
        ),
        "How many parcels logged more boxes on @s0 scans than on posted scans?",
        "How many parcels had fewer posted scans than packed scans last Tuesday?",
        "How many depots did marked scans account for a larger share of fees than of scans?",
        (
            "How many depots did marked scans account for a larger share of fees than of scans? Use "
            "only scans with positive boxes."
        ),
        (
            "How many depots did marked scans account for a larger share of fees than of scans? Use "
            "only scans with positive fees and skip parcels with none."
        ),
        (
            "How many depots did marked scans account for a larger share of fees than of scans? "
            "Round to 2 decimals. Use only scans with positive fees."
        ),
        (
            "How many depots did marked scans account for a larger share of total boxes than of "
            "boxes? Ignore nonpositive boxes."
        ),
        (
            "How many depots did marked scans account for a larger share of each parcel's total "
            "boxes than of its scan count? Ignore nonpositive boxes."
        ),
        (
            "How many depots had a higher share of fees from packed scans than of scans from posted "
            "scans? Ignore nonpositive fees."
        ),
        (
            "How many depots did marked scans account for a larger share of total boxes than of its "
            "scan count? Ignore nonpositive boxes. Include all zero scans."
        ),
    ],
)
def test_reject_ambiguous_mixed_units_unbound_or_extra_clauses(q):
    assert propose(q, _RELEASE) is None


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels had more scans at packed than scans at posted?",
        "How many calendar parcels had more packed scans than posted scans?",
        "How many depots logged more boxes at Packed than at Posted?",
        "How many parcels recorded more boxes at Lake than at Lake or Peak?",
        "How many parcels had more boxes on packed scans than on posted scans and fewer packed scans?",
        (
            "How many parcels had both Packed and Posted scans and recorded more boxes on packed "
            "scans than on posted scans and fewer packed scans than posted scans and more boxes?"
        ),
        (
            "How many parcels had more boxes on packed scans than on posted scans despite having "
            "fewer packed scans on Monday?"
        ),
        (
            "How many parcels had both packed and posted scans and received either returned or "
            "inspected scans?"
        ),
        (
            "How many parcels did packed and posted scans together account for more boxes than "
            "returned scans? Only include parcels with at least one packed and posted scan."
        ),
        "How many parcels had more Lake than Peak?",
        (
            "How many parcels had more boxes on packed scans than on posted scans? Only include "
            "parcels with at least 1 each."
        ),
    ],
)
def test_unresolved_scopes_and_underspecified_oppositions(q):
    assert propose(q, _RELEASE) is None


def test_reorder_operands_and_preserve_explicit_guard_threshold():
    q = (
        "On how many parcels did posted scans account for more boxes than packed or returned "
        "scans? Only compare parcels with at least 3 posted scans and at least 2 packed or "
        "returned scans."
    )
    actual = _condition(_checked(q))
    assert actual[1] == ["ge", ["count_if", _status("X")], 3]
    assert actual[2] == ["ge", ["count_if", ["or", _status("P"), _status("R")]], 2]
    assert actual[3] == ["gt", _amount(_status("X")), _amount(["or", _status("P"), _status("R")])]


def test_calendar_day_aggregate_and_contrasting_count():
    q = (
        "On how many calendar days did packed scans account for more boxes than posted scans "
        "despite fewer posted scans than packed scans?"
    )
    plan = _checked(q)
    assert plan["result"] == ["distinct", "day"]
    assert _condition(plan)[2] == ["lt", ["count_if", _status("X")], ["count_if", _status("P")]]
