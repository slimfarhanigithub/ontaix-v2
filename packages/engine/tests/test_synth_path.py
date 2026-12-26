"""The opt-in synthesis wire. No model, database or holdout text.

Questions are invented for QA over the synthetic release bindings. Routing,
grounding, building, checking, lowering, compiling, screening and admission
are never patched: every outcome comes from the real modules for the binding
under test.
"""

import pytest

from trial import compose_review, frame_path, stage_path, synth_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.grounded_five import _locked
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact
from trial.synth_examples import ABSTAINED, ADMITTED, WRITTEN
from trial.synth_ground import ground, meanings
from trial.synth_program import MAX_TEXT, PATTERN

# Shapes no earlier path reads, each with a bounded set of verified calculations:
# a peak over groups, a temporal order within each entity, a peak over calendar days.
BUILT = [ADMITTED[6], ADMITTED[7], ADMITTED[8]]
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


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _same(call, *args):
    try:
        return ("ok", call(*args))
    except ValueError:
        return ("raised", None)


def _options(body: dict) -> list[str]:
    choice, skip = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    return choice["properties"]["choice"]["enum"]


def _bounded(body: dict) -> None:
    assert set(body) == {"messages", "response_schema"}
    assert len(compact(body).encode()) <= 8400
    assert len(compact(_locked(body)).encode()) <= 8500
    assert "SELECT " not in compact(body)


@pytest.mark.parametrize("d,q,text,plan,cross", BUILT)
def test_a_bounded_set_of_verified_calculations_is_offered_before_any_program(d, q, text, plan, cross):
    r = binding(d)
    assert synth_path.route(q, r) == "synth" and synth_path.kind(q, r) == "options"
    body = synth_path.request(q, r)
    _bounded(body)
    ids = _options(body)
    assert 1 <= len(ids) <= 6 and ids == sorted(ids)
    assert compose_review._identity(q, r, plan) in ids
    content = body["messages"][0]["content"] + body["messages"][-1]["content"]
    assert content.endswith("Business question\n" + q)
    assert prepare(plan, r).explanation in content
    assert synth_path.request(q, r) == body
    found = synth_path.audit(q, r)
    assert found["kind"] == "options" and sorted(found["options"]) == ids


@pytest.mark.parametrize("d,q,text,plan,cross", BUILT)
def test_a_chosen_calculation_is_admitted_with_its_exact_plan(d, q, text, plan, cross):
    r = binding(d)
    digest = compose_review._identity(q, r, plan)
    found = synth_path.decide(q, _reply(choice=digest), r)
    assert found.kind == "sql" and found.attempted and found.sql and not found.missing
    chosen = synth_path.program(q, _reply(choice=digest), r)
    assert chosen is not None
    assert set(chosen) == {"mode", "typed", "report", "roles", "explanation", "sql"}
    assert chosen["mode"] == "synth" and chosen["typed"] == plan
    assert chosen["sql"] == widened(plan, r)
    assert chosen["explanation"] == prepare(plan, r).explanation
    assert chosen["roles"]["source"] == "built" and chosen["roles"]["binding"] == digest
    # The audited program of that option verifies to the same plan.
    assert synth_path.check(q, chosen["roles"]["program"], r)["typed"] == plan


def test_with_options_a_written_program_is_outside_the_grammar():
    d, q, text = PEAK[0], PEAK[1], PEAK[2]
    r = binding(d)
    found = synth_path.decide(q, _reply(plan=text), r)
    assert found.kind == "invalid" and found.sql is None and found.attempted
    assert synth_path.program(q, _reply(plan=text), r) is None


def test_skip_is_the_neutral_abstention():
    for d, q in ((PEAK[0], PEAK[1]), WRITTEN[:2]):
        r = binding(d)
        found = synth_path.decide(q, _reply(skip=True), r)
        assert found.kind == "blocked" and not found.attempted and found.sql is None and not found.missing
        assert synth_path.program(q, _reply(skip=True), r) is None


