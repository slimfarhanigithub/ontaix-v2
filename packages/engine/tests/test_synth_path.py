"""The opt-in synthesis wire. No model, database or holdout text.

Questions are invented for QA over the synthetic release bindings. Routing,
grounding, checking, lowering, compiling, screening and admission are never
patched: every outcome comes from the real modules for the binding under test.
"""

import pytest

from trial import stage_path, synth_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact
from trial.synth_examples import ADMITTED
from trial.synth_ground import ground, meanings
from trial.synth_program import MAX_TEXT, PATTERN

# Shapes no earlier path reads: a peak over groups, a temporal order within
# each entity, a peak over calendar days.
ROUTED = [ADMITTED[6], ADMITTED[7], ADMITTED[8]]
PEAK = ADMITTED[6]
AFTER = ADMITTED[7]

STAGED = (
    "For fabric batches whose Tinted treatments cost more than 5000 cents in total, "
    "how many treatments were Rinsed?"
)
KNOWN = "For Tinted treatments at Lichen, what is the total dye cost?"
COMPOSED = (
    "For fabric batches that logged at least 2 Tinted treatments, "
    "sum the dye cost across all their treatments."
)
OUTSIDE = "How many Tinted treatments happened at woad dye house?"
COMPARE = "how many fabric batches had more Tinted treatments than Rinsed treatments?"


def _plan(text: str) -> dict:
    return payload(compact(dict(plan=text)))


def _same(call, *args):
    try:
        return ("ok", call(*args))
    except ValueError:
        return ("raised", None)


@pytest.mark.parametrize("d,q,text,plan,cross", ROUTED)
def test_request_is_one_constrained_program_or_skip(d, q, text, plan, cross):
    r = binding(d)
    assert synth_path.route(q, r) == "synth"
    body = synth_path.request(q, r)
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    program, skip = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    assert program["required"] == ["plan"] and program["additionalProperties"] is False
    assert program["properties"]["plan"]["maxLength"] == MAX_TEXT
    assert program["properties"]["plan"]["pattern"] == PATTERN
    content = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert content.endswith("Business question\n" + q)
    for line in meanings(ground(q, r)):
        assert line in content
    assert "SELECT " not in compact(body)
    assert synth_path.request(q, r) == body


@pytest.mark.parametrize("d,q,text,plan,cross", ROUTED)
def test_a_checked_program_is_admitted_with_its_exact_plan(d, q, text, plan, cross):
    r = binding(d)
    found = synth_path.decide(q, _plan(text), r)
    assert found.kind == "sql" and found.attempted and found.sql and not found.missing
    chosen = synth_path.program(q, _plan(text), r)
    assert chosen is not None
    assert set(chosen) == {"mode", "typed", "report", "roles", "explanation", "sql"}
    assert chosen["mode"] == "synth" and chosen["typed"] == plan
    assert chosen["sql"] == widened(plan, r)
    assert chosen["explanation"] == prepare(plan, r).explanation
    assert chosen["roles"]["program"] == text
    assert chosen["roles"]["binding"] == synth_path.binding(q, r, plan)
    # Spacing does not change the admitted plan.
    spaced = text.replace(";", " ;").replace("(", "( ")
    respaced = synth_path.program(q, _plan(spaced), r)
    assert respaced is not None and respaced["typed"] == plan


def test_skip_is_the_neutral_abstention():
    d, q = PEAK[0], PEAK[1]
    r = binding(d)
    found = synth_path.decide(q, payload(compact(dict(skip=True))), r)
    assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
    assert synth_path.program(q, payload(compact(dict(skip=True))), r) is None


