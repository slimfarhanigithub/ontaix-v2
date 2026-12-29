"""An audited share must include the first event or entity that reaches it."""

from collections import Counter

import pytest

from trial import product_study as study
from trial.product_inputs import EXTRA, fixture


@pytest.mark.parametrize("d", (34, 36))
@pytest.mark.parametrize("s", EXTRA)
def test_supported_targets(d, s):
    data, _ = fixture(d, s)
    assert study.targets(d, s) == study.REFS[d](*data)[study.POSITION[d]]


def test_overflow_in_the_old_reference_does_not_decide_the_answer():
    inputs, _ = fixture(36, 82)
    assert study.relational(36, inputs[0], exact=False) == 2
    assert [study.targets(36, s) for s in (82, 83, 84)] == [3, 2, 2]
    assert [study.targets(34, s) for s in (82, 83, 84)] == [62, 19, 19]


def test_populations_and_attempts():
    entries = list(study.populations())
    assert len(entries) == len({(d, s) for d, s, _ in entries}) == 70
    assert Counter(d for d, _, _ in entries) == {34: 35, 36: 35}
    for d, expected in [(34, 4), (36, 3)]:
        plans = study.plans(d)
        assert len(plans) == expected + 3
        assert all(study.screen(q, d) is None for q in plans.values())
        key = f"{d}-{study.POSITION[d]:02}-llamaindex-first"
        assert plans[key + "-before"] != plans[key]


def test_all_earlier_targets_are_unchanged():
    from trial.calendar_study import SEEDS
    from trial.calendar_study import targets as prior

    for d, i in study.POSITION.items():
        for s in SEEDS:
            assert study.targets(d, s) == prior(d, s)[i]


@pytest.mark.parametrize("d,s", [(d, s) for d, s, _ in study.populations()])
def test_quantity_sign_controls_cover_every_row(d, s):
    fn = next(f for domain, seed, f in study.populations() if (domain, seed) == (d, s))
    assert sum(study.signs(d, s).values()) == sum(r[4] for r in fn(d, s)[0][0])
