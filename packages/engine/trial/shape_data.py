"""Synthetic releases. No questions or expected answers are used to generate data."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.shape_requests import DOMAINS, linked, release, spec
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

SEEDS = (1373, 3371, 7741, 9173)


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and seed in SEEDS)
    r = release(d)
    k = SEEDS.index(seed)
    rng = Random(seed * 103 + d)
    total = (27, 83, 147, 233)[k]
    max_count = (4, 9, 13, 16)[k]
    hidden = spec(d)["excluded"][-1]
    ids = rng.sample(range(1, 10000000), total * max_count)
    roots = rng.sample(range(100, 900000), total)
    parents, details = [], []
    for i, ref in enumerate(roots):
        opened = (date(2024, 2, 27), date(2024, 12, 29), date(2025, 1, 25))[i % 3]
        if i > 5:
            opened += timedelta(days=rng.randrange(-100, 131))
        if d == 31:
            region = "Coast" if i % 11 == 10 else rng.choice(linked().permitted_zones)
            budget = rng.choice((0, 1200, 3200, 3200, 6000, rng.randrange(251, 8700)))
            parents.append((ref, opened.isoformat(), budget, region))
        if d == 31 and i % 9 == 8:
            count = 0
        elif i in (0, 1, 2):
            count = max_count
        else:
            count = rng.randint(1, max_count)
        for t in range(count):
            if i < 3:
                offset = (0, 0, 1, 2, 3, 7, 8, 9, 9, 12, 13, 14, 16, 24, 31, 31)[t]
                code = r.states[(i + t) % 3][1]
            else:
                offset = rng.randrange(1 + i % 19)
                code = rng.choice(r.states)[1]
            day = (opened + timedelta(days=offset)).isoformat()
            units = rng.choice((0, 1, 2, 4, 7, 10, 20, 20, 40, rng.randrange(51)))
            cents = rng.choice((-2000, -10, 0, 15, 100, 999, 1200, 1200, 2900, rng.randrange(-800, 6500)))
            area = hidden if i % 13 == 12 or rng.randrange(8) == 0 else rng.choice(r.permitted_areas)
            if i < 3:
                area = r.permitted_areas[i]
            note = rng.choice(
                (
                    None,
                    "",
                    " ",
                    "\t",
                    " \t ",
                    "HOLD",
                    "hold",
                    "HOLD ",
                    "XHOLD",
                    "A\nHOLD",
                    "HOLD\nA",
                    "A\nHOLD\nB",
                    "O'Brien",
                    "ok",
                    "OK",
                    "\n",
                )
            )
            if i == 0 and t == 1:
                details.append((ids.pop(), *details[-1][1:]))
            else:
                details.append(
                    (ids.pop(), ref, day, code, units, cents, note, area, is_flag(note, r.definition))
                )
    index = d * 10 + k
    if d == 31:
        for i, key in enumerate((None, 99000001)):
            details.append((99000002 + i, key, "2025-01-01", "F", 31, 90000, "", "Zinc", True))
        rng.shuffle(parents)
        rng.shuffle(details)
        output = project(linked(), parents, details)
        parts = commands(linked(), parents, details, index)
        parts[-1] = _chunks(d, details, index * 2 + 1, parts[-1])
        return output, parts
    rng.shuffle(details)
    visible = sorted(row for row in details if row[7] in r.permitted_areas)
    _check(len({row[0] for row in details}) == len(details))
    group = install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), index * 2)
    return (visible,), [_chunks(d, details, index * 2, group)]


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
