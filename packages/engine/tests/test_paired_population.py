"""Audit visibility, nesting and variation without any study questions or labels."""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_portable_fixtures import _read_group
from trial.paired_population import population
from trial.portable_fixtures import DOMAINS, SEEDS, binding


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_paired_scope(domain, seed):
    release = binding(domain)
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    assert len(tables) == len(groups) == (2 if domain == 52 else 1)
    for offset, group in enumerate(groups):
        raw_id = 2 * (4100 + (domain - 51) * 8 + seed) + offset
        assert group[0][1] == f"CREATE TABLE memory.ops.input_{raw_id} AS "
    # Load the generated VALUES and evaluate both predicates independently.
    with closing(sqlite3.connect(":memory:")) as db:
        keys = None
        if isinstance(release, RelatedRelease):
            parents, permitted = _read_group(db, release.parent_table, release.parent_fields, groups[0])
            assert tables[0] == permitted == sorted(p for p in parents if p[3] in release.permitted_zones)
            assert len(parents) > len(permitted)
            assert set(release.permitted_zones) == {p[3] for p in permitted}
            assert {-1, 0, 1} <= {p[2] for p in permitted}
            keys = {p[0] for p in permitted}
            release = release.detail
        raw, visible = _read_group(db, release.table, release.fields, groups[-1])
    eligible = [r for r in raw if r[7] in release.permitted_areas]
    denied = {r[1] for r in raw if r[7] not in release.permitted_areas}
    active = {r[1] for r in eligible}
    assert denied & active  # Denied event on a released entity.
    assert denied - active  # Entity with only denied events.
    if keys is not None:
        assert active - keys  # Approved workshop on a denied order.
        assert (denied - active) & keys
        assert keys - {r[1] for r in raw}  # Approved order without any operations.
        eligible = [r for r in eligible if r[1] in keys]
        opened = {p[0]: p[1] for p in tables[0]}
        assert any(r[2] < opened[r[1]] for r in eligible)
        assert any(r[2] == opened[r[1]] for r in eligible)
        assert any(r[2] > opened[r[1]] for r in eligible)
    assert tables[-1] == visible == sorted(eligible)
    assert len(visible) <= 450
    for _, _, day, state, units, cents, note, _, flag in raw:
        assert date.fromisoformat(day).isoformat() == day
        assert state in dict(release.states).values()
        assert 0 <= units <= 250 and abs(cents) < 2**31
        if domain == 51:
            assert flag == (note is not None and "HOLD" in note.split("\n"))
        elif domain == 52:
            assert flag == (note is None or not note.strip(" \t"))
        else:
            assert flag == (note == "HOLD")


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", (0, 2, 4, 6))
def test_paired_subsets_and_boundaries(domain, seed):
    small = population(domain, seed)[0]
    large = population(domain, seed + 1)[0]
    assert small[:-1] == large[:-1]
    assert set(small[-1]) < set(large[-1])
    assert len(large[-1]) >= max(150, 3 * len(small[-1]))
    counts = Counter(r[1] for r in small[-1])
    dense = Counter(r[1] for r in large[-1])
    assert counts.keys() == dense.keys()
    assert all(0 < counts[k] < dense[k] for k in counts)
    if seed == 0:
        assert len(small[-1]) <= 10 and min(dense.values()) >= 25
    elif seed == 2:
        assert max(counts.values()) >= 8
        assert max(dense.values()) > len(large[-1]) / 2
    elif seed == 4:
        assert len(set(dense.values())) == 1
        assert len({r[2] for r in large[-1]}) == 1
    else:
        assert len(counts) >= 60 and max(dense.values()) <= 6
        assert sum(count == 1 for count in counts.values()) >= len(counts) // 2
        assert sum(count > 1 for count in counts.values()) >= len(counts) // 5
    if seed in (2, 6):
        assert any(
            len({r[2] for r in small[-1] if r[1] == key}) > 1
            and len({r[3] for r in small[-1] if r[1] == key}) > 1
            for key in counts
        )
    rows = large[-1]
    assert len({r[3] for r in rows}) == 5
    assert {0, 1, 9, 10, 11, 249, 250} <= {r[4] for r in rows}
    assert {-5000, -1, 0, 1, 4999, 5000, 5001} <= {r[5] for r in rows}
    assert max(abs(r[5]) for r in rows) >= 1_000_000
    assert {None, "", " \t", "\n", "HOLD", "HOLD ", "hold", "one\nHOLD\ntwo", "HOLD\r\n"} <= {
        r[6] for r in rows
    }
    assert {r[8] for r in rows} == {True, False}
    assert len({r[1:] for r in rows}) < len(rows)
    assert max(Counter((r[1], r[3], r[7]) for r in rows).values()) >= 2
    if seed != 4:
        days = [r[2] for r in rows]
        assert {"2023-12-31", "2024-01-01", "2024-02-28", "2024-02-29", "2024-03-01"} <= set(days)
        assert days != sorted(days)


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (51.0, 0), (51, False), (52, -1), (53, 8)])
def test_invalid_paired_inputs(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
