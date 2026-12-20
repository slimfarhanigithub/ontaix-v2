"""Larger ordered-calculation diagnostics on released synthetic records, without a model."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from trial.postgres_load import _check
from trial.typed_requests import release

SIZES = (1000, 10000, 100000)


def sql(n: int) -> tuple[str, str, str, str]:
    _check(n in SIZES)
    r = release(29)
    table = f"memory.ops.large_{n}"
    # Vary cardinality and tie density while keeping the physical table bounded.
    aliases = ", ".join(r.fields)
    select = f"""SELECT * FROM (
    SELECT i, i % 53, DATE_ADD('day', (i * 181 % 2503) % 293, DATE '1999-10-04'),
      CASE WHEN i % 3 = 0 THEN 'T' WHEN i % 3 = 1 THEN 'R' ELSE 'D' END,
      i * 19 % 23, i * 307 % 99991 - 50000, CAST(NULL AS VARCHAR),
      CASE WHEN i % 7 = 0 THEN 'Palm' WHEN i % 2 = 0 THEN 'Elm' ELSE 'Rose' END, TRUE
    FROM (
      SELECT CAST(100 * x + y AS BIGINT) AS i FROM UNNEST(SEQUENCE(0,{n // 100 - 1})) a(x)
      CROSS JOIN UNNEST(SEQUENCE(1,100)) b(y)
    ) numbered
    ) events({aliases})"""
    scoped = f"SELECT {aliases} FROM {table} WHERE nursery IN ('Rose','Elm','Ivy')"
    return (
        select,
        f"CREATE TABLE {table} AS ",
        scoped,
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
    )


def visible(n: int) -> list[tuple]:
    _check(n in SIZES)
    rows = []
    for i in range(1, n + 1):
        if i % 7 == 0:
            continue
        day = date(1999, 10, 4) + timedelta(days=(181 * i % 2503) % 293)
        rows.append(
            (
                i,
                i % 53,
                day.isoformat(),
                "TRD"[i % 3],
                19 * i % 23,
                (307 * i % 99991) - 50000,
                None,
                "Rose" if i % 2 else "Elm",
                True,
            )
        )
    return rows


def calculations() -> dict[str, dict]:
    return {
        "signed": dict(
            steps=[
                ["window", ["entity"], {"v0": ["row_by", ["units", "desc"], ["id", "asc"]]}],
                ["filter", ["le", "v0", 3]],
            ],
            result=["sum", "cents"],
        ),
        "stretches": dict(
            steps=[
                ["window", ["entity", "area"], {"v0": ["day_run"]}],
                ["group", ["area", "entity", "v0"], {"v1": ["distinct", "day"]}],
                ["group", ["entity", "area"], {"v2": ["max", "v1"]}],
            ],
            result=["sum", "v2"],
        ),
        "grouped": dict(
            steps=[
                ["group", ["entity", "day"], {"v0": ["count"], "v1": ["sum", "cents"]}],
                ["window", ["entity"], {"v2": ["row_by", ["v0", "desc"], ["day", "asc"]]}],
                ["filter", ["eq", "v2", 1]],
            ],
            result=["sum", "v1"],
        ),
    }


def reference(rows: list[tuple]) -> dict[str, int]:
    entities = defaultdict(list)
    dates = defaultdict(set)
    for i, lot, day, _, qty, cents, _, site, _ in rows:
        entities[lot].append((qty, i, cents, day))
        dates[lot, site].add(date.fromisoformat(day).toordinal())
    signed = stretches = grouped = 0
    for events in entities.values():
        winners = sorted(events, key=lambda e: (-e[0], e[1]))[:3]
        signed += sum(e[2] for e in winners)
        amounts = defaultdict(list)
        for _, _, c, day in events:
            amounts[day].append(c)
        peak = min(amounts, key=lambda d: (-len(amounts[d]), d))
        grouped += sum(amounts[peak])
    for days in dates.values():
        maximum = 0
        for start in days:
            if start - 1 in days:
                continue
            end = start + 1
            while end in days:
                end += 1
            maximum = max(maximum, end - start)
        stretches += maximum
    return dict(signed=signed, stretches=stretches, grouped=grouped)
