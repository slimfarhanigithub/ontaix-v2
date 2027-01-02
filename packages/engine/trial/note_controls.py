"""Deterministic Trino controls for exact text and missing notes, outside model scoring."""

from datetime import date

from ontaix_engine.analytics.calculation import compile_calculation
from trial.note_oracle import TEXT_CASES, expected_answers, make_events
from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_literal import materialize
from trial.typed_reader import permits
from trial.typed_requests import release


def statements(k: int) -> tuple[str, str, str, str]:
    return release_statements(26, k, make_events(k))


def release_statements(domain: int, k: int, rows: list[tuple]) -> tuple[str, str, str, str]:
    _check(type(k) is int and k >= 0 and domain in (26, 27))
    r = release(domain)
    table = f"memory.ops.note_inputs_{k}"
    data = []
    for i, entity, day, status, units, cents, note, area, flag in rows:
        cells = [i, entity, date.fromisoformat(day), status, units, cents, note, area]
        fields = ", ".join(literal(value, "varchar") for value in cells)
        data.append("(" + fields + ", " + str(flag).upper() + ")")
    columns = ", ".join(r.fields)
    select = f"SELECT {columns} FROM (VALUES {', '.join(data)}) AS src({columns})"
    source = f"SELECT {columns} FROM {table}"
    return (
        select,
        f"CREATE TABLE {table} AS ",
        source,
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
    )


def checks(k: int) -> list[tuple[str, int]]:
    first, second, _, _ = TEXT_CASES[k]
    absent = ["null", "note"]
    empty = ["exact", "note", ""]
    hold = ["exact", "note", "HOLD"]
    a = ["exact", "note", first]
    b = ["exact", "note", second]
    plans = [
        {"result": ["count_if", absent]},
        {"result": ["count_if", empty]},
        {"result": ["count_if", hold]},
        {"steps": [["filter", ["not", hold]]], "result": ["distinct", "entity"]},
        {"steps": [["filter", ["not", ["or", absent, empty, hold]]]], "result": ["sum", "cents"]},
        {"result": ["count_if", a]},
        {"steps": [["filter", ["or", a, b]]], "result": ["distinct", "entity"]},
        {"steps": [["filter", ["not", b]]], "result": ["sum", "cents"]},
    ]
    outputs = expected_answers(make_events(k), first, second)
    result = []
    for plan, expected in zip(plans, outputs.values(), strict=True):
        sql = materialize(compile_calculation(plan, release(26)))
        _check(permits(26, sql))
        result.append((sql, expected))
    return result


def intervals(k: int) -> list[tuple[str, int]]:
    """Order-sensitive parameter checks on the independent text populations."""
    _, _, a, b = TEXT_CASES[k]
    result = []
    grouped = sorted(make_events(k), key=lambda row: (row[1], row[2], row[0]))
    for left, right in ((a, b), (b, a), (a, a)):
        # In each entity compare two conditionally chosen dates. A missing
        # predecessor makes the interval null unless both choose today.
        want = 0
        for older, newer in zip(grouped, grouped[1:], strict=False):
            if older[1] == newer[1]:
                start = newer if newer[6] == left else older
                end = newer if newer[6] == right else older
                want += (date.fromisoformat(end[2]) - date.fromisoformat(start[2])).days
        plan = {
            "steps": [["window", ["entity"], {"v0": ["lag", "day", 1]}]],
            "result": [
                "sum",
                [
                    "days",
                    ["if", ["exact", "note", left], "day", "v0"],
                    ["if", ["exact", "note", right], "day", "v0"],
                ],
            ],
        }
        sql = materialize(compile_calculation(plan, release(26)))
        _check(permits(26, sql))
        result.append((sql, want))
    return result
