"""Offline conformance checks for the synthetic inputs of the fifteenth multistage study."""

import inspect
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.related import RelatedRelease
from trial import (
    pipeline_eight_fixtures,
    pipeline_eight_population,
    pipeline_eighteen_fixtures,
    pipeline_eighteen_population,
    pipeline_eleven_fixtures,
    pipeline_eleven_population,
    pipeline_fifteen_fixtures,
    pipeline_fifteen_population,
    pipeline_fourteen_fixtures,
    pipeline_fourteen_population,
    pipeline_nine_fixtures,
    pipeline_nine_population,
    pipeline_nineteen_inputs,
    pipeline_nineteen_population,
    pipeline_population,
    pipeline_seven_population,
    pipeline_seventeen_fixtures,
    pipeline_seventeen_population,
    pipeline_six_population,
    pipeline_sixteen_fixtures,
    pipeline_sixteen_population,
    pipeline_ten_fixtures,
    pipeline_ten_population,
    pipeline_thirteen_fixtures,
    pipeline_thirteen_population,
    pipeline_twelve_fixtures,
    pipeline_twelve_population,
    portable_fixtures,
)
from trial.pipeline_nineteen_fixtures import DOMAINS, SEEDS, binding
from trial.pipeline_nineteen_population import YEARS, population
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact

# The digest of the 24 primary populations, frozen before any question was written.
FROZEN = "53737a55f8c23b40cdbbd965765a261d5f7db38cbe5cfe99f7f2b0c746a7a00c"
_POSITIVE = {
    87: {"HOLD"},
    88: {None, "", " ", "\t", " \t"},
    89: {"HOLD", "check\nHOLD\nlater", "\nHOLD", "HOLD\n"},
}
# Notes that come close to the condition of at least one business and meet none.
_NEAR = {"", " ", "\t", " \t", "\n", "HOLD ", " HOLD", "hold", "Hold", "HOLDING", "HOLD\r\n"}
_EARLIER = (
    pipeline_population,
    pipeline_six_population,
    pipeline_seven_population,
    pipeline_eight_population,
    pipeline_nine_population,
    pipeline_ten_population,
    pipeline_eleven_population,
    pipeline_twelve_population,
    pipeline_thirteen_population,
    pipeline_fourteen_population,
    pipeline_fifteen_population,
    pipeline_sixteen_population,
    pipeline_seventeen_population,
    pipeline_eighteen_population,
)


_FIXTURES = {
    pipeline_eight_population: pipeline_eight_fixtures,
    pipeline_nine_population: pipeline_nine_fixtures,
    pipeline_ten_population: pipeline_ten_fixtures,
    pipeline_eleven_population: pipeline_eleven_fixtures,
    pipeline_twelve_population: pipeline_twelve_fixtures,
    pipeline_thirteen_population: pipeline_thirteen_fixtures,
    pipeline_fourteen_population: pipeline_fourteen_fixtures,
    pipeline_fifteen_population: pipeline_fifteen_fixtures,
    pipeline_sixteen_population: pipeline_sixteen_fixtures,
    pipeline_seventeen_population: pipeline_seventeen_fixtures,
    pipeline_eighteen_population: pipeline_eighteen_fixtures,
}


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


def _event(release):
    return release.detail if isinstance(release, RelatedRelease) else release


def test_the_generator_is_frozen_and_takes_the_business_and_the_seed_only():
    assert list(inspect.signature(population).parameters) == ["d", "seed"]
    assert _sha(compact(pipeline_nineteen_inputs.fingerprints())) == FROZEN


