"""The shared semantic reader, the role proof, the new opt-in coverage, and unchanged defaults.

Questions are invented for QA over the synthetic release bindings, in three released domains.
Grounding, the frame, the checker, lowering, the compiler, admission and the guards are the real
modules; nothing is patched. Where a test removes the frame from a reading, it does so to prove
that the role proof alone (no reference reading, no builder) separates correct from wrong plans.
"""

from dataclasses import replace
from itertools import product

import pytest

from trial import span_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_examples import (
    ABSENT,
    CONNECTIVE,
    CONNECTIVE_PLAN,
    CONNECTIVE_TEXT,
    CONNECTIVE_WRONG,
    ORDERED,
    PEAK,
    SCOPE_CASES,
    SCOPED,
    TOTALLED,
    TOTALLED_PLAN,
    TOTALLED_TEXT,
    TOTALLED_WRONG,
    UNREAD_POPULATION,
    WINDOWS,
    scope_correct,
    scope_plan,
)
from trial.span_guard import violations
from trial.span_reader import obligations, reading
from trial.span_scope import equivalent
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, precheck
from trial.synth_ground import ground
from trial.synth_lower import lower
from trial.synth_program import parse, render

_CAP = 48
_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")
_UNWINDOWED = ((SCOPED[0][0], SCOPED[0][1]), (PEAK[1][0], PEAK[1][1]), (ABSENT[0][0], ABSENT[0][1]))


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


def _decisions(q: str, r) -> list[tuple[Decision, dict | None]]:
    """Every enumerable reply of the public request: its decision and its reviewed plan."""
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            reply = _reply(**obj)
            out.append((span_path.decide(q, reply, r), span_path.program(q, reply, r)))
    return out


def _admitted(q: str, r) -> list[dict]:
    return [chosen["typed"] for _, chosen in _decisions(q, r) if chosen is not None]


def _frameless(q: str, r):
    """The reading with its frame removed: only the roles remain to prove a plan."""
    found = reading(q, r)
    assert found.frame is not None and found.roles is not None and not found.roles.gaps
    return replace(found, frame=None, reason="unexplained-token")


# The role proof alone separates correct from wrong plans, in every domain and shape.


@pytest.mark.parametrize("case", SCOPE_CASES)
def test_the_role_proof_alone_accepts_exactly_the_correct_scope_placement(case):
    d, q, _, qbase, rbase, sep, _, agg = case
    r = binding(d)
    found = _frameless(q, r)
    correct = scope_correct(case)
    assert obligations(found, correct) == ()
    wrong = [
        scope_plan(qbase, rbase, sep, on_q, on_r, pre, agg)
        for on_q, on_r, pre in product((False, True), repeat=3)
    ]
    wrong = [p for p in wrong if not equivalent(p, correct)]
    assert len(wrong) == 7
    for plan in wrong:
        assert "scope" in obligations(found, plan)


@pytest.mark.parametrize(
    "q,d,right,wrongs",
    [
        (CONNECTIVE[1], CONNECTIVE[0], CONNECTIVE_PLAN, CONNECTIVE_WRONG),
        (TOTALLED[1], TOTALLED[0], TOTALLED_PLAN, TOTALLED_WRONG),
    ],
)
def test_the_role_proof_alone_binds_each_clause_its_report_and_its_grain(q, d, right, wrongs):
    r = binding(d)
    found = _frameless(q, r)
    assert obligations(found, right) == ()
    for plan in wrongs:
        assert "scope" in obligations(found, plan), plan


def test_a_grouping_by_place_has_no_role_proof():
    d, q = TOTALLED
    found = _frameless(q, binding(d))
    assert "role:grain" in obligations(found, TOTALLED_WRONG[2])


# The public decisions: the frame now reads these wordings, and only correct plans are admitted.


