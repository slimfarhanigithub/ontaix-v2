"""Run admitted statements on an in-memory SQLite copy of a population, for a rehearsal only.

The comparison reads through Trino. This module stands in for it where a rehearsal runs without
a coordinator: it loads the scoped tables of one population under the release's own table and
column names and runs the statement after the mechanical adaptation of `span_staged_eval`. A
statement that SQLite cannot prepare or run is reported as not run ("plan"), never as a figure:
the two dialects differ, so a rehearsal on SQLite can only undercount what Trino would read.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from time import perf_counter_ns

from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.related import RelatedRelease
from trial.end_to_end import require
from trial.portable_fixtures import binding
from trial.span_staged_eval import _adapt

_DETAIL = ("INTEGER PRIMARY KEY", "INTEGER", "TEXT", "TEXT", "INTEGER", "INTEGER", "TEXT", "TEXT", "INTEGER")
_PARENT = ("INTEGER PRIMARY KEY", "TEXT", "INTEGER", "TEXT")

Population = Callable[[int, int], tuple[tuple[list[tuple], ...], list]]


def load(d: int, tables: tuple[list[tuple], ...]) -> sqlite3.Connection:
    """A private database holding the scoped tables of one population of a business."""
    release = binding(d)
    paired = isinstance(release, RelatedRelease)
    event = release.detail if isinstance(release, RelatedRelease) else release
    require(len(tables) == 1 + int(paired))
    db = sqlite3.connect(":memory:")
    parts: list[tuple[str, tuple[str, ...], tuple[str, ...], list[tuple]]] = [
        (event.table, event.fields, _DETAIL, tables[-1])
    ]
    if isinstance(release, RelatedRelease):
        parts.append((release.parent_table, release.parent_fields, _PARENT, tables[0]))
    for table, fields, kinds, rows in parts:
        name = table.split(".")[-1]
        columns = ", ".join(f"{field} {kind}" for field, kind in zip(fields, kinds, strict=True))
        db.execute(f"CREATE TABLE {name} ({columns})")
        marks = ", ".join("?" * len(fields))
        db.executemany(f"INSERT INTO {name} VALUES ({marks})", [tuple(row) for row in rows])
    db.commit()
    return db


class Local:
    """A read path over SQLite with the signature the grading expects."""

    def __init__(self, population: Population):
        self.population = population
        self.open: dict[tuple[int, int], sqlite3.Connection] = {}
        self.not_run: list[tuple[int, int, str]] = []

    def close(self) -> None:
        for db in self.open.values():
            db.close()
        self.open.clear()

    def execute(self, d: int, seed: int, sql: str) -> tuple[list, int, str | None]:
        key = (d, seed)
        if key not in self.open:
            self.open[key] = load(d, self.population(d, seed)[0])
        start = perf_counter_ns()
        try:
            rows = [list(row) for row in self.open[key].execute(_adapt(sql)).fetchall()]
        except (sqlite3.Error, SqlglotError, ValueError, TypeError, AttributeError) as stop:
            self.not_run.append((d, seed, type(stop).__name__))
            return [], perf_counter_ns() - start, "plan"
        return rows, perf_counter_ns() - start, None
