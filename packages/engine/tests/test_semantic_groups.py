"""Compositional grouped calculations. All examples are development regressions."""

import pytest

from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import binding
from trial.semantic_groups import build
from trial.semantic_terms import terms


def _plan(domain: int, question: str, report: str = "entities") -> dict:
    release = binding(domain)
    text = terms(question, release)
    plan = build(text, release, report)
    assert plan is not None, text
    compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    return plan


def _status(value: str) -> list:
    return ["eq", "status", ["state", value]]


def _place(value: str) -> list:
    return ["eq", "area", ["place", value]]


def test_comparing_totals_does_not_imply_both_had_events() -> None:
    plan = _plan(
        51,
        "How many batches had both Scoured and Bleached treatments and had more metres in total "
        "across Bleached treatments than across Scoured treatments? Exclude ties and return 0 "
        "if no batches qualify.",
    )
    derive, group, keep = plan["steps"]
    assert derive[0] == "derive"
    assert group[:2] == ["group", ["entity"]]
    assert keep[1][0] == "and"
    assert len(keep[1]) == 4
    totals = {}
    for code in ("B", "S"):
        flag = _status(code)
        amount = next(k for k, v in derive[1].items() if v == ["if", flag, "units", 0])
        totals[code] = next(k for k, v in group[2].items() if v == ["sum", amount])
        exists = next(k for k, v in group[2].items() if v == ["count_if", flag])
        assert ["gt", exists, 0] in keep[1][1:]
    assert ["gt", totals["B"], totals["S"]] in keep[1][1:]


def test_region_limits_groups_and_the_measures_filter_separate_workshops() -> None:
    plan = _plan(
        52,
        "How many Basin work orders had more labour minutes on paused operations at Pulley than "
        "on completed operations at Spindle? Treat a missing total as 0, exclude ties and return "
        "0 if no orders qualify.",
    )
    assert plan["grain"] == "detail"
    scope, derive, group, keep = plan["steps"]
    assert scope == ["filter", ["eq", "region", ["zone", "Basin"]]]
    op, left, right = keep[1]
    assert op == "gt"
    for key, code, location in [(left, "P", "Pulley"), (right, "C", "Spindle")]:
        agg, field = group[2][key]
        assert agg == "sum"
        assert derive[1][field] == ["if", ["and", _status(code), _place(location)], "units", 0]


def test_distinct_workshops_per_outcome_not_a_count_of_operations() -> None:
    plan = _plan(
        52,
        "How many Iron Valley work orders had more workshops record a completed operation than "
        "record a cancelled operation? Count each workshop once per outcome on each order, "
        "with zero workshops for an outcome that never occurred.",
    )
    scope, group, keep = plan["steps"]
    assert scope == ["filter", ["eq", "region", ["zone", "Iron Valley"]]]
    op, left, right = keep[1]
    assert op == "gt"
    assert group[2][left] == ["distinct", ["if", _status("C"), "area"]]
    assert group[2][right] == ["distinct", ["if", _status("K"), "area"]]


def test_same_day_means_joint_grain_then_distinct_entity() -> None:
    plan = _plan(
        53,
        "How many distinct stations recorded both a passed check and a power fault check "
        "in Marsh on the same calendar day? Count each station once across all dates.",
    )
    group, keep = plan["steps"]
    assert group[:2] == ["group", ["entity", "day"]]
    assert plan["result"] == ["distinct", "entity"]
    assert keep[1][0] == "and"
    for code in ("V", "E"):
        expected = ["count_if", ["and", _status(code), _place("Marsh")]]
        key = next(k for k, v in group[2].items() if v == expected)
        assert ["gt", key, 0] in keep[1][1:]


def test_required_presence_is_not_lost_in_the_comparison() -> None:
    plan = _plan(
        53,
        "How many distinct stations had at least one drift check and more signal loss checks "
        "than drift checks across all networks?",
    )
    group, keep = plan["steps"]
    counts = group[2]
    drift = next(k for k, v in counts.items() if v == ["count_if", _status("D")])
    loss = next(k for k, v in counts.items() if v == ["count_if", _status("L")])
    assert keep[1][0] == "and"
    assert ["gt", drift, 0] in keep[1][1:]
    assert ["gt", loss, drift] in keep[1][1:]


def test_net_amount_threshold_applies_after_grouping() -> None:
    plan = _plan(
        53,
        "How many weather stations had a net adjustment above 5000 cents after adding up all their checks?",
    )
    group, keep = plan["steps"]
    assert group[2][keep[1][1]] == ["sum", "cents"]
    assert keep[1][0::2] == ["gt", 5000]


def test_count_shared_status_at_two_locations() -> None:
    plan = _plan(
        51,
        "How many distinct batches had more rinsing treatments at Lichen than at Flax? "
        "Count a batch’s rinses at either house as zero if it had none there.",
    )
    group, keep = plan["steps"]
    op, left, right = keep[1]
    assert op == "gt"
    assert group[2][left] == ["count_if", ["and", _status("R"), _place("Lichen")]]
    assert group[2][right] == ["count_if", ["and", _status("R"), _place("Flax")]]


def test_distinct_areas_for_filtered_events_within_a_day() -> None:
    plan = _plan(
        51,
        "How many batches had tinted treatments at two or more distinct dye houses on the same day? "
        "Count each batch only once.",
    )
    group, keep = plan["steps"]
    assert group[:2] == ["group", ["entity", "day"]]
    assert group[2][keep[1][1]] == ["distinct", ["if", _status("T"), "area"]]
    assert keep[1][0::2] == ["ge", 2]
    assert plan["result"] == ["distinct", "entity"]


