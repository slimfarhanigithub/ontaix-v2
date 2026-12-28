"""Authored controls for known event regressions. Independent of model scoring."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.guided_data import DOMAINS, EXCLUDED, SEEDS, inputs
from trial.guided_stress import source as stress
from trial.guided_truth import compare
from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES, release

POPULATIONS = range(12)


def state(code: str) -> list:
    return ["eq", "status", ["state", code]]


def longest(code: str, place: str) -> dict:
    return dict(
        steps=[
            ["filter", ["and", state(code), ["eq", "area", ["place", place]]]],
            ["window", [], {"v0": ["day_run"]}],
            ["group", ["v0"], {"v1": ["distinct", "day"]}],
            ["group", [], {"v2": ["max", "v1"]}],
        ],
        result=["sum", "v2"],
    )


def controls(d: int) -> dict[int, dict]:
    _check(d in DOMAINS)
    if d == 28:
        return {
            23: longest("P", "Ash"),
            34: dict(
                steps=[
                    ["window", ["entity", "area"], {"v0": ["min", ["if", state("P"), "day"]]}],
                ],
                result=["count_if", ["and", state("I"), ["lt", "v0", "day"]]],
            ),
        }
    return {
        8: longest("T", "Rose"),
        11: dict(
            result=["count_if", ["and", "flag", ["not", ["null", "note"]], ["not", ["exact", "note", ""]]]]
        ),
        14: dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {"v0": ["min", ["if", state("R"), "day"]], "v1": ["min", ["if", state("D"), "day"]]},
                ],
            ],
            result=["count_if", ["ge", ["days", "v0", "v1"], 7]],
        ),
        19: dict(
            steps=[
                ["window", ["entity"], {"v0": ["row", "desc"]}],
                ["filter", ["eq", "v0", 1]],
            ],
            result=["sum", "cents"],
        ),
        27: dict(
            steps=[
                ["filter", state("D")],
                ["window", [], {"v0": ["row_by", ["units", "desc"], ["id", "asc"]]}],
                ["filter", ["le", "v0", 5]],
            ],
            result=["sum", "units"],
        ),
        35: dict(
            steps=[
                ["group", ["day"], {"v0": ["count"], "v1": ["sum", ["if", state("R"), "units", 0]]}],
                ["window", [], {"v2": ["row_by", ["v0", "desc"], ["day", "asc"]]}],
                ["filter", ["eq", "v2", 1]],
            ],
            result=["sum", "v1"],
        ),
    }


def _row(
    d: int,
    identifier: int,
    entity: int,
    day: date,
    code: str,
    units: int,
    cents: int,
    note: str | None,
    area: str,
) -> tuple:
    return (
        identifier,
        entity,
        day.isoformat(),
        code,
        units,
        cents,
        note,
        area,
        is_flag(note, release(d).definition),
    )


def new_rows(d: int, k: int) -> list[tuple]:
    if k == 5:
        return []
    if k == 6:
        # A duplicate on leap day, a date gap and two equally busy days.
        rows = []
        for i, offset in enumerate([0, 1, 1, 2, 4, 4, 7, 9, 10, 11, 13, 14], 1):
            code = ("I" if i in (3, 6) else "P") if d == 28 else "TTRTDRDDDDDD"[i - 1]
            rows.append(
                _row(
                    d,
                    100 - i,
                    1,
                    date(2024, 2, 28) + timedelta(days=offset),
                    code,
                    100 if i > 6 else i,
                    -i,
                    "\t " if i % 2 else "",
                    release(d).permitted_areas[0],
                )
            )
        return rows
    rng = Random(97033 * d + k)
    r = release(d)
    start = (
        date(1969, 12, 24),
        date(1999, 12, 24),
        date(2000, 2, 22),
        date(2023, 1, 27),
        date(2027, 12, 28),
    )[k - 7]
    n = (11, 33, 78, 149, 326)[k - 7]
    ids = rng.sample(range(100, 99999), n)
    return [
        _row(
            d,
            i,
            rng.randint(1, k),
            start + timedelta(days=rng.randrange(24)),
            rng.choice(r.states)[1],
            rng.choice([0, 7, 17, 17, 30, 91]),
            rng.randint(-6000, 6000),
            rng.choice([None, "", " ", "\t", " \t ", "HOLD", "\n"]),
            rng.choice(r.permitted_areas),
        )
        for i in ids
    ]


@lru_cache
def source(d: int, k: int) -> tuple[list[tuple], tuple]:
    _check(d in DOMAINS and k in POPULATIONS)
    if k < 3:
        rows = inputs(d, SEEDS[k])
    elif k < 5:
        rows = stress(d, k - 3)[0]
    else:
        rows = sorted(new_rows(d, k))
    _check(len({row[0] for row in rows}) == len(rows))
    _check(all(row[7] in release(d).permitted_areas for row in rows))
    return rows, compare(d, rows)


def statements(d: int, k: int) -> tuple[str, str, str, str]:
    r = release(d)
    rows, _ = source(d, k)
    # This additional location must remain outside the visible view, even on the empty case.
    hidden = _row(
        d, 10000000, 1, date(2024, 2, 29), "P" if d == 28 else "D", 900000, 800000, " ", EXCLUDED[d][0]
    )
    table = f"memory.ops.sequence_{d}_{k}"

    def cell(x, kind):
        if kind == "boolean":
            return "TRUE" if x else "FALSE"
        return literal(date.fromisoformat(x) if kind == "date" else x, kind)

    data = ",".join(
        "(" + ",".join(cell(x, t) for x, t in zip(row, TYPES, strict=True)) + ")" for row in [*rows, hidden]
    )
    columns = ", ".join(r.fields)
    fields = ", ".join(f"CAST({c} AS {t}) AS {c}" for c, t in zip(r.fields, TYPES, strict=True))
    select = f"SELECT {fields} FROM (VALUES {data}) AS src({columns})"
    permitted = ", ".join(literal(v, "varchar") for v in r.permitted_areas)
    filtered = f"SELECT {columns} FROM {table} WHERE {r.fields[7]} IN ({permitted})"
    return (
        select,
        f"CREATE TABLE {table} AS ",
        filtered,
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
    )
