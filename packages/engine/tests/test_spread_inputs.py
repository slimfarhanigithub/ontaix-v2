"""Check the shape, visibility and numeric bounds of the meter job populations."""

from collections import Counter
from datetime import date

import pytest

from trial.holdout_requests import release, spec
from trial.related_fixture import scoped
from trial.spread_inputs import _HIDDEN, EXTRA, _rows, fixture
from trial.typed_requests import TYPES


def test_standalone_meter_installations():
    assert EXTRA == range(90, 106)
    source = release(36)
    areas = source.permitted_areas
    states = dict(source.states).values()
    excluded = spec(36)["excluded"][-1]
    installs = set()
    populations = set()
    for s in EXTRA:
        raw = _rows(36, s)
        assert raw == _rows(36, s)
        (visible,), (commands,) = fixture(36, s)
        assert visible == sorted(row for row in raw if row[7] in areas)
        assert len({row[0] for row in raw}) == len(raw) == len(visible) + 1
        assert all(len(row) == len(TYPES) and row[3] in states for row in raw)
        assert {date.fromisoformat(row[2]).year for row in visible} == {2024, 2025}
        assert [(row[5], row[7]) for row in raw if row[7] not in areas] == [(_HIDDEN, excluded)]
        assert all(row[5] != _HIDDEN for row in visible)
        base = " ".join(q for q, _ in commands[:-3])
        create = tuple(extra for _, extra in commands[:-3])
        assert len(create) == (2 if s == 105 else 1)
        view, _ = commands[-3]
        assert excluded in base and str(_HIDDEN) in base and excluded not in view
        assert scoped(source.fields[7], areas) in view
        installs.add(create)
        populations.add(tuple((row[1], row[4], row[5], row[7]) for row in visible))
    assert len(installs) == len(populations) == len(EXTRA)


def test_raw_integer_limits():
    limit = 2**63 - 1
    for s in EXTRA:
        durations = Counter()
        positive = Counter()
        negative = Counter()
        for _, meter, _, _, minutes, cents, _, depot, _ in _rows(36, s):
            assert type(minutes) is int and minutes >= 0
            assert type(cents) is int
            key = meter, depot
            durations[key] += minutes
            positive[key] += max(cents, 0)
            negative[key] += min(cents, 0)
            # A bound on every job also bounds all duration-weighted averages.
            if minutes:
                assert 200 * abs(cents) <= minutes * limit
        assert max(durations.values()) <= limit
        assert max(positive.values()) <= limit
        assert min(negative.values()) >= -(2**63)
        if s == 100:
            assert max(durations.values()) == max(positive.values()) == limit


@pytest.mark.parametrize("middle", [93, 96])
def test_single_cent_changes(middle):
    samples = [fixture(36, s)[0][0] for s in range(middle - 1, middle + 2)]
    for left, right in zip(samples[:2], samples[1:], strict=True):
        assert [row[4] for row in left] == [row[4] for row in right]
        assert sum(abs(a[5] - b[5]) for a, b in zip(left, right, strict=True)) == 1


def test_nearby_durations():
    (left,), _ = fixture(36, 103)
    (right,), _ = fixture(36, 104)
    assert [row[5] for row in left] == [row[5] for row in right]
    assert left[0][4] == right[0][4]
    assert right[1][4] == left[1][4] + 2 > 2**63 - 50_000


def test_sparse_and_dense_jobs():
    (sparse,), _ = fixture(36, 90)
    assert len(sparse) == 4 and sum(row[4] == 0 for row in sparse) == 2
    (dense,), _ = fixture(36, 105)
    assert len(dense) == 480
    assert {row[7] for row in dense} == set(release(36).permitted_areas)
    assert len({(row[1], row[2], row[7]) for row in dense}) < len(dense)
    assert any(row[4] == 0 and row[5] != 0 for row in dense)


@pytest.mark.parametrize(("d", "s"), [(34, 90), (35, 91), (37, 105), (36, 89), (36, 106)])
def test_reject_other_domains_and_seeds(d, s):
    with pytest.raises(ValueError):
        fixture(d, s)
