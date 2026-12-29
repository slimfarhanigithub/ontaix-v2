"""Run or audit only the registered synthetic query target grid on an isolated Trino 484."""

from __future__ import annotations

import json
import re
from typing import Any

from ontaix_engine.analytics.query_targets import Prepared
from trial.meter_score import verify_event
from trial.postgres_load import _check
from trial.query_target_study import SCOPES, grid, population, reference, render
from trial.typed_stats import _timings

SEEDS = (0, 3, 31)
TABLE = "memory.ops.sales"
CHECKS = ("EXPLAIN (TYPE VALIDATE) ", "EXPLAIN (TYPE DISTRIBUTED, FORMAT JSON) ", "")


def queries():
    for selection in grid():
        for scope in SCOPES:
            yield selection, scope, render(selection, scope)[0]


def _literal(value: str | int | None) -> str:
    if value is None:
        return "NULL"
    if type(value) is int:
        return str(value)
    if type(value) is not str or not re.fullmatch(r"[A-Z0-9_-]+", value):
        raise ValueError("Not a synthetic member or ISO date")
    return "'" + value + "'"


def statement(plan: Prepared, step: int = 2) -> str:
    _check(plan.target == "trino" and step in range(3))
    text = plan.statement
    return (
        CHECKS[step]
        + "EXECUTE IMMEDIATE '"
        + text.replace("'", "''")
        + "' USING "
        + ", ".join(map(_literal, plan.arguments))
    )


def setup(seed: int) -> list[str]:
    _check(seed in SEEDS)
    result = [f"CREATE TABLE {TABLE} (area VARCHAR, outlet VARCHAR, sold DATE, amount BIGINT, units BIGINT)"]
    values = []
    for region, shop, sold, amount, units in population(seed):
        values.append(
            "("
            + ", ".join(
                (
                    _literal(region),
                    _literal(shop),
                    "DATE " + _literal(sold.isoformat()),
                    _literal(amount),
                    _literal(units),
                )
            )
            + ")"
        )
    if values:
        result.append(f"INSERT INTO {TABLE} VALUES " + ", ".join(values))
    return result


def read(rows: list, types: list) -> list[tuple]:
    decimal = types[-1] in ("decimal(38,0)", "decimal(38, 0)")
    _check(decimal or types[-1] == "bigint")
    result = []
    for row in rows:
        _check(len(row) == len(types))
        n = row[-1]
        if n is not None and decimal:
            _check(isinstance(n, str) and re.fullmatch(r"-?\d+", n) is not None)
            n = int(n)
        _check(type(n) is int or n is None)
        result.append((*row[:-1], n))
    return result


def run(send, audit: list, write):
    def setup_one(command: str):
        audit.clear()
        send(command, "t001_setup")
        write(dict(setup=command, audit=audit))

    setup_one("CREATE SCHEMA memory.ops")
    for seed in SEEDS:
        if seed:
            setup_one(f"DROP TABLE {TABLE}")
        for command in setup(seed):
            setup_one(command)
        for i, (_, _, plan) in enumerate(queries()):
            audit.clear()
            validated = send(statement(plan, 0))
            _check(validated == [(True,)])
            distributed = send(statement(plan, 1))
            _check(len(distributed) == 1 and bool(json.loads(distributed[0][0])))
            rows = send(statement(plan))
            write(dict(seed=seed, index=i, rows=rows, audit=audit))
        print("Verified", seed, flush=True)


def replay(records: list[dict[str, Any]]) -> dict:
    stream = iter(records)
    seen = set()
    times = []
    errors = []

    def setup_one(command: str):
        row = next(stream)
        _check(row["setup"] == command)
        (event,) = row["audit"]
        verify_event(event, seen, command, user="t001_setup", catalogs=tuple(event["inputs"]))
        _check(set(event["inputs"]) <= {"memory"})

    setup_one("CREATE SCHEMA memory.ops")
    for seed in SEEDS:
        if seed:
            setup_one(f"DROP TABLE {TABLE}")
        for command in setup(seed):
            setup_one(command)
        for i, (selection, scope, plan) in enumerate(queries()):
            row = next(stream)
            _check(row["seed"] == seed and row["index"] == i and len(row["audit"]) == 3)
            for step, event in enumerate(row["audit"]):
                verify_event(event, seen, statement(plan, step), catalogs=("memory",) if step == 2 else ())
            final = row["audit"][-1]
            times.append(final["ns"])
            expected_types = ["date" if key == "day" else "varchar" for key in selection.group_by]
            _check(final["types"][:-1] == expected_types)
            _check((final["types"][-1] == "bigint") == (selection.metric == "units"))
            actual = read(row["rows"], final["types"])
            if selection.top is None:
                actual.sort()
            if actual != reference(selection, scope, population(seed)):
                errors.append([seed, i])
    _check(next(stream, None) is None and len(times) == 360)
    return dict(observations=len(times), events=len(seen), mismatches=errors, timings=_timings(times))
