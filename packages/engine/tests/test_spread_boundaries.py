"""Check scope, source literals and grouped input limits without evaluating a metric."""

from collections import Counter

import pytest

from trial.contributor_study import bank
from trial.related_fixture import scoped
from trial.spread_boundaries import _HIDDEN, EXTRA, _rows, fixture
from trial.typed_requests import TYPES


def test_standalone_sources_and_empty_views():
    assert EXTRA == range(120, 126)
    installs = set()
    for d, count in ((34, 4), (40, 5)):
        study = bank(d)
        source = study.release(d)
        states = dict(source.states).values()
        areas = source.permitted_areas
        excluded = study.spec(d)["excluded"][-1]
        assert d not in study.PAIRED and len(areas) == count
        populations = set()
        for s in EXTRA:
            raw = _rows(d, s)
            assert raw == _rows(d, s)
            (visible,), (commands,) = fixture(d, s)
            assert visible == sorted(row for row in raw if row[7] in areas)
            assert len({row[0] for row in raw}) == len(raw) == len(visible) + 1
            assert all(len(row) == len(TYPES) and row[3] in states for row in raw)
            assert [(row[5], row[7]) for row in raw if row[7] not in areas] == [(_HIDDEN, excluded)]
            assert all(row[5] != _HIDDEN for row in visible)
            if s == 120:
                assert visible == []
            else:
                assert {row[7] for row in visible} == set(areas)
            base, create = commands[0]
            view, _ = commands[1]
            assert str(_HIDDEN) in base and excluded in base and excluded not in view
            assert scoped(source.fields[7], areas) in view
            if s == 121:
                assert "BIGINT '9223372036854775807'" in base
                assert "BIGINT '-9223372036854775807'" in base
            installs.add(create)
            populations.add(tuple((row[1], row[4], row[5], row[7]) for row in visible))
        assert len(populations) == len(EXTRA)
    assert len(installs) == 2 * len(EXTRA)


@pytest.mark.parametrize("d", [34, 40])
def test_grouped_input_limits(d):
    limit = 2**63 - 1
    for s in EXTRA:
        quantities = Counter()
        positive = Counter()
        negative = Counter()
        for _, member, _, _, quantity, cents, _, area, _ in _rows(d, s):
            assert type(quantity) is int and quantity > 0
            assert type(cents) is int and abs(cents) <= limit
            key = member, area
            quantities[key] += quantity
            positive[key] += max(cents, 0)
            negative[key] += min(cents, 0)
        assert max(quantities.values()) <= limit
        assert max(positive.values()) <= limit
        assert min(negative.values()) >= -(2**63)
        if s == 123:
            assert min(negative.values()) == -(2**63)


@pytest.mark.parametrize("d", [34, 40])
def test_large_charges_at_each_area_separation(d):
    areas = sorted(bank(d).release(d).permitted_areas)
    separations = set()
    for s in (121, 122, 123, 125):
        (rows,), _ = fixture(d, s)
        large = [row for row in rows if abs(row[5]) > 2**61]
        assert len(large) == 2 and {row[5] < 0 for row in large} == {True, False}
        first, second = (areas.index(row[7]) for row in large)
        separations.add(abs(first - second))
    assert separations == set(range(1, len(areas)))


@pytest.mark.parametrize("d", [34, 40])
def test_two_distinct_member_clusters(d):
    (rows,), _ = fixture(d, 124)
    assert {row[1] for row in rows} == {10, 11}
    for member in (10, 11):
        events = [row for row in rows if row[1] == member]
        assert {row[7] for row in events} == set(bank(d).release(d).permitted_areas)
        assert {row[4] for row in events} == {2}
        assert {row[5] < 0 for row in events} == {member == 10}
        assert all(abs(row[5]) > 2**63 - 1100 for row in events)


@pytest.mark.parametrize(("d", "s"), [(35, 120), (36, 121), (39, 125), (34, 119), (40, 126)])
def test_reject_other_domains_and_seeds(d, s):
    with pytest.raises(ValueError):
        fixture(d, s)
