"""Offline conformance checks for the synthetic inputs of the third multistage study."""

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_population, pipeline_seven_population, pipeline_six_population
from trial.pipeline_seven_population import population
from trial.portable_fixtures import DOMAINS, SEEDS, binding

_POSITIVE = {
    51: {"HOLD", "recheck\nHOLD\nagain", "HOLD\n"},
    52: {None, "", " \t"},
    53: {"HOLD"},
}
_NEGATIVE = {" HOLD", "Hold", "HOLD ", "HOLD\r\n", "HOLDING", "\n", "second operator's copy"}
_EARLIER = (pipeline_population, pipeline_six_population)


def _read(db, group, table, columns, visible):
    """Run the actual VALUES and both scope predicates on a private SQLite connection."""
    (query, create), (view, publish), _, read = group
    raw = create.split()[2].removeprefix("memory.ops.")
    assert raw.startswith("input_") and raw[6:].isdecimal()
    assert publish == f"CREATE OR REPLACE VIEW {table} SECURITY INVOKER AS "
    assert read == (f"SELECT * FROM {table}", "")
    values = sqlglot.parse_one(query, read="trino").find(exp.Values)
    assert values is not None and tuple(values.alias_column_names) == columns
    values.set("alias", None)
    db.execute(f"CREATE TABLE {raw} ({','.join(columns)})")
    db.execute(f"INSERT INTO {raw} " + values.sql(dialect="sqlite"))
    name = table.removeprefix("memory.ops.")
    db.execute(f"CREATE VIEW {name} AS " + view.replace("memory.ops.", ""))
    assert db.execute(f"SELECT * FROM {name} ORDER BY 1").fetchall() == visible
    rows = db.execute(f"SELECT * FROM {raw}").fetchall()
    assert len({row[0] for row in rows}) == len(rows)
    return rows


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_installation_and_independent_visibility(domain, seed):
    release = binding(domain)
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    assert len(tables) == len(groups) == (2 if domain == 52 else 1)
    parents: list[tuple] = []
    with closing(sqlite3.connect(":memory:")) as db:
        if isinstance(release, RelatedRelease):
            parents = _read(db, groups[0], release.parent_table, release.parent_fields, tables[0])
            assert len(parents) <= 55
            assert tables[0] == sorted(p for p in parents if p[3] in release.permitted_zones)
            assert {p[3] for p in tables[0]} == set(release.permitted_zones)
            event = release.detail
        else:
            event = release
        raw = _read(db, groups[-1], event.table, event.fields, tables[-1])

    assert len(raw) <= 250
    approved = [r for r in raw if r[7] in event.permitted_areas]
    activity = {r[1] for r in approved}
    excluded = {r[1] for r in raw if r[7] not in event.permitted_areas}
    # A place outside the release on an active entity and on an entity with no other row.
    assert excluded & activity and excluded - activity
    if domain == 52:
        permitted = {p[0] for p in tables[0]}
        opened = {p[0]: date.fromisoformat(p[1]) for p in parents}
        assert all(opened[r[1]] <= date.fromisoformat(r[2]) for r in raw)
        assert permitted - activity - excluded  # No raw operations.
        assert (permitted & excluded) - activity  # Only excluded operations.
        assert permitted & activity & excluded  # Mixed workshops.
        assert activity - permitted  # Allowed workshop on a denied parent.
        approved = [r for r in approved if r[1] in permitted]
        same = {r[1] for r in approved if opened[r[1]] == date.fromisoformat(r[2])}
        later = {r[1] for r in approved if opened[r[1]] < date.fromisoformat(r[2])}
        assert same & later and later - same
    assert tables[-1] == sorted(approved)
    assert {r[7] for r in approved} == set(event.permitted_areas)
    assert {r[3] for r in raw} <= set(dict(event.states).values())
    assert {r[3] for r in approved} == set(dict(event.states).values())
    assert {r[6] for r in approved} >= _NEGATIVE.union(*_POSITIVE.values())
    for r in raw:
        assert date.fromisoformat(r[2]).isoformat() == r[2]
        assert r[8] == (r[6] in _POSITIVE[domain])


