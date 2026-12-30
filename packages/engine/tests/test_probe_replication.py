"""Cross-check a shared run of directed join probes against SQL and independent key counts."""

import sqlite3
from contextlib import closing
from itertools import permutations

import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import TableRef
from trial.run_hybrid import FrozenProbes
from trial.trino_source import TrinoMetadataSource

_TABLES = (
    TableRef(source="erp", schema_name="sales", table="orders"),
    TableRef(source="store", schema_name="sales", table="orders"),
    TableRef(source="erp", schema_name="archive", table="orders"),
    TableRef(source="erp", schema_name="sales", table="returns"),
)
type _Column = tuple[TableRef, str]
type _Values = list[str | int | None]


class _Source(TrinoMetadataSource):
    """Run the trial's aggregate in SQLite, retaining catalog and schema in each table name."""

    def __init__(self, db: sqlite3.Connection) -> None:
        super().__init__()
        self.db = db
        self.calls = 0

    def query(self, sql: str) -> list[tuple]:
        tree = sqlglot.parse_one(sql, read="trino")
        for table in tree.find_all(exp.Table):
            name = f"{table.catalog}.{table.db}.{table.name}"
            table.set("this", exp.to_identifier(name, quoted=True))
            table.set("db", None)
            table.set("catalog", None)
        self.calls += 1
        return self.db.execute(tree.sql(dialect="sqlite")).fetchall()


def _populate(db: sqlite3.Connection) -> dict[_Column, _Values]:
    columns: dict[_Column, _Values] = {}
    for index, table in enumerate(_TABLES):
        rows: list[tuple[str | None, int | None]] = [
            ("1", 1),
            ("1", 1),
            ("01", None),
            (" 1 ", 2),
            (None, 3),
            ("99", 4),
            ("99", None),
        ]
        rows.extend((str(key), key + index) for key in range(2, 5 + index * 3))
        db.execute(f'CREATE TABLE "{table.qualified}" (parent_ref TEXT, record_id INTEGER)')
        db.executemany(f'INSERT INTO "{table.qualified}" VALUES (?, ?)', rows)
        columns[table, "parent_ref"] = [ref for ref, _ in rows]
        columns[table, "record_id"] = [key for _, key in rows]
    return columns


def _counts(refs: _Values, targets: _Values) -> tuple[int, int, int]:
    keys = {str(value) for value in targets if value is not None}
    filled = [str(value) for value in refs if value is not None]
    missing = [value for value in filled if value not in keys]
    return len(filled), len(missing), len(set(missing))


def test_only_exact_directed_probes_are_shared_and_only_within_one_run() -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        columns = _populate(db)
        pairs = list(permutations(columns, 2))
        requests = pairs + list(reversed(pairs)) + pairs[::2]
        source = _Source(db)
        direct = [source.join_profile(*left, *right) for left, right in requests]
        assert source.calls == len(requests)

        probes = FrozenProbes(source)
        for (left, right), uncached in zip(requests, direct, strict=True):
            # Equivalent table references may be deserialized separately by each engine.
            a, x = left
            b, y = right
            actual = probes.join_profile(a.model_copy(), x, b.model_copy(), y)
            assert actual == uncached, (left, right)
            counts = _counts(columns[left], columns[right])
            assert (actual.rows, actual.unmatched, actual.missing_targets) == counts, (left, right)
        checks = source.calls - len(requests)
        assert checks == len(set(requests))

        start = (_TABLES[0], "parent_ref")
        end = (_TABLES[1], "record_id")
        before = probes.join_profile(*start, *end)
        db.execute(f'INSERT INTO "{end[0].qualified}" (record_id) VALUES (99)')
        columns[end].append(99)
        assert probes.join_profile(*start, *end) == before
        assert source.calls == len(requests) + checks
        after = FrozenProbes(source).join_profile(*start, *end)
        assert source.calls == len(requests) + checks + 1
        assert after != before
        assert (after.rows, after.unmatched, after.missing_targets) == _counts(columns[start], columns[end])