def test_invalid_replies_never_reach_planning():
    d, q, text = PEAK[0], PEAK[1], PEAK[2]
    r = binding(d)
    for reply in (
        dict(plan="report rows"),
        dict(plan="group entity; qualify n1(rows(p1)); report sum(cents)"),
        dict(plan=text.upper()),
        dict(plan=" " + text),
        dict(plan=[text]),
        dict(plan=text, skip=True),
        dict(skip=False),
        dict(choice="0" * 16),
        dict(compose=dict(result="rows")),
        dict(missing="none"),
        dict(sql="SELECT 1"),
    ):
        found = synth_path.decide(q, payload(compact(reply)), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
        assert synth_path.program(q, payload(compact(reply)), r) is None
    assert synth_path.decide(q, _plan("report rows"), r).attempted
    assert synth_path.decide(q, payload(compact(dict(answer=229645))), r).attempted


def test_a_program_cannot_bind_a_changed_request():
    r = binding(53)
    found = synth_path.decide(AFTER[1], _plan(PEAK[2]), r)
    assert found.kind == "invalid" and found.sql is None


def test_untrusted_metadata_and_side_channels_are_incomplete():
    d, q, text = PEAK[0], PEAK[1], PEAK[2]
    r = binding(d)
    outside = _plan(text)
    outside["plan"] = text
    reasoning = _plan(text)
    reasoning["choices"][0]["message"]["reasoning_content"] = "the peak"
    nested = _plan(text)
    nested["choices"][0]["plan"] = text
    for reply in (outside, reasoning, nested):
        found = synth_path.decide(q, reply, r)
        assert found.kind == "incomplete" and found.sql is None, reply
        assert synth_path.program(q, reply, r) is None


@pytest.mark.parametrize("q", [STAGED, KNOWN, COMPOSED])
def test_earlier_paths_are_preserved(q):
    r = binding(51)
    assert synth_path.route(q, r) == stage_path.route(q, r)
    assert synth_path.request(q, r) == stage_path.request(q, r)
    for reply in (
        payload(compact(dict(skip=True))),
        payload(compact(dict(report="total dye cost cents", roles=dict(scope="as described")))),
    ):
        assert synth_path.decide(q, reply, r) == stage_path.decide(q, reply, r)
        assert synth_path.program(q, reply, r) == stage_path.program(q, reply, r)
    # Outside the synthesis route a program reply is decided by the earlier path alone.
    reply = payload(compact(dict(plan="report sum(cents)")))
    assert synth_path.decide(q, reply, r) == stage_path.decide(q, reply, r)


def test_outside_the_release_keeps_the_previous_refusal():
    r = binding(51)
    assert synth_path.route(OUTSIDE, r) == "outside"
    with pytest.raises(ValueError):
        synth_path.request(OUTSIDE, r)
    reply = payload(compact(dict(skip=True)))
    assert synth_path.decide(OUTSIDE, reply, r) == stage_path.decide(OUTSIDE, reply, r)


@pytest.mark.parametrize("prefix", ["For this quarter, ", "For our priority customers, "])
def test_unprovable_qualifiers_keep_the_skip_only_request(prefix):
    r = binding(51)
    q = prefix + COMPARE
    assert synth_path.route(q, r) == "refused"
    assert synth_path.request(q, r) == stage_path.request(q, r)
    for reply in (dict(skip=True), dict(plan="group entity; qualify rows(p1)>rows(p2); report groups")):
        wire = payload(compact(reply))
        assert synth_path.decide(q, wire, r) == stage_path.decide(q, wire, r)
        assert synth_path.program(q, wire, r) is None


def test_unreleased_wording_keeps_the_previous_wire():
    r = binding(52)
    q = "How many urgent work orders had a Cancelled operation?"
    assert synth_path.route(q, r) == "prior"
    assert _same(synth_path.request, q, r) == _same(stage_path.request, q, r)


def test_audit_is_deterministic_and_names_the_route():
    d, q = PEAK[0], PEAK[1]
    r = binding(d)
    first = synth_path.audit(q, r)
    assert first == synth_path.audit(q, r)
    assert first["route"] == "synth" and first["grounded"] and first["head"] == "cents"
    assert first["meanings"] == ["p1: diagnosis code is Drift", "n1: >= 2 (rows)"]
    assert 0 < first["bytes"] <= 8400
    assert synth_path.audit(KNOWN, binding(51))["route"] == "prior"
