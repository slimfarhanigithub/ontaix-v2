"""The bounded proposal builder over the synthetic release bindings. No model, database or holdout text.

Each capability is claimed with at least two wordings from trial.synth_examples.
Every offered calculation is the output of the real grounding, builder,
checker, lowering, compiler, screen and admission; nothing is patched.
"""

import pytest

from trial import synth_build, synth_path
from trial.frame_cardinality import prepare
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact
from trial.synth_check import verify
from trial.synth_examples import BUILT, UNGROUNDED, WRITTEN
from trial.synth_ground import ground


@pytest.mark.parametrize("d,q,plan", BUILT)
def test_the_builder_offers_the_written_plan_among_a_few_verified_ones(d, q, plan):
    r = binding(d)
    offered = synth_build.build(q, r, ground(q, r))
    assert offered is not None and 1 <= len(offered) <= synth_build.MAX_SHOWN
    assert plan in [x["typed"] for x in offered]
    assert len({compact(x["typed"]) for x in offered}) == len(offered)
    g = ground(q, r)
    for x in offered:
        # Each option is exactly what its own program verifies to.
        again = verify(q, r, g, x["program"])
        assert again["typed"] == x["typed"] and again["sql"] == x["sql"]
        assert x["explanation"] == prepare(x["typed"], r).explanation


@pytest.mark.parametrize("d,q,plan", BUILT)
def test_the_builder_is_deterministic_and_bounded(d, q, plan):
    r = binding(d)
    g = ground(q, r)
    texts = synth_build.candidates(g)
    assert texts == synth_build.candidates(g)
    assert 0 < len(texts) <= synth_build.MAX_GENERATED
    found = synth_build.audit(q, r, g)
    assert found["bounded"] and [x["program"] for x in found["candidates"]] == texts
    checked = [x for x in found["candidates"] if x["verdict"] == "checked"]
    assert 0 < len(checked) <= synth_build.MAX_CHECKED


def test_more_than_the_builder_may_place_is_left_to_a_written_program():
    d, q, text, plan = WRITTEN
    r = binding(d)
    g = ground(q, r)
    assert synth_build.build(q, r, g) is None
    found = synth_path.check(q, text, r)
    assert found["verdict"] == "admitted" and found["typed"] == plan


@pytest.mark.parametrize("d,q", UNGROUNDED)
def test_unreadable_signed_ranges_and_definitions_never_ground(d, q):
    with pytest.raises(ValueError):
        ground(q, binding(d))


def test_a_signed_magnitude_is_one_bound_with_its_direction():
    g = ground(BUILT[11][1], binding(53))
    (bound,) = g.bounds
    assert (bound.op, bound.value, bound.unit) == ("lt", -100, "cents")
    # A sign of another amount stays a separate condition.
    q = "What is the total adjustment of checks with a negative adjustment and more than 10 readings?"
    signs = ground(q, binding(53)).bounds
    assert [(b.op, b.value, b.unit) for b in signs] == [("lt", 0, "cents"), ("gt", 10, "units")]


def test_a_defined_term_is_one_value_and_never_an_unread_word():
    g = ground(BUILT[12][1], binding(51))
    defined = [v for v in g.values if v.kind == "defined"]
    assert len(defined) == 1 and defined[0].test == ["gt", "cents", 5000]
    assert "costly" not in g.tokens and "means" not in g.tokens