def test_invalid_choices_never_reach_planning():
    d, q, _, plan, _ = PEAK
    r = binding(d)
    digest = compose_review._identity(q, r, plan)
    for reply in (
        dict(choice="0" * 16),
        dict(choice=digest.upper()),
        dict(choice=digest, skip=True),
        dict(skip=False),
        dict(compose=dict(result="rows")),
        dict(missing="none"),
        dict(sql="SELECT 1"),
    ):
        found = synth_path.decide(q, _reply(**reply), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
        assert synth_path.program(q, _reply(**reply), r) is None
    assert synth_path.decide(q, _reply(answer=229645), r).attempted


def test_an_option_cannot_bind_a_changed_request():
    r = binding(53)
    old = compose_review._identity(PEAK[1], r, PEAK[3])
    found = synth_path.decide(AFTER[1], _reply(choice=old), r)
    assert found.kind == "invalid" and found.sql is None


def test_untrusted_metadata_and_side_channels_are_incomplete():
    d, q, _, plan, _ = PEAK
    r = binding(d)
    digest = compose_review._identity(q, r, plan)
    outside = _reply(choice=digest)
    outside["choice"] = digest
    reasoning = _reply(choice=digest)
    reasoning["choices"][0]["message"]["reasoning_content"] = "the peak"
    nested = _reply(choice=digest)
    nested["choices"][0]["choice"] = digest
    for reply in (outside, reasoning, nested):
        found = synth_path.decide(q, reply, r)
        assert found.kind == "incomplete" and found.sql is None, reply
        assert synth_path.program(q, reply, r) is None


def test_without_a_bounded_set_one_program_is_written_over_numbered_meanings():
    d, q, text, plan = WRITTEN
    r = binding(d)
    assert synth_path.route(q, r) == "synth" and synth_path.kind(q, r) == "program"
    body = synth_path.request(q, r)
    _bounded(body)
    program, skip = body["response_schema"]["oneOf"]
    assert skip["properties"] == {"skip": {"const": True}}
    assert program["required"] == ["plan"] and program["additionalProperties"] is False
    assert program["properties"]["plan"]["maxLength"] == MAX_TEXT
    assert program["properties"]["plan"]["pattern"] == PATTERN
    content = body["messages"][0]["content"] + body["messages"][-1]["content"]
    for line in meanings(ground(q, r)):
        assert line in content
    found = synth_path.decide(q, _reply(plan=text), r)
    assert found.kind == "sql" and found.attempted and found.sql
    chosen = synth_path.program(q, _reply(plan=text), r)
    assert chosen is not None and chosen["typed"] == plan and chosen["roles"]["source"] == "written"
    spaced = synth_path.program(q, _reply(plan=text.replace(";", " ;").replace("(", "( ")), r)
    assert spaced is not None and spaced["typed"] == plan
    for reply in (
        dict(plan="report rows"),
        dict(plan=text.upper()),
        dict(plan=[text]),
        dict(choice="0" * 16),
    ):
        found = synth_path.decide(q, _reply(**reply), r)
        assert found.kind == "invalid" and found.sql is None, reply


@pytest.mark.parametrize("d,q,names", ABSTAINED)
def test_unread_wording_offers_only_its_own_qualifying_spans_or_skip(d, q, names):
    r = binding(d)
    if frame_path.unresolved(q, r):
        # An earlier named missing fact keeps the earlier wire.
        assert synth_path.route(q, r) == stage_path.route(q, r)
        assert _same(synth_path.request, q, r) == _same(stage_path.request, q, r)
        return
    assert synth_path.route(q, r) == "synth" and synth_path.kind(q, r) == "abstain"
    body = synth_path.request(q, r)
    _bounded(body)
    branches = body["response_schema"]["oneOf"]
    assert branches[-1]["properties"] == {"skip": {"const": True}}
    if names:
        assert branches[0]["properties"]["missing"]["enum"] == names
        found = synth_path.decide(q, _reply(missing=names[0]), r)
        assert found.kind == "gap" and found.missing == (names[0],) and found.sql is None
    else:
        assert len(branches) == 1
    found = synth_path.decide(q, _reply(skip=True), r)
    assert found.kind == "blocked" and not found.attempted
    for reply in (dict(missing="dye cost"), dict(missing=""), dict(plan="report rows")):
        found = synth_path.decide(q, _reply(**reply), r)
        assert found.kind == "invalid" and found.sql is None and not found.missing, reply
    assert synth_path.program(q, _reply(skip=True), r) is None


@pytest.mark.parametrize("q", [STAGED, KNOWN, COMPOSED])
def test_earlier_paths_are_preserved(q):
    r = binding(51)
    assert synth_path.route(q, r) == stage_path.route(q, r)
    assert synth_path.kind(q, r) is None
    assert synth_path.request(q, r) == stage_path.request(q, r)
    for reply in (
        _reply(skip=True),
        _reply(report="total dye cost cents", roles=dict(scope="as described")),
    ):
        assert synth_path.decide(q, reply, r) == stage_path.decide(q, reply, r)
        assert synth_path.program(q, reply, r) == stage_path.program(q, reply, r)
    # Outside the synthesis route a program reply is decided by the earlier path alone.
    reply = _reply(plan="report sum(cents)")
    assert synth_path.decide(q, reply, r) == stage_path.decide(q, reply, r)


def test_outside_the_release_keeps_the_previous_refusal():
    r = binding(51)
    assert synth_path.route(OUTSIDE, r) == "outside"
    with pytest.raises(ValueError):
        synth_path.request(OUTSIDE, r)
    reply = _reply(skip=True)
    assert synth_path.decide(OUTSIDE, reply, r) == stage_path.decide(OUTSIDE, reply, r)


@pytest.mark.parametrize("prefix", ["For this quarter, ", "For our priority customers, "])
def test_unprovable_qualifiers_keep_the_skip_only_request(prefix):
    r = binding(51)
    q = prefix + COMPARE
    assert synth_path.route(q, r) == "refused"
    assert synth_path.request(q, r) == stage_path.request(q, r)
    for reply in (dict(skip=True), dict(plan="group entity; qualify rows(p1)>rows(p2); report groups")):
        wire = _reply(**reply)
        assert synth_path.decide(q, wire, r) == stage_path.decide(q, wire, r)
        assert synth_path.program(q, wire, r) is None


def test_audit_is_deterministic_and_names_the_route():
    d, q = PEAK[0], PEAK[1]
    r = binding(d)
    first = synth_path.audit(q, r)
    assert first == synth_path.audit(q, r)
    assert first["route"] == "synth" and first["grounded"] and first["head"] == "cents"
    assert first["meanings"] == ["p1: diagnosis code is Drift", "n1: >= 2 (rows)"]
    assert 0 < first["bytes"] <= 8400
    assert first["builder"]["bounded"]
    assert synth_path.audit(KNOWN, binding(51))["route"] == "prior"
