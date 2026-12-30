"""Normalized workshop registers and separate ticket streams, behind scoped Trino views."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_data import NOTES
from trial.typed_requests import release

DOMAINS = (26, 27)
SEEDS = (29101, 51131, 89137)
EXCLUDED = {26: "Harbor", 27: "Grove"}


@lru_cache
def sources(domain: int, seed: int) -> tuple[tuple, tuple]:
    _check(domain in DOMAINS and seed in SEEDS)
    size = (53, 109, 177)[SEEDS.index(seed)]
    rng = Random(53479 * domain + seed)
    ids = rng.sample(range(9000, 1000000), size * 12)
    r = release(domain)
    all_areas = (*r.permitted_areas, EXCLUDED[domain])
    first, second = [], []
    for k in range(1, size + 1):
        if domain == 26 and k % 17:
            first.append((k, all_areas[k % 4]))
        if k % 13 == 0:
            continue
        base = date(2024, 2, 28) if k <= 6 else date(2026, 1, 1) + timedelta(days=rng.randrange(-390, 390))
        n = 11 if k <= 6 else rng.randint(1, 11)
        for j in range(n):
            gap = (0, 0, 1, 2, 7, 8, 8, 14, 30, 75, 120)[j] if k <= 6 else rng.randrange(k % 29 + 1)
            day = base + timedelta(days=gap)
            status = r.states[rng.randrange(3)][1]
            amount = rng.choice(
                (-12000, -1999, -500, -1, 0, 1, 499, 500, 1500, 5000, rng.randrange(-600, 9800))
            )
            units = rng.choice((0, 1, 2, 3, 5, 10, 29, 30, 59, 60, 75, 120, rng.randrange(220)))
            note = rng.choice(NOTES + ("O'Brien", "review", "HOLD ", "hold", None))
            row = (ids.pop(), k, day, status, units, amount, note)
            if domain == 26:
                second.append(row)
            else:
                target = first if (j + k) % 2 else second
                target.append((*row, rng.choice(all_areas)))
    rng.shuffle(first)
    rng.shuffle(second)
    return tuple(first), tuple(second)


def inputs(domain: int, seed: int) -> list[tuple]:
    a, b = sources(domain, seed)
    if domain == 26:
        owners = dict(a)
        rows = [(*event, owners[event[1]]) for event in b if event[1] in owners]
    else:
        rows = [*a, *b]
    result = []
    for i, k, d, s, units, cents, note, location in rows:
        if location != EXCLUDED[domain]:
            flag = note == "HOLD" if domain == 26 else note is None
            result.append((i, k, d.isoformat(), s, units, cents, note, location, flag))
    return sorted(result)


def statements(domain: int, seed: int) -> tuple[list[tuple[str, str]], str, str]:
    r = release(domain)
    raw = sources(domain, seed)
    labels = ("assets", "jobs") if domain == 26 else ("counter", "mobile")
    tables = [f"memory.ops.{label}_{seed}" for label in labels]
    columns = (("asset_id", "branch"), r.fields[:7]) if domain == 26 else (r.fields[:8], r.fields[:8])
    install = []
    for name, keys, rows in zip(tables, columns, raw, strict=True):
        values = ",".join("(" + ",".join(literal(value, "varchar") for value in row) + ")" for row in rows)
        text = {"outcome", "action_code", "note", "branch", "venue"}
        fields = ", ".join(f"CAST({c} AS varchar) AS {c}" if c in text else c for c in keys)
        query = f"SELECT {fields} FROM (VALUES {values}) AS src({','.join(keys)})"
        install.append((query, f"CREATE TABLE {name} AS "))
    permitted = ", ".join(literal(v, "varchar") for v in r.permitted_areas)
    if domain == 26:
        select = (
            "SELECT j.entry_id, j.asset_id, j.work_day, j.outcome, j.labor_minutes, j.net_cents, "
            "j.note, a.branch, COALESCE(j.note = 'HOLD', FALSE) AS verified_condition "
            f"FROM {tables[1]} j JOIN {tables[0]} a ON a.asset_id = j.asset_id "
            f"WHERE a.branch IN ({permitted})"
        )
    else:
        select = " UNION ALL ".join(
            f"SELECT {','.join(r.fields[:8])}, note IS NULL AS verified_condition "
            f"FROM {table} WHERE venue IN ({permitted})"
            for table in tables
        )
    return install, select, f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS "
