"""Qualification versus report scope, and absence over an anchor, on every public wire.

Questions are invented for QA over the synthetic release bindings, in two released domains.
Grounding, the frame, the checker, lowering, admission and the guards are the real modules;
nothing is patched. Wrong plans are generated structurally (a separate value moved between
the qualifying aggregate, the reported aggregate and a row filter before aggregation), and
the public request, decide and program are exercised through every reply form they allow.
"""

from itertools import product

import pytest

from trial import span_path, stage_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_examples import (
    ABSENT_ORDER_MORE,
    ANY_NOT_AFTER,
    DRIFT,
    LEAK,
    PASSED,
    PRESENT_CONTROLS,
    SCOPE_CASES,
    scope_correct,
    scope_plan,
)
from trial.span_guard import absence_over_order, violations
from trial.span_scope import contains, equivalent, phases, problems, verdict
from trial.suggestion_catalog import compact

_CAP = 48


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _values(props: dict) -> list[dict]:
    keys = sorted(props)
    lists: list[list] = []
    for k in keys:
        spec = props[k]
        if "enum" in spec:
            lists.append(list(spec["enum"]))
        elif "const" in spec:
            lists.append([spec["const"]])
        elif spec.get("type") == "object" and isinstance(spec.get("properties"), dict):
            lists.append(_values(spec["properties"]))
        else:
            return []
    out: list[dict] = [{}]
    for k, options in zip(keys, lists, strict=True):
        out = [dict(x, **{k: v}) for x in out for v in options][:_CAP]
    return out


def _reachable(q: str, r) -> list[dict]:
    """Every exact plan program() admits for any enumerable reply of the public request."""
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            chosen = span_path.program(q, _reply(**obj), r)
            if chosen is not None:
                out.append(chosen["typed"])
    return out


def _mutations(case: tuple) -> list[tuple[tuple[bool, bool, bool], dict]]:
    _, _, _, qbase, rbase, sep, _, agg = case
    return [
        ((on_q, on_r, pre), scope_plan(qbase, rbase, sep, on_q, on_r, pre, agg))
        for on_q, on_r, pre in product((False, True), repeat=3)
    ]


# The representations themselves.


def test_the_plan_phases_place_each_predicate_where_it_acts():
    plan = scope_plan(LEAK, LEAK, DRIFT, True, False, True, "count")
    ph = phases(plan)
    assert ph.per_entity and ph.rows_report
    assert any(contains(p, DRIFT) for p in ph.pre)
    assert any(contains(p, DRIFT) for p in ph.qualify) and any(contains(p, LEAK) for p in ph.report)
    assert not any(contains(p, DRIFT) for p in ph.report)
    # Anchors are followed into the phase of the predicate that references them.
    anchored = dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
            ["group", ["entity"], {"v1": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]], "v2": ["count"]}],
            ["filter", ["ge", "v1", 1]],
        ],
        result=["sum", "v2"],
    )
    ph = phases(anchored)
    assert any(contains(p, DRIFT) for p in ph.qualify) and not any(contains(p, DRIFT) for p in ph.report)


@pytest.mark.parametrize("case", SCOPE_CASES)
def test_the_question_verdict_places_the_separate_value_on_its_own_side(case):
    d, q, _, _, _, sep, side, _ = case
    v = verdict(q, binding(d))
    assert v.kind == "frame" and v.grouped
    placed = {i for i, test in v.tests.items() if test == sep}
    assert placed and placed <= (v.qualify if side == "qualify" else v.reported)


# Structural mutations: exactly the correct placement is accepted, in both directions.


@pytest.mark.parametrize("case", SCOPE_CASES)
def test_only_the_correct_placement_of_a_separate_value_passes(case):
    d, q, _, _, _, _, side, _ = case
    r = binding(d)
    correct = (side == "qualify", side == "report", False)
    for placement, plan in _mutations(case):
        accepted = "scope" not in violations(q, r, plan)
        assert accepted == (placement == correct), (placement, problems(verdict(q, r), plan))


@pytest.mark.parametrize("case", [c for c in SCOPE_CASES if c[6] == "report"])
def test_a_report_filter_never_becomes_an_existence_check(case):
    d, q, _, qbase, rbase, sep, _, agg = case
    r = binding(d)
    report = ["count_if", rbase] if agg == "count" else ["sum", ["if", rbase, "cents", 0]]
    plan = dict(
        steps=[
            [
                "group",
                ["entity"],
                {"v0": ["count_if", qbase], "v1": report, "v2": ["count_if", ["and", rbase, sep]]},
            ],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v2", 1]]],
        ],
        result=["sum", "v1"],
    )
    found = problems(verdict(q, r), plan)
    assert "report-missing" in found and "report-leak" in found