def test_the_businesses_are_new_and_each_has_its_own_condition():
    earlier = [_event(portable_fixtures.binding(d)) for d in portable_fixtures.DOMAINS]
    for fixtures in (
        pipeline_eight_fixtures,
        pipeline_nine_fixtures,
        pipeline_ten_fixtures,
        pipeline_eleven_fixtures,
        pipeline_twelve_fixtures,
        pipeline_thirteen_fixtures,
        pipeline_fourteen_fixtures,
        pipeline_fifteen_fixtures,
        pipeline_sixteen_fixtures,
        pipeline_seventeen_fixtures,
        pipeline_eighteen_fixtures,
    ):
        earlier += [_event(fixtures.binding(d)) for d in fixtures.DOMAINS]
    mine = [_event(binding(d)) for d in DOMAINS]
    assert len({r.definition for r in mine}) == 3
    assert isinstance(binding(88), RelatedRelease)
    assert not isinstance(binding(87), RelatedRelease) and not isinstance(binding(89), RelatedRelease)
    for d, new in zip(DOMAINS, mine, strict=True):
        assert new.table.startswith(f"memory.ops.portable_{d}_")
        for old in earlier:
            assert new.flag != old.flag and new.item != old.item and new.entity != old.entity
            assert set(new.fields).isdisjoint(old.fields) and set(new.areas).isdisjoint(old.areas)
            assert set(new.states) != set(old.states)
    stays = binding(88)
    assert isinstance(stays, RelatedRelease)
    parents = (
        portable_fixtures.binding(52),
        pipeline_eight_fixtures.binding(55),
        pipeline_nine_fixtures.binding(58),
        pipeline_ten_fixtures.binding(61),
        pipeline_eleven_fixtures.binding(64),
        pipeline_twelve_fixtures.binding(67),
        pipeline_thirteen_fixtures.binding(70),
        pipeline_fourteen_fixtures.binding(73),
        pipeline_fifteen_fixtures.binding(76),
        pipeline_sixteen_fixtures.binding(79),
        pipeline_seventeen_fixtures.binding(82),
        pipeline_eighteen_fixtures.binding(85),
    )
    for other in parents:
        assert isinstance(other, RelatedRelease)
        assert set(stays.permitted_zones).isdisjoint(other.permitted_zones)


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_installation_and_independent_visibility(domain, seed):
    release = binding(domain)
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    assert len(tables) == len(groups) == (2 if domain == 88 else 1)
    parents: list[tuple] = []
    with closing(sqlite3.connect(":memory:")) as db:
        if isinstance(release, RelatedRelease):
            parents = _read(db, groups[0], release.parent_table, release.parent_fields, tables[0])
            assert len(parents) <= 89
            assert tables[0] == sorted(p for p in parents if p[3] in release.permitted_zones)
            assert {p[3] for p in tables[0]} == set(release.permitted_zones)
        event = _event(release)
        raw = _read(db, groups[-1], event.table, event.fields, tables[-1])

    assert len(raw) <= 700
    approved = [r for r in raw if r[7] in event.permitted_areas]
    activity = {r[1] for r in approved}
    excluded = {r[1] for r in raw if r[7] not in event.permitted_areas}
    # A place outside the release on an active entity and on an entity with no other row.
    assert excluded & activity and excluded - activity
    if domain == 88:
        permitted = {p[0] for p in tables[0]}
        opened = {p[0]: date.fromisoformat(p[1]) for p in parents}
        assert all(opened[r[1]] <= date.fromisoformat(r[2]) for r in raw)
        assert permitted - activity - excluded  # A parent without rows.
        assert (permitted & excluded) - activity  # A parent with an outside row only.
        assert permitted & activity & excluded  # A parent with rows inside and outside.
        assert activity - permitted  # A permitted place on a parent outside the release.
        approved = [r for r in approved if r[1] in permitted]
        same = {r[1] for r in approved if opened[r[1]] == date.fromisoformat(r[2])}
        later = {r[1] for r in approved if opened[r[1]] < date.fromisoformat(r[2])}
        assert same & later and later - same
    assert tables[-1] == sorted(approved)
    assert {r[7] for r in approved} == set(event.permitted_areas)
    assert {r[3] for r in raw} <= set(dict(event.states).values())
    # Every status at every place of the release.
    assert {(r[3], r[7]) for r in approved} == {
        (code, place) for _, code in event.states for place in event.permitted_areas
    }
    assert {r[6] for r in approved} >= _NEAR.union(*_POSITIVE.values())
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
    # Short and long histories: entities seen once or twice beside one seen in more than sixty rows.
    lengths = [Counter(r[1] for r in rows).values() for rows in histories]
    assert min(min(n) for n in lengths) <= 2 and max(max(n) for n in lengths) >= 60
    # Every population holds every year of the span the brief states, and no day outside it.
    for rows in histories:
        assert {r[2][:4] for r in rows} == {str(y) for y in YEARS}
    assert {r[2][:4] for r in histories[0] if r[2][5:7] in ("12", "01")} >= {"2022", "2023"}
    assert "2024-02-29" in {r[2] for r in histories[1]}
    weeks = {date.fromisoformat(r[2]).isocalendar()[:2] for r in histories[2]}
    assert {(2020, 52), (2020, 53), (2021, 1)} <= weeks
    assert len({r[2][:7] for r in histories[3]}) >= 5
    assert {"2020-12-31", "2021-03-31"} <= {r[2] for r in histories[3]}
    assert max(Counter(r[1] for r in histories[5]).values()) >= 60
    assert len({r[1] for r in histories[6]}) >= 40
    assert len({r[2][:4] for r in histories[7]}) >= 3