def test_zero_qualifying_operations_includes_parents_without_operations() -> None:
    plan = _plan(52, "How many work orders in Heath had no completed operations?")
    assert plan["grain"] == "parent"
    scope, keep = plan["steps"]
    assert scope == ["filter", ["eq", "region", ["zone", "Heath"]]]
    assert plan["rollup"][keep[1][1]] == ["count_if", _status("C")]
    assert keep[1][0::2] == ["eq", 0]


def test_every_event_contributes_to_report_after_eligibility() -> None:
    plan = _plan(
        53,
        "What was the total adjustment for stations with at least two leak checks but no drift checks?",
        "cents",
    )
    group, keep = plan["steps"]
    assert keep[1][0] == "and"
    for term, op, n, code in zip(keep[1][1:], ["ge", "eq"], [2, 0], ["W", "D"], strict=True):
        assert term[0::2] == [op, n]
        assert group[2][term[1]] == ["count_if", _status(code)]
    assert plan["result"][0] == "sum"
    assert group[2][plan["result"][1]] == ["sum", "cents"]


def test_amount_threshold_has_a_bound_signed_total() -> None:
    plan = _plan(53, "How many stations had a net adjustment on drift checks below -20 cents?")
    derive, group, keep = plan["steps"]
    assert keep[1][0::2] == ["lt", -20]
    op, column = group[2][keep[1][1]]
    assert op == "sum"
    assert derive[1][column] == ["if", _status("D"), "cents", 0]


def test_boolean_presence_does_not_depend_on_the_sum_of_signed_values() -> None:
    plan = _plan(
        51,
        "How many batches had both a treatment with a hold instruction and a treatment "
        "without a hold instruction at the same dye house?",
    )
    group, keep = plan["steps"]
    assert group[1] == ["entity", "area"]
    assert ["count_if", "flag"] in group[2].values()
    assert ["count_if", ["not", "flag"]] in group[2].values()
    assert keep[1][0] == "and"


def test_lexical_labels_and_event_codes_are_late_bound() -> None:
    base = binding(51)
    assert not isinstance(base, RelatedRelease)
    release = base.model_copy(update={"states": (("Polished", "X"), ("Sorted", "W"))})
    text = terms("How many batches had fewer sorted treatments than polished treatments?", release)
    plan = build(text, release, "entities")
    assert plan is not None
    compile_program(plan, release)
    group, keep = plan["steps"]
    op, left, right = keep[1]
    assert op == "lt"
    assert group[2][left] == ["count_if", _status("W")]
    assert group[2][right] == ["count_if", _status("X")]
    assert build(text, release, "areas") is None


def test_comparison_then_guard_requires_presence_even_when_zero_filled() -> None:
    plan = _plan(53, "How many stations had more leak checks than drift checks and at least one drift check?")
    group, keep = plan["steps"]
    leak = next(k for k, v in group[2].items() if v == ["count_if", _status("W")])
    drift = next(k for k, v in group[2].items() if v == ["count_if", _status("D")])
    assert keep[1][0] == "and"
    assert ["gt", leak, drift] in keep[1][1:]
    assert ["gt", drift, 0] in keep[1][1:]


def test_presence_in_both_locations_is_separate_from_comparing_totals() -> None:
    plan = _plan(
        52,
        "How many work orders had completed operations at both Pulley and Piston, "
        "with more labour minutes in total on completed operations at Pulley than at Piston?",
    )
    derive, group, keep = plan["steps"]
    assert keep[1][0] == "and" and len(keep[1]) == 4
    for location in ("Pulley", "Piston"):
        test = ["and", _status("C"), _place(location)]
        key = next(k for k, v in group[2].items() if v == ["count_if", test])
        assert ["gt", key, 0] in keep[1][1:]
        assert ["if", test, "units", 0] in derive[1].values()


def test_multiple_group_count_limits_are_independent() -> None:
    plan = _plan(51, "How many batches had more than two tinted treatments and fewer than four fixes?")
    group, keep = plan["steps"]
    assert keep[1][0] == "and"
    for term, op, n, code in zip(keep[1][1:], ["gt", "lt"], [2, 4], ["T", "X"], strict=True):
        assert term[0::2] == [op, n]
        assert group[2][term[1]] == ["count_if", _status(code)]


@pytest.mark.parametrize(
    ("noun", "report", "key"),
    [("days", "days", "day"), ("networks", "areas", "area")],
)
def test_alternate_group_axes(noun: str, report: str, key: str) -> None:
    plan = _plan(53, f"How many {noun} had more drift checks than leak checks?", report)
    assert plan["steps"][0][1] == [key]
    assert plan["result"] == ["distinct", key]


@pytest.mark.parametrize(
    "question",
    [
        "How many stations had both a leak and a power fault on consecutive days?",
        "How many stations had more drift checks than leak checks after their first power fault?",
        "How many stations had more drift checks than leak checks? Exclude stations with unpaid repairs.",
        "How many stations had more drift checks than leak checks unless they had a passing check?",
        "How many stations had more drift checks than leak checks in January?",
        "How many stations had more drift checks than leak checks in Marsh?",
        "How many stations had more drift checks than leak checks and a power fault check?",
        "How many stations had more readings on drift checks than adjustment cents on leak checks?",
        "How many stations had a net adjustment below 20 readings?",
        "How many stations had a net adjustment below 20 cents per check?",
        "How many stations had more readings on drift checks than leak checks?",
        "How many distinct technicians had more drift checks than leak checks?",
        "How many stations had at least 2 drift checks per calendar week?",
        "How many stations had a positive adjustment?",
    ],
)
def test_no_unrecognized_qualifiers_or_proxy_measure(question: str) -> None:
    release = binding(53)
    assert build(terms(question, release), release, "entities") is None