# The public wires.


@pytest.mark.parametrize("case", SCOPE_CASES)
def test_the_correct_frame_plan_is_reachable_and_no_wrong_placement_is(case):
    d, q, text, *_ = case
    r = binding(d)
    reachable = _reachable(q, r)
    correct = scope_correct(case)
    # Equivalence is the restricted normal form (aliases inlined, prefilters distributed), never
    # an internal variable layout: an earlier route may sum a derived conditional alias.
    assert any(equivalent(p, correct) for p in reachable)
    wrong = [plan for _, plan in _mutations(case) if not equivalent(plan, correct)]
    assert len(wrong) == 7
    assert not any(equivalent(p, w) for p in reachable for w in wrong)
    assert all(violations(q, r, p) == () for p in reachable)
    assert span_path.check(q, text, r)["typed"] == correct


# Written programs that move the separate value to the other side, or into a kept row filter.
_WRITTEN_WRONG = (
    [
        "group entity; qualify n1(rows(p1)); report rows(p1 and p2)",
        "keep p2; group entity; qualify n1(rows(p1)); report rows(p1)",
    ],
    [
        "group entity; qualify n1(rows(p1 and p2)); report rows(p1)",
        "keep p2; group entity; qualify n1(rows(p1)); report rows(p1)",
    ],
    [
        "group entity; qualify n1(rows(p3 and p2)); report rows(p1)",
        "keep p2; group entity; qualify n1(rows(p3)); report rows(p1)",
    ],
    [
        "group entity; qualify n1(rows(p1)); report sum(cents,p1 and p2)",
        "keep p2; group entity; qualify n1(rows(p1)); report sum(cents,p1)",
    ],
    [
        "group entity; qualify n1(rows(p1 and p2)); report sum(cents,p1)",
        "keep p2; group entity; qualify n1(rows(p1)); report sum(cents,p1)",
    ],
)


@pytest.mark.parametrize("case,wrong", list(zip(SCOPE_CASES, _WRITTEN_WRONG, strict=True)))
def test_a_written_wrong_placement_is_never_admitted(case, wrong):
    d, q, *_ = case
    r = binding(d)
    for program_text in wrong:
        # On the program wire the guard blocks it; on any other wire it is outside the grammar.
        assert span_path.check(q, program_text, r)["verdict"] != "admitted", program_text
        reply = _reply(plan=program_text)
        found = span_path.decide(q, reply, r)
        assert found.kind != "sql" and found.sql is None and found.attempted
        assert span_path.program(q, reply, r) is None


@pytest.mark.parametrize("d,q", ABSENT_ORDER_MORE)
def test_absence_over_an_anchor_is_read_through_modifiers_and_binds_every_wire(d, q):
    r = binding(d)
    assert absence_over_order(stage_path._tokens(q, r))
    assert _reachable(q, r) == []
    for program_text in (
        "group entity; qualify any(not p1 and day>first(p2)); report groups",
        "group entity; qualify n1(rows(p1 and day>first(p2))); report groups",
        "group entity; qualify none(p1 and day>first(p2)); report groups",
    ):
        reply = _reply(plan=program_text)
        found = span_path.decide(q, reply, r)
        # Declined consistently: never an answer, and the written program is an attempt.
        assert found.kind != "sql" and found.sql is None and found.attempted
        assert span_path.program(q, reply, r) is None
    if d == 53:
        assert "absence-order" in violations(q, r, ANY_NOT_AFTER)


def test_the_frame_refusal_binds_where_the_frame_reads_it():
    d, q = ABSENT_ORDER_MORE[3]
    found = verdict(q, binding(d))
    assert found.kind == "unsupported" and found.reason == "anchor-under-absence"


@pytest.mark.parametrize("d,q", PRESENT_CONTROLS)
def test_a_positive_amount_a_zero_event_count_and_a_separate_clause_are_not_absence(d, q):
    r = binding(d)
    assert not absence_over_order(stage_path._tokens(q, r))
    plan = dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
            [
                "group",
                ["entity"],
                {"v1": ["count_if", PASSED], "v2": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]]},
            ],
            ["filter", ["and", ["eq", "v1", 0], ["ge", "v2", 1]]],
        ],
        result=["distinct", "entity"],
    )
    found = violations(q, r, plan)
    assert "absence-order" not in found and not any(x.startswith("unsupported") for x in found)
    assert all(violations(q, r, p) == () for p in _reachable(q, r))


@pytest.mark.parametrize("d,q", PRESENT_CONTROLS[:2])
def test_positive_controls_stay_reachable(d, q):
    r = binding(d)
    assert _reachable(q, r)
