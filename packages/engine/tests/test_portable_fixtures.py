"""Offline conformance checks for synthetic scoped releases and their installation plans."""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from trial.portable_fixtures import DOMAINS, SEEDS, binding, population

# Independent truth sets for the finite note vocabulary. A CR before LF is part
# of the line, LF alone is not an ASCII space or tab, and markers are exact.
_FLAGGED = {
    51: {"HOLD", "review\nHOLD\nagain"},
    52: {None, "", " ", "\t", " \t"},
    53: {"HOLD"},
}
_UNFLAGGED = {"HOLD ", "HOLD\r\n", "hold", "\n", "ok"}


def _read_group(db, table, fields, group):
    """Load the generated VALUES into private SQLite and run the actual scope predicate."""
    (source, create), (view, publish), _, read = group
    raw_table = create.split()[2].removeprefix("memory.ops.")
    assert raw_table.startswith("input_") and raw_table[6:].isdecimal()
    assert publish == f"CREATE OR REPLACE VIEW {table} SECURITY INVOKER AS "
    assert read == (f"SELECT * FROM {table}", "")
    values = sqlglot.parse_one(source, read="trino").find(exp.Values)
    assert values is not None
    assert tuple(values.alias_column_names) == fields
    values.set("alias", None)
    db.execute(f"CREATE TABLE {raw_table} ({', '.join(fields)})")
    db.execute(f"INSERT INTO {raw_table} " + values.sql(dialect="sqlite"))
    name = table.removeprefix("memory.ops.")
    db.execute(f"CREATE VIEW {name} AS " + view.replace("memory.ops.", ""))
    raw = db.execute(f"SELECT * FROM {raw_table}").fetchall()
    assert raw and len({row[0] for row in raw}) == len(raw)
    return raw, db.execute(f"SELECT * FROM {name} ORDER BY 1").fetchall()


def test_distinct_bindings_and_table_numbers():
    assert DOMAINS == (51, 52, 53) and tuple(SEEDS) == tuple(range(8))
    tables, codes, raw = set(), set(), set()
    for domain in DOMAINS:
        r = binding(domain)
        if domain == 52:
            assert isinstance(r, RelatedRelease) and checked_related(r) == r
            assert r.parent_table.startswith(f"memory.ops.portable_{domain}_")
            tables.add(r.parent_table)
            r = r.detail
        assert isinstance(r, EventRelease) and EventRelease.model_validate(r.model_dump()) == r
        assert r.table.startswith(f"memory.ops.portable_{domain}_")
        assert 3 <= len(r.permitted_areas) <= 5 and len(r.states) == 5
        tables.add(r.table)
        codes.add(tuple(code for _, code in r.states))
        for seed in SEEDS:
            for group in population(domain, seed)[1]:
                number = int(group[0][1].split()[2].split("_")[-1])
                assert number not in raw
                raw.add(number)
    assert (len(tables), len(codes), len(raw)) == (4, 3, 32)


@pytest.mark.parametrize("domain", DOMAINS)
@pytest.mark.parametrize("seed", SEEDS)
def test_visibility(domain, seed):
    r = binding(domain)
    tables, groups = population(domain, seed)
    assert (tables, groups) == population(domain, seed)
    assert isinstance(tables, tuple) and isinstance(groups, list)
    assert len(tables) == len(groups) == (2 if domain == 52 else 1)
    with closing(sqlite3.connect(":memory:")) as db:
        parents, keys = [], None
        if isinstance(r, RelatedRelease):
            parents, permitted = _read_group(db, r.parent_table, r.parent_fields, groups[0])
            assert tables[0] == permitted == sorted(p for p in parents if p[3] in r.permitted_zones)
            assert len(parents) > len(permitted)
            keys = {p[0] for p in permitted}
            r = r.detail
        raw, visible = _read_group(db, r.table, r.fields, groups[-1])
    assert len(parents) + len(raw) <= 350
    allowed = [x for x in raw if x[7] in r.permitted_areas]
    assert len(raw) > len(allowed)
    if keys is not None:
        assert {x[1] for x in allowed} - keys
        requested = {p[0]: date.fromisoformat(p[1]) for p in parents}
        raw_keys = {x[1] for x in raw}
        assert raw_keys <= requested.keys()
        assert all(requested[x[1]] <= date.fromisoformat(x[2]) for x in raw)
        if seed:
            assert keys - raw_keys  # No operations at all.
            eligible = {x[1] for x in allowed}
            assert (keys & raw_keys) - eligible  # Only excluded workshops.
            assert any(x[7] not in r.permitted_areas and x[1] in keys & eligible for x in raw)
        allowed = [x for x in allowed if x[1] in keys]
    assert tables[-1] == visible == sorted(allowed)
    assert (not any(tables)) == (seed == 0)
    if seed == 4:
        assert allowed != visible and len({row[2] for row in allowed}) == 1
    for row in raw:
        assert date.fromisoformat(row[2]).isoformat() == row[2]
        assert row[3] in dict(r.states).values() and row[4] >= 0
        assert row[8] == (row[6] in _FLAGGED[domain])
    for row in tables[-1]:
        assert type(row[4]) is type(row[5]) is int and type(row[8]) is bool


@pytest.mark.parametrize("domain", DOMAINS)
def test_profile_coverage(domain):
    samples = [population(domain, seed)[0][-1] for seed in SEEDS[1:]]
    rows = [row for sample in samples for row in sample]
    assert 0 < min(map(len, samples)) <= 4 and max(map(len, samples)) >= 200
    notes = _UNFLAGGED.union(*_FLAGGED.values())
    assert {(x[6], x[8]) for x in rows} == {(note, note in _FLAGGED[domain]) for note in notes}
    assert any(row[4] == 0 for row in rows)
    amounts = {row[5] for row in rows}
    assert min(amounts) < 0 < max(amounts) and 0 in amounts
    assert len({row[3] for row in rows}) == 5
    assert any(len(sample) > 5 and len({x[3] for x in sample}) < 5 for sample in samples)
    assert any(max(Counter(x[1] for x in sample).values()) >= 30 for sample in samples)
    assert any(max(Counter(x[1:3] for x in sample).values()) >= 3 for sample in samples)


def test_order_with_operations_on_request_day_and_later():
    for seed in SEEDS:
        (orders, operations), _ = population(52, seed)
        requested = {p[0]: p[1] for p in orders}
        same_day = {x[1] for x in operations if x[2] == requested[x[1]]}
        later = {x[1] for x in operations if x[2] > requested[x[1]]}
        if same_day & later:
            return
    pytest.fail("No released order with operations both on and after request day")


def test_distinct_nonempty_histories():
    """The distribution of rows per entity should vary independently of the vocabulary."""
    profiles = set()
    for domain in DOMAINS:
        for seed in SEEDS[1:]:
            rows = population(domain, seed)[0][-1]
            counts = Counter(row[1] for row in rows)
            profile = tuple(sorted(counts.values()))
            assert profile not in profiles, (domain, seed)
            profiles.add(profile)


@pytest.mark.parametrize(("domain", "seed"), [(50, 0), (54, 7), (52, -1), (53, 8), (51, True), (51.0, 0)])
def test_unknown_snapshot_rejected(domain, seed):
    with pytest.raises(ValueError):
        population(domain, seed)
