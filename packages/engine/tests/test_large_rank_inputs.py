"""Verify raw fields and stress cases without selecting winners or calculating answers."""

from collections import defaultdict
from datetime import date

import pytest

from trial.integer_requests import spec
from trial.large_rank_inputs import EXTRA, population

LIMIT = 2**63 - 1


def _visible_groups(d, seed):
    p = spec(d)
    parents, rows = population(d, seed)
    allowed = {r[0] for r in parents if r[3] in p.get("zones", [])}
    groups = defaultdict(list)
    for row in rows:
        if row[7] in p["areas"] and (d != 39 or row[1] in allowed):
            groups[row[7]].append(row)
    assert set(groups) == set(p["areas"])
    return [groups[area] for area in sorted(groups)]


@pytest.mark.parametrize("d", [38, 39, 40])
def test_source_fields_and_hidden_locations(d):
    assert EXTRA == range(170, 182)
    p = spec(d)
    unique = set()
    for seed in EXTRA:
        parents, rows = population(d, seed)
        assert (parents, rows) == population(d, seed)
        assert len({r[0] for r in rows}) == len(rows) <= 420
        assert len(rows) > 190 if seed == 181 else len(rows) < 150
        unique.add(tuple(sorted(row[3:6] + (row[7],) for row in rows)))
        for key, member, day, code, units, cents, note, area, flag in rows:
            assert type(key) is type(member) is int and min(key, member) > 0
            assert date.fromisoformat(day).isoformat() == day
            assert code in dict(p["states"]).values()
            assert type(units) is type(cents) is int and 0 <= units <= LIMIT and abs(cents) <= LIMIT
            assert area in p["areas"] or area == p["excluded"][-1]
            expected = {
                38: not (note or "").strip(" \t"),
                39: "HOLD" in (note or "").split("\n"),
                40: note == "HOLD",
            }
            assert flag is expected[d]
        assert {r[8] for r in rows if r[7] in p["areas"]} == {True, False}
        assert any(r[7] == p["excluded"][-1] and r[5] == LIMIT for r in rows)
        if d != 39:
            assert not parents
    assert len(unique) == len(EXTRA)


def test_parent_scope_and_unmatched_details():
    p = spec(39)
    for seed in EXTRA:
        parents, rows = population(39, seed)
        all_ids = {row[0] for row in parents}
        authorized = {row[0] for row in parents if row[3] in p["zones"]}
        assert len(all_ids) == len(parents)
        for key, day, charge, zone in parents:
            assert type(key) is int and key > 0
            assert date.fromisoformat(day).isoformat() == day
            assert type(charge) is int and abs(charge) <= LIMIT
            assert zone in p["zones"] or zone == p["excluded"][0]
        present = {row[1] for row in rows if row[7] in p["areas"]}
        assert present - all_ids
        assert present & (all_ids - authorized)
        assert authorized - {row[1] for row in rows}
        assert any(row[1] in authorized and row[7] not in p["areas"] for row in rows)


@pytest.mark.parametrize("d", [38, 39, 40])
def test_distinct_reporting_inputs(d):
    codes = {38: "FD", 39: "I", 40: "R"}[d]
    for seed in EXTRA:
        groups = _visible_groups(d, seed)
        amounts = {sum(r[4 if d == 39 else 5] for r in group if r[3] in codes) for group in groups}
        assert len(amounts) == len(groups) and 0 not in amounts


@pytest.mark.parametrize("d", [38, 39, 40])
@pytest.mark.parametrize("seed", [170, 171])
def test_adjacent_wide_inputs(d, seed):
    components = []
    for rows in _visible_groups(d, seed)[:2]:
        if d == 38:
            n = sum(r[4] for r in rows if r[3] == "R")
            units = sum(r[4] for r in rows)
        elif d == 39:
            n, units = sum(r[5] for r in rows), len(rows)
        else:
            clear = [r for r in rows if r[3] == "H" and not r[8]]
            n, units = sum(r[5] for r in clear), sum(r[4] for r in clear)
        assert abs(n) > LIMIT
        assert (n < 0) == (seed == 171 and d != 38)
        if d != 39:
            assert units > LIMIT
        components.append((n, units))
    (a, b), (c, e) = components
    assert abs(a - c) == 1 and abs(b - e) == (0 if d == 39 else 2)


@pytest.mark.parametrize("d", [38, 39, 40])
def test_opposing_large_amounts_on_the_same_site(d):
    for rows in _visible_groups(d, 174)[:2]:
        charges = [r[5] for r in rows if d != 40 or (r[3] == "H" and not r[8])]
        assert sum(c for c in charges if c > 0) > LIMIT
        assert sum(c for c in charges if c < 0) < -(2**63)
        assert abs(sum(charges)) < 10


def test_zero_duration_and_conditional_counts():
    first, second = _visible_groups(40, 180)[:2]
    assert [sum(r[3] == "S" for r in rows) for rows in (first, second)] == [1, 2]
    assert all(sum(r[4] for r in rows) > LIMIT for rows in (first, second))
    first = _visible_groups(40, 178)[0]
    hires = [r for r in first if r[3] == "H" and not r[8]]
    assert hires and all(r[4] == 0 for r in hires) and any(r[5] for r in hires)


@pytest.mark.parametrize(("d", "s"), [(37, 170), (41, 181), (39, 169), (40, 182)])
def test_unknown_cases(d, s):
    with pytest.raises(ValueError):
        population(d, s)


def test_small_reports_differ_even_for_close_mean_scores():
    amounts = [sum(r[4] for r in area if r[3] in ("F", "G")) for area in _visible_groups(38, 180)]
    assert len(set(amounts)) == len(amounts)
