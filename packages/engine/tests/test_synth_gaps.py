"""Missing business facts, unsupported calculations, context, and empty counts in scope.

Questions are invented for QA over the synthetic release bindings. Routing,
grounding and decisions come from the real modules; nothing is patched.
"""

import pytest

from trial import frame_path, stage_path, synth_build, synth_path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact
from trial.synth_ground import ground, unknown_spans

FACTS = (
    # A connector between the population and the fact hides nothing.
    (52, "Count work orders with a warranty.", "warranty"),
    (53, "Count weather stations with a backup generator.", "backup generator"),
    (51, "How many fabric batches were organic?", "organic"),
    (51, "Count organic fabric batches.", "organic"),
    (52, "How many work orders without a permit had a Cancelled operation?", "permit"),
)
CALCULATIONS = (
    # The head of a released amount is an operation on it, never a missing fact.
    (51, "What is the dye cost variance?", "variance"),
    (51, "What is the dye cost standard deviation?", "standard deviation"),
    (51, "What is the variance of dye cost in cents?", "variance"),
)
EMPTY_IN_SCOPE = dict(
    grain="parent", rollup={"v0": ["count"]}, steps=[["filter", ["eq", "v0", 0]]], result=["count"]
)
SCOPED_ZERO = (
    "How many work orders had zero visible operations?",
    "How many work orders had no visible operations?",
    "How many work orders had no operations at approved workshops?",
)


def _reply(**obj) -> dict:
    return payload(compact(obj))


@pytest.mark.parametrize("d,q,name", FACTS)
def test_a_connected_unread_qualifier_is_a_missing_fact(d, q, name):
    r = binding(d)
    assert (name, True) in unknown_spans(q, r)
    found = synth_path.decide(q, _reply(missing=name), r)
    if synth_path.kind(q, r) == "abstain":
        assert found.kind == "gap" and found.missing == (name,) and found.sql is None
        assert synth_path.decide(q, _reply(skip=True), r).kind == "blocked"
    else:
        assert found == stage_path.decide(q, _reply(missing=name), r)


@pytest.mark.parametrize("d,q,name", CALCULATIONS)
def test_an_unsupported_calculation_is_never_a_missing_fact(d, q, name):
    r = binding(d)
    assert (name, False) in unknown_spans(q, r)
    if synth_path.kind(q, r) == "abstain":
        body = synth_path.request(q, r)
        assert [b["properties"] for b in body["response_schema"]["oneOf"]] == [{"skip": {"const": True}}]
        found = synth_path.decide(q, _reply(missing=name), r)
        assert found.kind == "invalid" and not found.missing and found.sql is None
        found = synth_path.decide(q, _reply(skip=True), r)
        assert found.kind == "blocked" and not found.attempted
    else:
        reply = _reply(missing=name)
        assert synth_path.decide(q, reply, r) == stage_path.decide(q, reply, r)


def test_an_earlier_named_missing_fact_keeps_the_earlier_wire():
    for d, q, _ in (*FACTS, *CALCULATIONS):
        r = binding(d)
        if frame_path.unresolved(q, r):
            assert synth_path.kind(q, r) is None
            assert synth_path.request(q, r) == stage_path.request(q, r)


def test_context_is_never_offered_as_a_missing_fact():
    spans = unknown_spans("How many fabric batches had a Tinted treatment, roughly speaking?", binding(51))
    assert spans == [("roughly speaking", False)]


@pytest.mark.parametrize("q", SCOPED_ZERO)
def test_an_empty_count_after_a_scope_adjective_is_a_zero_count(q):
    r = binding(52)
    g = ground(q, r)
    (bound,) = g.bounds
    assert (bound.op, bound.value, bound.unit) == ("eq", 0, "rows")
    found = synth_path.check(q, "group entity; qualify n1(rows); report groups", r)
    assert found["verdict"] == "admitted" and found["typed"] == EMPTY_IN_SCOPE
    offered = synth_build.build(q, r, g)
    assert offered is not None and EMPTY_IN_SCOPE in [x["typed"] for x in offered]


@pytest.mark.parametrize(
    "d,q",
    [
        # A scope adjective anywhere but before the noun it restates stays unread.
        (52, "How many work orders were visible?"),
        # The release scope names approved workshops, not approved work orders.
        (52, "How many approved work orders had a Cancelled operation?"),
    ],
)
def test_scope_adjectives_stay_closed_elsewhere(d, q):
    with pytest.raises(ValueError):
        ground(q, binding(d))


def test_an_empty_child_count_is_never_lowered_where_entities_are_only_known_through_rows():
    q = "How many fabric batches had no visible treatments?"
    found = synth_path.check(q, "group entity; qualify n1(rows); report groups", binding(51))
    assert found["verdict"] == "rejected at lower"