@pytest.mark.parametrize(
    "q,d,text,right,wrongs",
    [
        (CONNECTIVE[1], CONNECTIVE[0], CONNECTIVE_TEXT, CONNECTIVE_PLAN, CONNECTIVE_WRONG),
        (TOTALLED[1], TOTALLED[0], TOTALLED_TEXT, TOTALLED_PLAN, TOTALLED_WRONG),
    ],
)
def test_new_wordings_reach_only_their_correct_plan_through_every_public_reply(q, d, text, right, wrongs):
    r = binding(d)
    assert span_path.check(q, text, r)["verdict"] == "admitted"
    assert any(equivalent(x["typed"], right) for x in compose(q, r).options.values())
    decisions = _decisions(q, r)
    admitted = [chosen["typed"] for _, chosen in decisions if chosen is not None]
    assert admitted and all(equivalent(p, right) for p in admitted)
    for decided, chosen in decisions:
        assert (decided.kind == "sql") == (chosen is not None)
    for plan in wrongs:
        assert "scope" in violations(q, r, plan)
        decided = span_path.guarded(q, r, _ADMITTED, dict(typed=plan))
        assert decided.kind == "blocked" and decided.attempted and decided.sql is None


def test_a_qualified_population_the_reader_cannot_place_admits_nothing():
    d, q = UNREAD_POPULATION
    r = binding(d)
    found = reading(q, r)
    assert found.qualified and found.roles is not None and "population" in found.roles.gaps
    assert _admitted(q, r) == []
    plan = dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["eq", "status", ["state", "T"]]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    )
    assert "scope" in violations(q, r, plan)
    decided = span_path.decide(q, _reply(plan="group entity; qualify n1(rows(p2)); report groups"), r)
    assert decided.kind != "sql" and decided.sql is None


# Anchored day windows (opt-in): composed, lowered with the compiler's day difference, admitted.


def _walk(node: object):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


@pytest.mark.parametrize("d,q,text,gap", WINDOWS)
def test_an_anchored_window_is_composed_with_its_direction_endpoints_and_bound(d, q, text, gap):
    r = binding(d)
    g = ground(q, r, windows=True)
    assert sum(b.window for b in g.bounds) == 1
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    plans = [x["typed"] for x in found.options.values()]
    assert any(any(node == gap for node in _walk(p)) for p in plans)
    assert span_path.check(q, text, r)["verdict"] == "admitted"


@pytest.mark.parametrize("d,q,text,gap", WINDOWS)
def test_a_window_with_the_wrong_direction_or_without_its_bound_is_rejected(d, q, text, gap):
    r = binding(d)
    flipped = text.replace(">", "<") if ">" in text else text.replace("<", ">")
    unbounded = text.replace(" within n1", "")
    for wrong in (flipped, unbounded):
        assert span_path.check(q, wrong, r)["verdict"] != "admitted", wrong


# Defaults stay exactly as they were.


@pytest.mark.parametrize("d,q", [*_UNWINDOWED, (ORDERED[0][0], ORDERED[0][1])])
def test_default_grounding_is_unchanged_where_no_window_is_written(d, q):
    r = binding(d)
    assert ground(q, r) == ground(q, r, windows=True)
    assert not any(b.window for b in ground(q, r).bounds)


@pytest.mark.parametrize("d,q,text,gap", WINDOWS)
def test_the_default_synthesis_baseline_reads_no_window(d, q, text, gap):
    r = binding(d)
    # By default no number is a day window: the phrase is refused or read as before.
    try:
        assert not any(b.window for b in ground(q, r).bounds)
    except ValueError:
        pass
    with pytest.raises(ValueError):
        parse(text)
    g = ground(q, r, windows=True)
    with pytest.raises(Rejected):
        precheck(g, text)
    program = parse(text, windows=True)
    assert render(program) == text
    with pytest.raises(ValueError):
        lower(g, program, d == 52)
    precheck(g, text, windows=True)
    assert lower(g, program, d == 52, windows=True)
