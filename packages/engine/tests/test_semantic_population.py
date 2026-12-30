"""Offline invariants for the second family of synthetic language trial inputs."""

from collections import Counter
from datetime import date
from itertools import product

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import binding
from trial.semantic_population import population
from trial.typed_reference import is_flag


@pytest.mark.parametrize(("domain", "seed"), list(product((51, 52, 53), range(8))))
def test_semantic_population(domain, seed):
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    release = binding(domain)
    related = isinstance(release, RelatedRelease)
    event = release.detail if related else release
    assert len(tables) == len(groups) == (2 if related else 1)
    index = 3350 + (domain - 51) * 8 + seed
    for offset, (rows, group) in enumerate(zip(tables, groups, strict=True)):
        assert rows == sorted(rows)
        assert len(rows) == len({row[0] for row in rows})
        raw = f"memory.ops.input_{2 * index + offset}"
        assert group[0][1] == f"CREATE TABLE {raw} AS "
        assert f"FROM {raw} WHERE " in group[1][0]
    details = tables[-1]
    source = groups[-1][0][0]
    assert "excluded area" in source
    assert len(details) <= 450
    assert bool(details) == bool(seed)
    for _, _, day, state, units, cents, note, area, flag in details:
        assert date.fromisoformat(day).isoformat() == day
        assert state in dict(event.states).values()
        assert 0 <= units <= 250 and abs(cents) < 2**31
        assert note not in ("excluded area", "excluded order")
        assert area in event.permitted_areas
        assert flag is is_flag(note, event.definition)
    counts = Counter(row[1] for row in details)
    days = [row[2] for row in details]
    if related:
        assert "excluded order" in source
        assert release.parent_table in groups[-1][1][0]
        assert all(row[3] in release.permitted_zones for row in tables[0])
        opened = {row[0]: row[1] for row in tables[0]}
        assert bool(opened) == bool(seed)
        if seed:
            assert counts.keys() < opened.keys()
            assert len(opened.keys() - counts.keys()) >= 2
            assert any(row[2] < opened[row[1]] for row in details)
            assert any(row[2] > opened[row[1]] for row in details)
    if seed == 1:
        assert 1 <= len(details) <= 10
    if seed == 2:
        assert len(details) >= 300
        assert {"2023-12-31", "2024-01-01", "2024-02-29"} <= set(days)
        assert days != sorted(days)
        assert {0, 250} <= {row[4] for row in details}
        assert max(abs(row[5]) for row in details) >= 1_000_000
    if seed == 3:
        assert max(counts.values()) > len(details) / 2
    if seed == 4:
        assert len(set(counts.values())) == 1
        assert len(set(days)) == 1
    if seed == 6:
        assert min(counts.values()) >= 35
    if seed == 7:
        assert len(counts) >= 80 and max(counts.values()) <= 3
    if seed >= 2:
        assert len({row[3] for row in details}) == (2 if seed == 5 else len(event.states))
        assert {None, "", " \t", "\n", "HOLD", "HOLD ", "hold", "one\nHOLD\ntwo"} <= {
            row[6] for row in details
        }
        assert {row[8] for row in details} == {True, False}
        amounts = [row[5] for row in details]
        assert min(amounts) < 0 < max(amounts) and 0 in amounts


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (51.0, 0), (51, False), (52, -1), (53, 8)])
def test_unknown_semantic_population(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
