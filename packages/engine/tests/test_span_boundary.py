"""Clause boundaries without trusted punctuation, on the frame and on every public wire.

Questions are invented for QA over the synthetic release bindings, in three released domains.
A leading population clause ends where the head proves its own start (a wh-word over closed head
words, or an opening cue), with or without a comma; a comma before a trailing population only
ends the head. A missing mark never waives an obligation: the same conditions, the same programs
and the same scope proof apply. Where no boundary is proven, the roles are unread and no plan
proves its obligations, so none is admitted. Nothing is patched.
"""

from itertools import product

import pytest

from trial import span_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_examples import (
    LEAK,
    NO_BOUNDARY,
    PUNCTUATION,
    RIDGE,
    SCOPE_CASES,
    TWO_ASKS,
    UNPUNCTUATED,
    scope_correct,
    scope_plan,
)
from trial.span_guard import violations
from trial.span_scope import equivalent, verdict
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


def _admitted(q: str, r) -> list[dict]:
    """Every reviewed plan program() returns for any enumerable reply of the public request."""
    out = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if "skip" in props or "missing" in props:
            continue
        for obj in _values(props):
            chosen = span_path.program(q, _reply(**obj), r)
            if chosen is not None:
                out.append(chosen)
    return out


def _wrong(case: tuple) -> list[dict]:
    _, _, _, qbase, rbase, sep, _, agg = case
    correct = scope_correct(case)
    plans = [
        scope_plan(qbase, rbase, sep, on_q, on_r, pre, agg)
        for on_q, on_r, pre in product((False, True), repeat=3)
    ]
    return [p for p in plans if not equivalent(p, correct)]


def _typed(found) -> list:
    return sorted((x["typed"] for x in found.options.values()), key=repr)


# The frame: the same reading with or without the mark.


@pytest.mark.parametrize("i,q", PUNCTUATION)
def test_the_frame_reads_the_same_clauses_whatever_the_punctuation(i, q):
    d, original, text, *_ = SCOPE_CASES[i]
    r = binding(d)
    here, there = verdict(q, r), verdict(original, r)
    assert here.kind == "frame" and here.grouped
    assert (here.qualify, here.reported, here.shared) == (there.qualify, there.reported, there.shared)
    assert span_path.audit(q, r)["frame"] == span_path.audit(original, r)["frame"]
    assert _typed(compose(q, r)) == _typed(compose(original, r))
    assert span_path.check(q, text, r)["verdict"] == "admitted"


@pytest.mark.parametrize("d,original,q", UNPUNCTUATED)
def test_other_families_read_the_same_without_their_separating_mark(d, original, q):
    r = binding(d)
    found = span_path.audit(q, r)
    assert found["stage"] == "composed"
    assert found["frame"] == span_path.audit(original, r)["frame"]
    assert _typed(compose(q, r)) == _typed(compose(original, r))
    # Every span names its role and evidence, and the head names how its start was proven.
    roles = [s["role"] for s in found["spans"]]
    assert "head" in roles and "population" in roles and "condition" in roles
    assert all(s["evidence"] for s in found["spans"])


def test_the_head_evidence_records_a_boundary_proven_without_a_mark():
    d, q = 53, PUNCTUATION[1][1]
    spans = span_path.audit(q, binding(d))["spans"]
    heads = [s for s in spans if s["role"] == "head"]
    assert len(heads) == 1 and "without a clause mark" in heads[0]["evidence"]
    assert heads[0]["text"].startswith("how many")
    assert not any(s["role"] == "punct" and s["text"] == "," for s in spans)


# The public wires: the correct placement is reachable, a wrong one never is.


@pytest.mark.parametrize("i,q", PUNCTUATION)
def test_every_public_wire_keeps_the_scope_proof_without_the_mark(i, q):
    case = SCOPE_CASES[i]
    d = case[0]
    r = binding(d)
    correct = scope_correct(case)
    wrong = _wrong(case)
    assert len(wrong) == 7
    admitted = _admitted(q, r)
    reachable = [x["typed"] for x in admitted]
    # The choice wire offers the correct plan, and nothing it admits is a wrong placement.
    assert any(equivalent(p, correct) for p in reachable)
    assert not any(equivalent(p, w) for p in reachable for w in wrong)
    assert all(violations(q, r, p) == () for p in reachable)
    # Roles: a span option names the frame it came from, the same frame as the punctuated question.
    frame = span_path.audit(case[1], r)["frame"]
    for chosen in admitted:
        roles = chosen.get("roles") or {}
        if chosen.get("mode") == "span" and roles.get("source") == "span":
            assert roles["frame"] == frame
    # Every wrong placement is blocked by the guard on any wire that would reuse it.
    for plan in wrong:
        assert "scope" in violations(q, r, plan)


@pytest.mark.parametrize("i,q", PUNCTUATION)
def test_a_written_wrong_placement_is_never_admitted_without_the_mark(i, q):
    case = SCOPE_CASES[i]
    d, _, text, *_ = case
    r = binding(d)
    assert span_path.check(q, text, r)["verdict"] == "admitted"
    for plan in _wrong(case):
        assert "scope" in violations(q, r, plan)
    # The written route: a program moving the separate value is an attempt, never an answer.
    side = case[6]
    moved = "group entity; qualify n1(rows(p1 and p2)); report rows(p1)"
    if side == "qualify":
        moved = "group entity; qualify n1(rows(p1)); report rows(p1 and p2)"
    if case[7] == "cents":
        moved = moved.replace("report rows(", "report sum(cents,")
    if i == 2:
        moved = "group entity; qualify n1(rows(p3 and p2)); report rows(p1)"
    found = span_path.check(q, moved, r)
    assert found["verdict"] != "admitted" and "typed" not in found
    reply = _reply(plan=moved)
    decided = span_path.decide(q, reply, r)
    assert decided.kind != "sql" and decided.sql is None and decided.attempted
    assert span_path.program(q, reply, r) is None


# No proven boundary: the roles are unread, so no plan proves its obligations.


@pytest.mark.parametrize("d,q", [*NO_BOUNDARY, *TWO_ASKS])
def test_an_unproven_boundary_is_named_and_binds_every_plan(d, q):
    r = binding(d)
    found = verdict(q, r)
    assert found.kind == "unknown" and found.reason == "clause-boundary"
    audited = span_path.audit(q, r)
    assert audited["frame"] is None and audited["reason"] == "frame:clause-boundary"
    assert audited["roles"]["qualified"] and "clause-boundary" in audited["roles"]["gaps"]
    # A per-entity grouping alone never passes, and nothing re-runs a builder to judge a plan.
    grouped = scope_plan(LEAK, LEAK, RIDGE, True, False, False, "count")
    for plan in (grouped, scope_plan(LEAK, LEAK, RIDGE, False, True, True, "count")):
        broken = violations(q, r, plan)
        assert "scope" in broken and "role:clause-boundary" in broken


@pytest.mark.parametrize("d,q", [*NO_BOUNDARY, *TWO_ASKS])
def test_an_unproven_boundary_admits_no_plan_publicly(d, q):
    r = binding(d)
    assert _admitted(q, r) == []
    for text in (
        "group entity; qualify n1(rows(p1)); report sum(cents,p2)",
        "keep p2; group entity; qualify n1(rows(p1)); report sum(cents)",
    ):
        reply = _reply(plan=text)
        decided = span_path.decide(q, reply, r)
        assert decided.kind != "sql" and decided.sql is None
        assert span_path.program(q, reply, r) is None
