"""Compare T-001 join aggregates against direct counts over repeatable, synthetic data."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from random import Random

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import TableRef
from trial.trino_source import TrinoMetadataSource

LINES = TableRef(source="warehouse", schema_name="main", table='order "lines"')
ORDERS = TableRef(source="erp", schema_name="main", table="order")


class LocalSource(TrinoMetadataSource):
    """Parse each submitted Trino statement and run its aggregates in SQLite."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.statements: list[str] = []

    def query(self, sql: str) -> list[tuple]:
        self.statements.append(sql)
        (tree,) = sqlglot.parse(sql, read="trino")
        assert isinstance(tree, exp.Select)
        tables = list(tree.find_all(exp.Table))
        assert {(t.catalog, t.db, t.name) for t in tables} == {
            (ref.source, ref.schema_name, ref.table) for ref in (LINES, ORDERS)
        }
        for table in tables:
            table.set("catalog", None)
        # SQLGlot renders count_if as a conditional sum and arbitrary as max for SQLite.
        [(rows, unmatched, missing, left, right)] = self.db.execute(tree.sql(dialect="sqlite")).fetchall()
        # Emulate Trino's declared types when SQLite has no non-null representative.
        if not rows:
            assert left == "null"
            left = "text"
        if rows == unmatched:
            assert right == "null"
            right = "integer"
        return [(rows, unmatched, missing, left, right)]


def _cases() -> Iterator[tuple[list[str | None], list[int | None]]]:
    yield [], []
    yield [None, None], [None, 1]
    yield ["0", "0", "1", None], []
    yield ["01", "1", "1", "2", "2", "3", None], [1, 1, None]
    rng = Random(20261219)
    for _ in range(50):
        lines = rng.choices([None, "", "0", "00", "1", "2", "-1", "x", "X", "O'Brien"], k=rng.randrange(50))
        orders = rng.choices([None, -1, 0, 1, 2, 3], k=rng.randrange(15))
        yield lines, orders


@pytest.mark.parametrize(("lines", "orders"), list(_cases()))
def test_join_counts_and_types_in_one_statement(lines: list[str | None], orders: list[int | None]) -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute('CREATE TABLE "order ""lines""" ("order ""ref""" TEXT)')
        db.execute('CREATE TABLE "order" ("order id" INTEGER)')
        db.executemany('INSERT INTO "order ""lines""" VALUES (?)', [(ref,) for ref in lines])
        db.executemany('INSERT INTO "order" VALUES (?)', [(key,) for key in orders])
        source = LocalSource(db)
        profile = source.join_profile(LINES, 'order "ref"', ORDERS, "order id")
        assert len(source.statements) == 1

    keys = {str(key) for key in orders if key is not None}
    filled = [ref for ref in lines if ref is not None]
    missing = [ref for ref in filled if ref not in keys]
    assert profile.rows == len(filled)
    assert profile.unmatched == len(missing)
    assert profile.missing_targets == len(set(missing))
    assert (profile.from_type, profile.to_type) == ("text", "integer")
