"""Preserve original scores and force the wider calculation beyond adjacent location pairs."""

import pytest

from trial import exact_spread_study as study
from trial.spread_study import target as previous


def test_complete_schedule():
    inputs = list(study.populations())
    assert len(inputs) == len({(d, s) for d, s, _ in inputs}) == 83
    assert {d for d, s, f in inputs} == set(range(34, 41))
    assert sum(d == 36 for d, s, f in inputs) == 43
    assert all(len(study.plans(d)) == 6 for d in range(34, 41))


@pytest.mark.parametrize("d,s", [(d, s) for d, s, _ in study.populations()])
def test_each_exact_target_has_two_references(d, s):
    targets = study.targets(d, s)
    if d == 36:
        assert targets == {100: previous(s)}
    else:
        assert set(targets) == {1, 100, 10000}
    assert all(type(n) is int and n >= 0 for n in targets.values())


@pytest.mark.parametrize("d", [34, 40])
def test_signed_integer_contracts(d):
    assert set(study.targets(d, 120).values()) == {0}
    assert study.targets(d, 121)[1] == 2 * (2**63 - 1)
    assert study.targets(d, 121)[10000] == 20000 * (2**63 - 1)
    assert study.targets(d, 122)[1] == 2**63 - 1
    assert study.targets(d, 123)[1] == 2**63
    assert study.targets(d, 124)[1] == 2
    assert study.targets(d, 125)[1] == 2**63


@pytest.mark.parametrize("d", [34, 40])
def test_farthest_and_nonadjacent_pairs(d):
    assert [study.targets(d, s)[k] for s, k in zip((111, 112, 113), (1, 100, 10000), strict=True)] == [
        1,
        1,
        1,
    ]
    unit = 1 if d == 34 else 10000
    assert [study.targets(d, s)[unit] for s in (114, 115)] == [0, 1]


def test_rounding_when_the_whole_part_is_zero():
    for k in (1, 100, 10000):
        for sign in (-1, 1):
            for a, b in (("x", "y"), ("y", "x")):
                rows = [(1, 1, None, None, 2 * k, sign, None, a), (2, 1, None, None, 1, 0, None, b)]
                assert study.rational(rows, k) == study.pairwise(rows, k) == 1
