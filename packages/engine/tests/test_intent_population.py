"""Check nested transfer populations and execute their view predicates independently."""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_portable_fixtures import _read_group
from trial.intent_population import population
from trial.portable_fixtures import DOMAINS, SEEDS, binding


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_transfer_installation(domain, seed):
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    assert len(tables) == len(groups) == (2 if domain == 52 else 1)
    for i, group in enumerate(groups):
        nonce = 2 * (4400 + (domain - 51) * 8 + seed) + i
        assert group[0][1] == f"CREATE TABLE memory.ops.input_{nonce} AS "
    release = binding(domain)
    with closing(sqlite3.connect(":memory:")) as db:
        opening = {}
        if isinstance(release, RelatedRelease):
            parents, permitted = _read_group(db, release.parent_table, release.parent_fields, groups[0])
            assert tables[0] == permitted == sorted(p for p in parents if p[3] in release.permitted_zones)
            assert len(parents) > len(permitted)
            assert {p[3] for p in permitted} == set(release.permitted_zones)
            assert {-1, 0, 1} <= {p[2] for p in permitted}
            opening = {p[0]: p[1] for p in permitted}
            release = release.detail
        raw, visible = _read_group(db, release.table, release.fields, groups[-1])
    eligible = [r for r in raw if r[7] in release.permitted_areas]
    blocked = {r[1] for r in raw if r[7] not in release.permitted_areas}
    active = {r[1] for r in eligible}
    assert blocked & active and blocked - active
    if opening:
        assert active - opening.keys()  # Permitted workshop in a denied region.
        assert (blocked - active) & opening.keys()
        assert opening.keys() - {r[1] for r in raw}  # Orders without operations.
        eligible = [r for r in eligible if r[1] in opening]
        assert all(r[2] >= opening[r[1]] for r in eligible)
        assert any(r[2] == opening[r[1]] for r in eligible)
        assert any(r[2] > opening[r[1]] for r in eligible)
    assert tables[-1] == visible == sorted(eligible)
    assert 0 < len(visible) < len(raw) <= 330
    for _, _, day, state, units, cents, note, _, flag in raw:
        assert date.fromisoformat(day).isoformat() == day
        assert state in dict(release.states).values()
        assert type(units) is type(cents) is int
        if domain == 51:
            assert flag == (note is not None and "HOLD" in note.split("\n"))
        elif domain == 52:
            assert flag == (note is None or not note.strip(" \t"))
        else:
            assert flag == (note == "HOLD")


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", (0, 2, 4, 6))
def test_transfer_histories(domain, seed):
    sparse = population(domain, seed)[0]
    dense = population(domain, seed + 1)[0]
    assert sparse[:-1] == dense[:-1]
    rows = dense[-1]
    assert set(sparse[-1]) < set(rows)
    assert len(rows) >= max(160, 3 * len(sparse[-1]))
    a = Counter(r[1] for r in sparse[-1])
    b = Counter(r[1] for r in rows)
    assert set(a) == set(b) and all(0 < a[k] < b[k] for k in a)
    if seed == 0:
        assert len(sparse[-1]) <= 9
        assert min(b.values()) >= 25 and len(set(b.values())) == len(b)
    elif seed == 2:
        assert max(a.values()) > 8 and max(b.values()) > len(rows) / 2
    elif seed == 4:
        assert len(set(b.values())) == 1
        # Two complete histories tie for every aggregate over non-key attributes.
        profiles = {tuple(sorted((r[2:] for r in rows if r[1] == k), key=repr)) for k in b}
        assert len(profiles) < len(b)
    else:
        assert len(b) >= 50 and max(b.values()) <= 6 and {1, 2} == set(a.values())
        # A site's initial records must include several outcomes.
        initial = [min((r for r in sparse[-1] if r[1] == key), key=lambda r: r[2]) for key in a]
        for area in {r[7] for r in initial}:
            assert len({r[3] for r in initial if r[7] == area}) >= 2
    assert len({r[1:] for r in rows}) < len(rows)
    dates = [r[2] for r in rows]
    assert {"2023-12-31", "2024-01-01", "2024-02-28", "2024-02-29", "2024-03-01"} <= set(dates)
    assert dates != sorted(dates)
    assert any({"2024-02-28", "2024-02-29", "2024-03-01"} <= {r[2] for r in rows if r[1] == k} for k in b)
    assert any(len({r[7] for r in rows if r[1] == k}) > 1 for k in b)
    assert len({r[3] for r in rows}) == 5
    assert {None, "", " \t", "\n", "HOLD", "HOLD ", "hold", "review\nHOLD\nagain", "HOLD\r\n"} <= {
        r[6] for r in rows
    }
    assert {r[8] for r in rows} == {True, False}
    assert any(r[4] < 0 for r in rows)
    assert any(r[4] == 0 and r[5] > 0 for r in rows)
    assert any(r[4] > 0 and r[5] < 0 for r in rows)
    assert {-1, 0, 1, 4999, 5000, 5001} <= {r[5] for r in rows}
    for rate in (2, 5, 10, 25):
        assert {-1, 0, 1} <= {r[5] - rate * r[4] for r in rows if r[4] > 1}


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (51.0, 0), (51, False), (52, -1), (53, 8)])
def test_transfer_unknown_snapshot(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
