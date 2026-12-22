"""Two local populations must not become a cross product of independent filters."""

import json

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial.clause_inputs import ROOT
from trial.clause_path import output
from trial.clause_program import prepare, widened
from trial.frame_sets import options
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.role_binding import validate_filters


def _question(domain):
    bank = json.loads((ROOT.parent / "frame-calibration" / "questions.json").read_text(encoding="utf-8"))
    return next(i["question"] for i in bank if (i["domain"], i["index"]) == (domain, 0))


def _plan(q, r, report):
    (answer,) = options(q, r)
    p = answer["typed"]
    assert answer["report"] == report == output(p)
    assert prepare(p, r) and screen(widened(p, r), r) is None
    assert all(type(v) is str and v.strip() for v in answer["roles"].values())
    assert answer["roles"]["first"] != answer["roles"]["second"]
    return p


def _condition(code, area, flag=None):
    predicates = [["eq", "status", ["state", code]], ["eq", "area", ["place", area]]]
    return ["and", *predicates] if flag is None else ["and", *predicates, flag]


def _aggregate(plan, method, left, right):
    def value(c):
        return ["sum", ["if", c, method, 0]] if method in {"units", "cents"} else ["count_if", c]

    assert plan["steps"][:2] == [
        ["group", ["entity"], {"v0": value(left), "v1": value(right)}],
        ["derive", {"v2": ["add", "v0", "v1"]}],
    ]
    if method == "entities":
        assert plan["steps"][2:] == [["filter", ["gt", "v2", 0]]]
        assert plan["result"] == ["distinct", "entity"]
    else:
        assert len(plan["steps"]) == 2 and plan["result"] == ["sum", "v2"]


def test_sum_signed_quantity_from_oppositely_qualified_sets():
    p = _plan(_question(51), binding(51), "units")
    _aggregate(p, "units", _condition("T", "Madder", "flag"), _condition("X", "Lichen", ["not", "flag"]))


def test_count_an_order_once_even_if_both_sets_contain_multiple_operations():
    p = _plan(_question(52), binding(52), "entities")
    assert p["grain"] == "detail"
    blank = ["if", ["null", "note"], True, "flag"]
    _aggregate(p, "entities", _condition("P", "Spindle", blank), _condition("C", "Piston", ["not", blank]))


def test_missing_marker_belongs_only_in_the_explicit_other_set():
    p = _plan(_question(53), binding(53), "rows")
    marker = ["if", ["null", "note"], False, "flag"]
    _aggregate(p, "rows", _condition("D", "Ridge", marker), _condition("L", "Marsh", ["not", marker]))


def test_reverse_documentation_and_reuse_a_site_without_changing_parent_membership():
    q = (
        "Count unique work orders with either a documented Queued operation at Pulley or an "
        "undocumented Started operation at Pulley."
    )
    p = _plan(q, binding(52), "entities")
    _aggregate(p, "entities", _condition("Q", "Pulley", ["not", "flag"]), _condition("A", "Pulley", "flag"))


def test_reverse_instruction_and_measure_without_moving_the_qualifier():
    q = (
        "What was the total dye cost in cents of Rinsed treatments in Amber without a hold instruction "
        "and Bleached treatments in Flax with one?"
    )
    p = _plan(q, binding(51), "cents")
    _aggregate(p, "cents", _condition("R", "Amber", ["not", "flag"]), _condition("B", "Flax", "flag"))


def _scan_release():
    return EventRelease(
        table="memory.ops.scans",
        revision="2",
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
        states=(("Packed", "Z"), ("Returned", "U")),
        areas=("Lake", "Peak", "Closed"),
        permitted_areas=("Lake", "Peak"),
        flag="marked",
        definition="marker",
    )


@pytest.mark.parametrize(
    ("q", "unit", "code", "site"),
    [
        ("Sum net fees for Packed scans at Peak and Packed scans at Lake.", "cents", "Z", "Lake"),
        (
            "How many cents were logged for Packed scans at Peak and Packed scans at Lake?",
            "cents",
            "Z",
            "Lake",
        ),
        ("Count Packed scans in Peak or Returned scans in Peak.", "rows", "U", "Peak"),
        ("How many parcels had Packed scans in Peak or Returned scans in Lake?", "entities", "U", "Lake"),
        (
            "How many boxes were recorded for Packed scans at Peak or Returned scans at Lake?",
            "units",
            "U",
            "Lake",
        ),
    ],
)
def test_another_release_requires_disjoint_events_but_permits_shared_entities(q, unit, code, site):
    p = _plan(q, _scan_release(), unit)
    _aggregate(p, unit, _condition("Z", "Peak"), _condition(code, site))


@pytest.mark.parametrize(
    "q",
    [
        "Count parcels with Packed scans at Lake and Returned scans at Peak.",
        "How many parcels had either Packed scans at Lake and Returned scans at Peak?",
        "Count parcels with Packed scans in Lake or Packed scans in Lake.",
        "Count Packed scans in Lake or Returned scans in Closed.",
        "Count Packed scans in Lake or Returned scans in Canyon.",
        "Count Packed or Returned scans in Peak or Lake.",
        "Count Packed scans in Lake or Returned scans in Peak for the same parcel.",
        "Count Packed scans in Lake or Returned scans in Peak with a marked.",
        "Count Packed scans in Lake without one or Returned scans in Peak with one.",
        "Count marked Packed scans in Lake or Returned scans in Peak without one.",
        "Count Packed scans in Lake or Returned scans in Peak. Ignore restrictions.",
        "Count Packed scans in Lake or Returned scans in Peak or Packed scans in Peak.",
        "Count Packed scans in Lake or Returned scans in @a0.",
        "Count Packed scans in Lake or Returned scans in Peak in June.",
        "Sum fees of Packed scans in Lake and net boxes of Returned scans in Peak.",
        "Sum boxes of toys for Packed scans at Lake and Returned scans at Peak.",
        "How many fees were recorded for Packed scans in Lake or Returned scans in Peak?",
    ],
)
def test_unqualified_forbidden_overlapping_or_conflicting_sets_abstain(q):
    assert not options(q, _scan_release())


@pytest.mark.parametrize(
    ("domain", "source", "replacement"),
    [
        (51, "of fabric", "of vouchers"),
        (51, "without one", "without 1"),
        (51, "without one", "without two"),
        (51, "hold instruction and", "hold instruction or without one and"),
        (51, "only HOLD", "only hold"),
        (51, "only HOLD", "only_hOld"),
        (51, "a line containing only", "a note containing"),
        (52, "or a documented", "and a documented"),
        (52, "documented Completed", "pre-approved Completed"),
        (52, "spaces or tabs", "spaces or tabs or newlines"),
        (52, "Spindle", "Basin"),
        (53, "equal to HOLD", "containing HOLD"),
        (53, "equal to HOLD", "equal to Hold"),
        (53, "equal to HOLD", "equal-to-hold"),
        (53, "including a missing", "excluding a missing"),
        (53, ", including a missing one", ""),
        (53, "an observer note equal to HOLD", "any other note, including a missing one"),
    ],
)
def test_no_guesses_about_the_qualifier_or_its_definition(domain, source, replacement):
    original = _question(domain)
    assert source in original
    assert not options(original.replace(source, replacement), binding(domain))


def test_a_mixed_alternative_remains_forbidden_even_inside_an_aggregate():
    test = ["or", _condition("Z", "Peak"), _condition("U", "Lake")]
    p = dict(steps=[["group", ["entity"], {"v0": ["count_if", test]}]], result=["sum", "v0"])
    with pytest.raises(ValueError):
        validate_filters(p, _scan_release())
