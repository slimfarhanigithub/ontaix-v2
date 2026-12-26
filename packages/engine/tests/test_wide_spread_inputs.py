"""Verify scoped populations, integer bounds and ordering of the input rows."""

from collections import Counter
from datetime import date

import pytest

from trial.contributor_study import bank
from trial.related_fixture import scoped
from trial.typed_requests import TYPES
from trial.wide_spread_inputs import _HIDDEN, EXTRA, _rows, fixture


def test_standalone_installations_and_visibility():
    assert EXTRA == range(110, 118)
    installs = set()
    populations = set()
    for d, count in ((34, 4), (40, 5)):
        study = bank(d)
        source = study.release(d)
        areas = source.permitted_areas
        states = dict(source.states).values()
        excluded = study.spec(d)["excluded"][-1]
        assert d not in study.PAIRED and len(areas) == count
        for s in EXTRA:
            raw = _rows(d, s)
            assert raw == _rows(d, s)
            (visible,), (commands,) = fixture(d, s)
            assert visible == sorted(row for row in raw if row[7] in areas)
            assert len({row[0] for row in raw}) == len(raw) == len(visible) + 1
            assert all(len(row) == len(TYPES) and row[3] in states for row in raw)
            assert [(row[5], row[7]) for row in raw if row[7] not in areas] == [(_HIDDEN, excluded)]
            assert all(row[5] != _HIDDEN for row in visible)
            if s == 110:
                assert len(visible) == 1
            else:
                assert {row[7] for row in visible if row[1] == 10 and row[4] > 0} == set(areas)
                assert {date.fromisoformat(row[2]).month for row in visible} == {2, 3}
            base, create = commands[0]
            view, _ = commands[1]
            assert str(_HIDDEN) in base and excluded in base and excluded not in view
            assert scoped(source.fields[7], areas) in view
            installs.add(create)
            populations.add(tuple((row[1], row[4], row[5], row[7]) for row in visible))
    assert len(installs) == len(populations) == 2 * len(EXTRA)


@pytest.mark.parametrize("d", [34, 40])
def test_raw_integer_limits(d):
    limit = 2**63 - 1
    for s in EXTRA:
        quantities = Counter()
        positive = Counter()
        negative = Counter()
        for _, member, _, _, quantity, cents, _, area, _ in _rows(d, s):
            assert type(quantity) is int and quantity >= 0 and type(cents) is int
            key = member, area
            quantities[key] += quantity
            positive[key] += max(cents, 0)
            negative[key] += min(cents, 0)
            if quantity:
                # Bound both signs independently for every job at the largest scale.
                assert 2 * 10_000 * abs(cents) <= quantity * limit
        assert max(quantities.values()) <= limit
        assert max(positive.values()) <= limit
        assert min(negative.values()) >= -(2**63)
        if s == 116:
            assert max(quantities.values()) == max(positive.values()) == limit


@pytest.mark.parametrize("d", [34, 40])
def test_nonadjacent_perturbations(d):
    areas = sorted(bank(d).release(d).permitted_areas)
    for s, quantity in ((111, 4), (112, 400), (113, 40_000)):
        (visible,), _ = fixture(d, s)
        rows = [row for row in visible if row[1] == 10 and row[4] > 0]
        assert {row[4] for row in rows} == {quantity}
        changed = [areas.index(row[7]) for row in rows if row[5] % quantity]
        assert len(changed) == 2 and abs(changed[0] - changed[1]) > 1
        assert any(row[4] == 0 and row[5] != 0 for row in visible)


@pytest.mark.parametrize("d", [34, 40])
def test_repeated_days_and_dense_activity(d):
    for s in (116, 117):
        (rows,), _ = fixture(d, s)
        assert len({(row[1], row[2], row[7]) for row in rows}) < len(rows)
    (dense,), _ = fixture(d, 117)
    assert len(dense) == 420
    assert len({row[1] for row in dense}) == 13
    assert any(row[4] == 0 and row[5] != 0 for row in dense)


@pytest.mark.parametrize(("d", "s"), [(35, 110), (36, 111), (39, 117), (34, 109), (40, 118)])
def test_reject_other_domains_and_seeds(d, s):
    with pytest.raises(ValueError):
        fixture(d, s)
