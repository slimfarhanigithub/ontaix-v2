"""Independent scope, snapshot nesting and profile checks on the cold populations."""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_portable_fixtures import _read_group
from trial.op_population import population
from trial.portable_fixtures import DOMAINS, SEEDS, binding


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_installed_views_and_hidden_probes(domain, seed):
    tables, commands = population(domain, seed)
    assert (tables, commands) == population(domain, seed)
    assert len(tables) == len(commands) == (2 if domain == 52 else 1)
    for position, group in enumerate(commands):
        n = 2 * (4800 + 8 * (domain - 51) + seed) + position
        assert group[0][1] == f"CREATE TABLE memory.ops.input_{n} AS "
    release = binding(domain)
    openings = {}
    with closing(sqlite3.connect(":memory:")) as db:
        if isinstance(release, RelatedRelease):
            parents, permitted = _read_group(db, release.parent_table, release.parent_fields, commands[0])
            assert len(parents) <= 80
            assert tables[0] == permitted == sorted(p for p in parents if p[3] in release.permitted_zones)
            assert {p[3] for p in permitted} == set(release.permitted_zones)
            assert {-1, 0, 1} <= {p[2] for p in permitted}
            openings = {p[0]: p[1] for p in permitted}
            release = release.detail
        raw, visible = _read_group(db, release.table, release.fields, commands[-1])
    assert 0 < len(visible) < len(raw) <= 300
    allowed = [r for r in raw if r[7] in release.permitted_areas]
    blocked = {r[1] for r in raw if r[7] not in release.permitted_areas}
    active = {r[1] for r in allowed}
    assert blocked & active and blocked - active
    if openings:
        assert active - openings.keys()
        assert (blocked - active) & openings.keys()
        assert openings.keys() - {r[1] for r in raw}
        allowed = [r for r in allowed if r[1] in openings]
        assert all(r[2] >= openings[r[1]] for r in allowed)
        assert any(r[2] == openings[r[1]] for r in allowed)
        assert any(r[2] > openings[r[1]] for r in allowed)
    assert tables[-1] == visible == sorted(allowed)
    for _, _, when, code, u, c, note, _, flag in raw:
        assert date.fromisoformat(when).isoformat() == when
        assert code in dict(release.states).values()
        assert type(u) is type(c) is int
        expected = {
            51: note is not None and "HOLD" in note.split("\n"),
            52: note is None or not note.strip("\t "),
            53: note == "HOLD",
        }
        assert flag == expected[domain]


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", (0, 2, 4, 6))
def test_four_distinct_population_pairs(domain, seed):
    a = population(domain, seed)[0]
    b = population(domain, seed + 1)[0]
    assert a[:-1] == b[:-1]
    sparse, dense = a[-1], b[-1]
    assert 0 < len(sparse) <= len(dense) // 3 and len(dense) >= 180
    assert set(sparse) < set(dense)
    release = binding(domain)
    event = release.detail if isinstance(release, RelatedRelease) else release
    assert {r[7] for r in dense} == set(event.permitted_areas)
    assert {r[3] for r in dense} == set(dict(event.states).values())
    assert {r[8] for r in dense} == {True, False}
    assert {
        None,
        "",
        "\t ",
        "HOLD",
        "hold",
        "HOLD ",
        "ok\nHOLD\nok",
        "HOLD\r\n",
        "\n",
        "operator's note",
    } <= {r[6] for r in dense}
    assert any(r[4] < 0 < r[5] for r in dense)
    assert any(r[4] > 0 > r[5] for r in dense)
    assert any(r[4] == 0 and r[5] for r in dense)
    assert {-1, 0, 1, 4999, 5000, 5001} <= {r[5] for r in dense}
    assert any(len({s[7] for s in dense if s[1] == r[1]}) > 1 for r in dense)
    assert len({r[1:] for r in dense}) < len(dense)
    assert [r[2] for r in dense] != sorted(r[2] for r in dense)
    if seed == 0:
        # Multiple transactions on both sides of a leap-day boundary.
        daily = Counter(r[2] for r in dense)
        assert min(daily[d] for d in ("2024-02-28", "2024-02-29", "2024-03-01")) >= 16
        assert {"2024-12-29", "2024-12-30", "2025-01-01", "2025-01-05"} <= daily.keys()
        assert max(Counter((r[1], r[2]) for r in dense).values()) >= 5
    elif seed == 2:
        # Weekly observations become full daily histories across an ISO year with 53 weeks.
        assert len({date.fromisoformat(r[2]).weekday() for r in sparse}) == 1
        assert {"2020-12-31", "2021-01-01", "2021-01-03", "2021-01-04"} <= {r[2] for r in dense}
        for key in {r[1] for r in dense}:
            days = {date.fromisoformat(r[2]) for r in dense if r[1] == key}
            assert len(days) == (max(days) - min(days)).days + 1 >= 17
    elif seed == 4:
        # Matching reversals create genuine zero totals among nonempty histories.
        assert set(event.permitted_areas) - {r[7] for r in sparse}
        totals = [sum(r[5] for r in dense if r[1] == key) for key in {r[1] for r in dense}]
        assert 4 <= totals.count(0) < len(totals)
        assert min(totals) < 0 < max(totals)
    else:
        # New participants enter the dense histories, including previously idle orders.
        added = {r[1] for r in dense} - {r[1] for r in sparse}
        assert len(added) >= 20
        assert len({r[2][:4] for r in dense}) >= 3
        assert len({r[3] for r in sparse}) < len(event.states)
        if domain == 52:
            assert added <= {r[0] for r in a[0]}


def test_identifier_partitions_across_domains_and_cohorts():
    seen = set()
    for domain in DOMAINS:
        for seed in range(1, 8, 2):
            rows = population(domain, seed)[0][-1]
            events = {r[0] for r in rows}
            entities = {r[1] for r in rows}
            assert min(entities) >= 70_000_000 and min(events) >= 80_000_000
            assert not events & entities
            assert not seen & (events | entities)
            seen.update(events | entities)


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (51.0, 0), (51, False), (52, -1), (53, 8)])
def test_bad_keys_are_rejected(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
