"""Independent synthetic data. Authorized projections precede any reference or read."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from trial.holdout_population import population
from trial.holdout_requests import DOMAINS, PAIRED, linked, release
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

SEEDS = (0, 1, 2, 3, 4)


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and seed in SEEDS)
    parents, details = population(d, seed)
    r = release(d)
    index = d * 10 + seed
    _check(len({row[0] for row in details}) == len(details) and bool(details))
    for key, entity, day, code, units, cents, note, area, flag in details:
        _check(type(key) is int and key > 0 and (type(entity) is int or (d in PAIRED and entity is None)))
        _check(date.fromisoformat(day).isoformat() == day and code in {v for _, v in r.states})
        _check(type(units) is int and type(cents) is int and units >= 0 and isinstance(area, str))
        _check((note is None or type(note) is str) and flag is is_flag(note, r.definition))
    if d in PAIRED:
        _check(bool(parents))
        output = project(linked(d), parents, details)
        parts = commands(linked(d), parents, details, index)
        parts[-1] = _chunks(d, details, index * 2 + 1, parts[-1])
    else:
        _check(not parents)
        visible = sorted(row for row in details if row[7] in r.permitted_areas)
        group = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), index * 2)
        output = (visible,)
        parts = [_chunks(d, details, index * 2, group)]
    _check(bool(output[-1]) == (seed != 0))
    return output, parts


def _chunks(d: int, rows: list[tuple], number: int, parts: list[tuple[str, str]]) -> list[tuple[str, str]]:
    # Keep each setup audit bounded, including expanded values in Trino's plan.
    if len(rows) <= 450:
        return parts
    r = release(d)
    source = f"memory.ops.input_{number}"
    columns = ", ".join(r.fields)
    chunks = []
    selects = []
    for i in range(0, len(rows), 450):
        table = number * 100 + i // 450
        chunks.append(install(r.table, r.fields, TYPES, rows[i : i + 450], "TRUE", table)[0])
        selects.append(f"SELECT {columns} FROM memory.ops.input_{table}")
    sql, view = parts[1]
    _check(sql.count(source) == 1)
    query = sql.replace(source, "(" + " UNION ALL ".join(selects) + ") AS detail_rows")
    return [*chunks, (query, view), *parts[2:]]
