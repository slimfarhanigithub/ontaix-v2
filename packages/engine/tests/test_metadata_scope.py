"""Evaluate the submitted metadata SQL before any filtering of the rows by the adapter."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from itertools import combinations, product

import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import TableRef
from trial.trino_source import TrinoMetadataSource

_SOURCES = ("erp", "warehouse", 'Dépôt "Nord"')
_SCHEMAS = ("live", "archive", "L'été")
_NAMES = ("orders", "line items", 'prix d\'achat "net"')
_INVENTORY = {
    TableRef(source=source, schema_name=schema, table=name): (
        ("z_id", "bigint"),
        ("nom d'article", f"varchar({index + 40})"),
        ("amount", "decimal(12,2)"),
    )
    for index, (source, schema, name) in enumerate(product(_SOURCES, _SCHEMAS, _NAMES))
}


def _requests() -> Iterator[tuple[TableRef, ...]]:
    choices = (
        TableRef(source="erp", schema_name="live", table="line items"),
        TableRef(source="warehouse", schema_name="archive", table="orders"),
        TableRef(source="erp", schema_name="archive", table="orders"),
        TableRef(source="warehouse", schema_name="live", table=_NAMES[2]),
        TableRef(source="erp", schema_name="live", table=_NAMES[2]),
        TableRef(source="warehouse", schema_name="L'été", table="line items"),
        TableRef(source=_SOURCES[2], schema_name="archive", table="orders"),
    )
    for size in range(len(choices) + 1):
        yield from combinations(choices, size)
    absent = TableRef(source="erp", schema_name="live", table="retired")
    yield (absent,)
    yield choices[:2] + (absent, choices[0])


def _populate(db: sqlite3.Connection) -> None:
    for index, source in enumerate(_SOURCES):
        db.execute(
            f"CREATE TABLE inventory_{index} "
            "(table_schema TEXT, table_name TEXT, column_name TEXT, data_type TEXT, ordinal_position INTEGER)"
        )
        for ref, columns in _INVENTORY.items():
            if ref.source == source:
                # Physical insertion order and alphabetical order both differ from ordinal position.
                rows = [(ref.schema_name, ref.table, *column, n) for n, column in enumerate(columns, 1)]
                db.executemany(f"INSERT INTO inventory_{index} VALUES (?, ?, ?, ?, ?)", reversed(rows))


class _Source(TrinoMetadataSource):
    def __init__(self, db: sqlite3.Connection) -> None:
        super().__init__()
        self.db = db
        self.reads: dict[str, list[tuple]] = {}

    def query(self, sql: str) -> list[tuple]:
        tree = sqlglot.parse_one(sql, read="trino")
        (table,) = tree.find_all(exp.Table)
        assert (table.db, table.name) == ("information_schema", "columns")
        source = table.catalog
        assert source not in self.reads, f"Repeated metadata query for {source!r}"
        table.replace(exp.to_table(f"inventory_{_SOURCES.index(source)}"))
        rows = self.db.execute(tree.sql(dialect="sqlite")).fetchall()
        self.reads[source] = rows.copy()
        return rows


def test_only_requested_pairs_leave_each_catalog() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        _populate(db)
        for refs in _requests():
            reader = _Source(db)
            result = reader.tables(refs)
            sources = dict.fromkeys(ref.source for ref in refs)
            assert reader.reads.keys() == sources.keys()
            expected = []
            for source in sources:
                selected = [ref for ref in refs if ref.source == source and ref in _INVENTORY]
                expected.extend((ref, _INVENTORY[ref]) for ref in selected)
                rows = [
                    (ref.schema_name, ref.table, *column)
                    for ref in set(selected)
                    for column in _INVENTORY[ref]
                ]
                assert sorted(reader.reads[source]) == sorted(rows), (source, refs)
            actual = [(table.ref, tuple((col.name, col.type) for col in table.columns)) for table in result]
            assert actual == expected, refs
