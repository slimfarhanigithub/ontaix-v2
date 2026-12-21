"""Shape, scope and reproducibility checks for candidate populations."""

import re
from datetime import date

import pytest

from trial.candidate_inputs import _population, fixture
from trial.integer_requests import DOMAINS, PAIRED, linked, release, spec


@pytest.mark.parametrize("d", DOMAINS)
@pytest.mark.parametrize("seed", range(6))
def test_scope_and_repeatability(d, seed):
    raw_parents, raw_details = _population(d, seed)
    assert _population(d, seed) == (raw_parents, raw_details)
    rows, parts = fixture(d, seed)
    fixture.cache_clear()
    assert fixture(d, seed) == (rows, parts)
    assert len(rows) == len(parts) == (2 if d in PAIRED else 1)
    assert all(len(group) == 4 for group in parts)
    assert all("SECURITY INVOKER" in group[1][1] for group in parts)
    assert 0 < len(raw_details) <= 420
    r = release(d)
    allowed = [row for row in raw_details if row[7] in r.permitted_areas]
    assert len(allowed) < len(raw_details)
    if d in PAIRED:
        b = linked(d)
        parents = sorted(p for p in raw_parents if p[3] in b.permitted_zones)
        ids = {p[0] for p in parents}
        all_ids = {p[0] for p in raw_parents}
        assert len(all_ids) == len(raw_parents)
        assert parents == rows[0]
        assert any(row[1] not in all_ids for row in allowed)
        assert any(row[1] in all_ids - ids for row in allowed)
        for key, day, cents, district in raw_parents:
            assert type(key) is int and key > 0
            assert type(cents) is int and abs(cents) <= 99_999
            assert date.fromisoformat(day).isoformat() == day
            assert district in (*b.permitted_zones, spec(d)["excluded"][0])
        allowed = [row for row in allowed if row[1] in ids]
        if seed:
            assert ids - {row[1] for row in raw_details}
            assert any(row[1] in ids and row[7] not in r.permitted_areas for row in raw_details)
    else:
        assert raw_parents == []
    assert rows[-1] == sorted(allowed)
    assert bool(rows[-1]) == bool(seed)


@pytest.mark.parametrize("d", DOMAINS)
def test_row_domains_and_population_diversity(d):
    r = release(d)
    codes = {code for _, code in r.states}
    areas = {*r.permitted_areas, spec(d)["excluded"][-1]}
    samples = []
    for seed in range(6):
        _, details = _population(d, seed)
        assert len({row[0] for row in details}) == len(details)
        for key, entity, day, code, units, cents, note, area, flag in details:
            assert all(type(v) is int and v > 0 for v in (key, entity))
            assert date.fromisoformat(day).isoformat() == day
            assert code in codes and area in areas
            assert type(units) is int and 0 <= units <= 1_000
            assert type(cents) is int and abs(cents) <= 99_999
            assert note is None or isinstance(note, str)
            expected = {
                "blank": bool(re.fullmatch(r"[ \t]*", note or "")),
                "line": bool(re.search(r"(?m)^HOLD$", note or "")),
                "marker": note == "HOLD",
            }
            assert flag is expected[r.definition]
        samples.append(fixture(d, seed)[0][-1])
    assert len(set(map(len, samples))) == 6
    assert 0 < len(samples[1]) < 10 and len(samples[4]) > 350
    for rows in samples[2:]:
        assert {row[3] for row in rows} == codes
        assert {row[7] for row in rows} == set(r.permitted_areas)
        assert len({(row[1], row[2]) for row in rows}) < len(rows)
        assert {row[8] for row in rows} == {True, False}
        assert min(row[5] for row in rows) < 0 < max(row[5] for row in rows)
    notes = {row[6] for row in samples[4]}
    assert {None, "", " ", "\t", "HOLD", "HOLD\nHOLD"} <= notes
    assert any(note and not note.isascii() for note in notes)
    days = sorted({date.fromisoformat(row[2]) for row in samples[3]})
    assert any((day.month, day.day) == (2, 29) for day in days)
    assert any((b - a).days > 30 for a, b in zip(days, days[1:], strict=False))


@pytest.mark.parametrize(("d", "seed"), [(37, 1), (41, 5), (39, -1), (40, 6)])
def test_invalid_inputs(d, seed):
    with pytest.raises(ValueError):
        fixture(d, seed)