@pytest.mark.parametrize("domain", DOMAINS)
def test_activity_patterns(domain):
    histories = []
    for seed in SEEDS:
        rows = population(domain, seed)[0][-1]
        histories.append(rows)
        assert all(type(r[4]) is type(r[5]) is int and type(r[8]) is bool for r in rows)
        for column in (4, 5):
            values = {r[column] for r in rows}
            assert min(values) < 0 < max(values) and 0 in values
        # A whole posting repeated on one day.
        assert len({r[1:] for r in rows}) < len(rows)
        by_key = defaultdict(list)
        for row in rows:
            by_key[row[1]].append(row)
        # Three rows of one entity on one day.
        assert max(Counter((r[1], r[2]) for r in rows).values()) >= 3
        counts = defaultdict(set)
        for events in by_key.values():
            net = sum(r[4] for r in events), sum(r[5] for r in events)
            counts[net].add(len(events))
        # The same net totals over different numbers of rows.
        assert any(len(lengths) > 1 for lengths in counts.values())
        assert any(len({r[7] for r in events}) > 1 for events in by_key.values())
        assert any(
            len({date.fromisoformat(r[2]).isocalendar()[:2] for r in events}) >= 2
            for events in by_key.values()
        )
    assert len(histories[0]) < 20 and len(histories[2]) >= 200
    assert {r[2][:4] for r in histories[0]} == {"2018", "2019"}
    assert "2024-02-29" in {r[2] for r in histories[1]}
    weeks = {date.fromisoformat(r[2]).isocalendar()[:2] for r in histories[2]}
    assert {(2026, 52), (2026, 53), (2027, 1)} <= weeks
    assert len({r[2][:7] for r in histories[3]}) >= 5
    assert max(Counter(r[1] for r in histories[5]).values()) >= 60
    assert len({r[1] for r in histories[6]}) >= 40
    assert len({r[2][:4] for r in histories[7]}) >= 3


@pytest.mark.parametrize("earlier", _EARLIER)
def test_no_population_of_an_earlier_generator_returns(earlier):
    for domain in DOMAINS:
        for seed in SEEDS:
            new, new_plans = population(domain, seed)
            old, old_plans = earlier.population(domain, seed)
            assert all(a != b for a, b in zip(new, old, strict=True))
            assert not {row[0] for t in new for row in t} & {row[0] for t in old for row in t}
            assert not {row[1] for row in new[-1]} & {row[1] for row in old[-1]}
            assert not {g[0][1] for g in new_plans} & {g[0][1] for g in old_plans}


@pytest.mark.parametrize("earlier", _EARLIER)
def test_origin_days_are_new(earlier):
    assert len(set(pipeline_seven_population._ORIGINS)) == len(SEEDS)
    assert set(pipeline_seven_population._ORIGINS).isdisjoint(earlier._STARTS)


def test_outside_names_are_new():
    def outside(module):
        found = set()
        for domain in DOMAINS:
            release = binding(domain)
            event = release.detail if isinstance(release, RelatedRelease) else release
            for seed in SEEDS:
                for group in module.population(domain, seed)[1]:
                    values = sqlglot.parse_one(group[0][0], read="trino").find(exp.Values)
                    assert values is not None
                    names = {
                        e.expressions[-1 if len(e.expressions) == 4 else 7].name for e in values.expressions
                    }
                    found |= names - set(event.permitted_areas) - set(getattr(release, "permitted_zones", ()))
        return found

    mine = outside(pipeline_seven_population)
    assert len(mine) == 2
    for earlier in _EARLIER:
        assert mine.isdisjoint(outside(earlier))


def test_independent_inputs():
    assert SEEDS == tuple(range(8))
    sources, profiles, identifiers = set(), set(), set()
    for domain in DOMAINS:
        for seed in SEEDS:
            tables, groups = population(domain, seed)
            for group in groups:
                source = group[0][1]
                assert source not in sources
                sources.add(source)
            rows = tables[-1]
            counts = Counter(r[1] for r in rows)
            profile = tuple(sorted(counts.values()))
            assert profile not in profiles
            profiles.add(profile)
            ids = {row[0] for table in tables for row in table} | counts.keys()
            assert ids.isdisjoint(identifiers)
            identifiers.update(ids)


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (52.0, 0), (52, -1), (51, 8), (53, False), (51, 2.0)])
def test_unknown_snapshot_rejected(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
