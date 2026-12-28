"""Verify the stress populations independently of any metric evaluation."""

from datetime import date

import pytest

from trial.holdout_requests import release, spec
from trial.product_inputs import EXTRA, _rows, fixture
from trial.related_fixture import scoped
from trial.typed_requests import TYPES


def test_standalone_sources_and_visibility():
    assert EXTRA == range(80, 88)
    installs = set()
    for d in (34, 36):
        source = release(d)
        areas = source.permitted_areas
        excluded = spec(d)["excluded"][-1]
        populations = set()
        for s in EXTRA:
            raw = _rows(d, s)
            assert raw == _rows(d, s)
            (visible,), (commands,) = fixture(d, s)
            assert visible == sorted(row for row in raw if row[7] in areas)
            assert len({row[0] for row in raw}) == len(raw) == len(visible) + 1
            assert [row[7] for row in raw if row[7] not in areas] == [excluded]
            assert all(len(row) == len(TYPES) and row[3] in dict(source.states).values() for row in raw)
            assert len({date.fromisoformat(row[2]).month for row in visible}) > 1
            base, create = commands[0]
            view, _ = commands[1]
            assert excluded in base and excluded not in view
            assert scoped(source.fields[7], areas) in view
            assert create not in installs
            installs.add(create)
            populations.add(tuple(sorted(row[5] for row in visible)))
        assert len(populations) == len(EXTRA)


@pytest.mark.parametrize("d", [34, 36])
def test_integer_bounds_even_before_scoping(d):
    for s in EXTRA:
        amounts = [row[5] for row in _rows(d, s)]
        assert all(type(x) is int and abs(x) <= 2**62 for x in amounts)
        # Bound each sign separately so every subset fits in any summation order.
        assert sum(x for x in amounts if x > 0) < 2**63
        assert sum(x for x in amounts if x < 0) >= -(2**63)
    assert {2**62, 1 - 2**62} <= {row[5] for row in _rows(d, 85)}


@pytest.mark.parametrize("d", [34, 36])
def test_one_cent_changes_at_large_totals(d):
    amounts = [[row[5] for row in fixture(d, s)[0][0]] for s in (82, 83, 84)]
    for left, right in zip(amounts[:2], amounts[1:], strict=True):
        assert [b - a for a, b in zip(left, right, strict=True)] == [0, 1, 0, 0]
    assert all(2**63 - 1_000_200 < sum(values) < 2**63 for values in amounts)


def test_ties_and_reversals():
    (parcels,), _ = fixture(34, 81)
    tied = [row for row in parcels if row[7] == parcels[0][7] and row[5] > 0]
    assert len({row[5] for row in tied}) == 1
    assert len({row[4] for row in tied}) == 4
    assert tied[2][1] > tied[3][1] and tied[2][2] > tied[3][2]
    (jobs,), _ = fixture(36, 86)
    assert {row[2][:7] for row in jobs if row[1] == 10} == {"2023-03", "2024-02", "2024-03"}
    assert {row[5] for row in jobs if row[1] == 11 and row[7] == jobs[-1][7]} == {-47, 47}


@pytest.mark.parametrize(("d", "s"), [(33, 80), (35, 80), (37, 87), (34, 79), (36, 88)])
def test_reject_other_domains_and_seeds(d, s):
    with pytest.raises(ValueError):
        fixture(d, s)
