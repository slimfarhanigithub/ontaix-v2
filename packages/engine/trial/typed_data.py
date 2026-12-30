"""Synthetic event sources. No selection labels or expected answers."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_requests import SEEDS, TYPES, release

NOTES = (
    None,
    "",
    " ",
    "\t",
    " \t ",
    "x",
    " x ",
    "x\t",
    "\u00a0",
    "HOLD",
    "HOLD\nx",
    "z\nHOLD",
    "HOLD\n",
    "HOLD\r\n",
    " HOLD",
    "A\nHOLD\nB",
    "HOLDING",
    "x\u2003",
)
SIZES = (24, 57, 112)


def classified(note: str | None, rule: str) -> bool:
    if rule == "absent":
        return note is None
    if rule == "blank":
        return note is None or all(c in " \t" for c in note)
    if rule == "marker":
        return note == "HOLD"
    _check(rule == "line")
    return "\nHOLD\n" in "\n" + (note or "") + "\n"


@lru_cache(maxsize=60)
def rows(domain: int, seed: int) -> tuple[tuple, ...]:
    r = release(domain)
    size = SIZES[SEEDS.index(seed)]
    rng = Random(10000 * seed + domain)
    ids = rng.sample(range(100, 99999), 8 * size)
    data = []
    for parent in range(size):
        length = 8 if parent < 4 else rng.randrange(1, 9)
        first = date(2024, 2, 28) + timedelta(days=rng.randrange(-720, 480) if parent else 0)
        for j in range(length):
            serial = ids.pop()
            day = first + timedelta(days=(j // 3 if parent < 4 else rng.randrange(1 + parent % 5)))
            state = j % 3 if parent < 4 else rng.randrange(3)
            region = parent % 3 if parent < 4 else rng.randrange(3)
            units = rng.choice([0, 5, 9, 10, 11, 45, rng.randrange(500)])
            cost = rng.choice([0, 4999, 5000, 5001, units * rng.randrange(5, 70)])
            note = NOTES[len(data) % len(NOTES)] if parent < 4 else rng.choice(NOTES)
            data.append(
                (
                    serial,
                    parent + 1,
                    day,
                    str(state),
                    units,
                    cost,
                    note,
                    str(region),
                    classified(note, r.definition),
                )
            )
    rng.shuffle(data)
    return tuple(data)


def inputs(domain: int, seed: int) -> list[list]:
    r = release(domain)
    return [
        [i, k, d.isoformat(), r.states[int(s)][1], u, c, n, r.areas[int(a)], b]
        for i, k, d, s, u, c, n, a, b in rows(domain, seed)
    ]


def statements(domain: int, seed: int) -> tuple[str, str, str, str, str]:
    r = release(domain)

    def lit(x, t):
        if t == "boolean":
            return "TRUE" if x else "FALSE"
        if t == "date":
            return literal(date.fromisoformat(x), t)
        return literal(x, t)

    vals = ",".join(
        "(" + ",".join(lit(x, t) for x, t in zip(row, TYPES, strict=True)) + ")"
        for row in inputs(domain, seed)
    )
    fields = ",".join(r.fields)
    select = ",".join(
        f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n for n, t in zip(r.fields, TYPES, strict=True)
    )
    stage = f"{r.table}_{seed}"
    return (
        f"SELECT {select} FROM (VALUES {vals}) AS d({fields})",
        f"CREATE TABLE {stage} AS ",
        f"SELECT * FROM {stage}",
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
        f"SELECT * FROM {r.table}",
    )


def metadata(domain: int) -> str:
    name = release(domain).table.split(".")[-1]
    return (
        "SELECT column_name, data_type FROM memory.information_schema.columns "
        f"WHERE table_schema = 'ops' AND table_name = '{name}' ORDER BY ordinal_position"
    )