@pytest.mark.parametrize("earlier", _EARLIER)
def test_origin_days_are_new(earlier):
    mine = set(pipeline_nineteen_population._ORIGINS)
    assert len(mine) == len(SEEDS)
    old = getattr(earlier, "_STARTS", None) or earlier._ORIGINS
    assert mine.isdisjoint(old)


def test_outside_names_are_new():
    def outside(module, domains, bind):
        found = set()
        for domain in domains:
            release = bind(domain)
            event = _event(release)
            for seed in SEEDS:
                for group in module.population(domain, seed)[1]:
                    values = sqlglot.parse_one(group[0][0], read="trino").find(exp.Values)
                    assert values is not None
                    names = {
                        e.expressions[-1 if len(e.expressions) == 4 else 7].name for e in values.expressions
                    }
                    found |= names - set(event.permitted_areas) - set(getattr(release, "permitted_zones", ()))
        return found

    mine = outside(pipeline_nineteen_population, DOMAINS, binding)
    assert mine == {"Backwash", "Outfell"}
    for earlier in _EARLIER:
        fixtures = _FIXTURES.get(earlier, portable_fixtures)
        assert mine.isdisjoint(outside(earlier, fixtures.DOMAINS, fixtures.binding))


def test_independent_inputs():
    assert SEEDS == tuple(range(8))
    sources, profiles, identifiers = set(), set(), set()
    earlier = set()
    for module in _EARLIER:
        for domain in _FIXTURES.get(module, portable_fixtures).DOMAINS:
            for seed in SEEDS:
                tables, groups = module.population(domain, seed)
                earlier |= {group[0][1] for group in groups}
                earlier |= {row[0] for table in tables for row in table}
    for domain in DOMAINS:
        for seed in SEEDS:
            tables, groups = population(domain, seed)
            for group in groups:
                source = group[0][1]
                assert source not in sources and source not in earlier
                sources.add(source)
            rows = tables[-1]
            counts = Counter(r[1] for r in rows)
            profile = tuple(sorted(counts.values()))
            assert profile not in profiles
            profiles.add(profile)
            ids = {row[0] for table in tables for row in table} | counts.keys()
            assert ids.isdisjoint(identifiers) and ids.isdisjoint(earlier)
            identifiers.update(ids)


@pytest.mark.parametrize(("domain", "seed"), [(62, 0), (88.0, 0), (88, -1), (87, 8), (89, False), (87, 2.0)])
def test_unknown_snapshot_rejected(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)


@pytest.mark.parametrize("domain", DOMAINS)
def test_every_year_holds_every_status_at_every_place(domain):
    event = _event(binding(domain))
    wanted = {
        (str(y), code, place) for y in YEARS for _, code in event.states for place in event.permitted_areas
    }
    for seed in SEEDS:
        rows = population(domain, seed)[0][-1]
        assert {(r[2][:4], r[3], r[7]) for r in rows} >= wanted
