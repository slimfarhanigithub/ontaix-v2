"""The trial may only return values supported by the selected column profile."""

import sqlite3
from contextlib import closing

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from trial import common, truth
from trial.trino_source import TrinoMetadataSource


class Profiles(TrinoMetadataSource):
    def __init__(
        self, db: sqlite3.Connection, ref: TableRef, extra: tuple[str, ...], enabled: bool = True
    ) -> None:
        super().__init__(frequent_values=enabled)
        self.db = db
        self.ref = ref
        self.extra = extra
        self.reads: list[list[tuple]] = []

    def query(self, sql: str) -> list[tuple]:
        (tree,) = sqlglot.parse(sql, read="trino")
        assert tree is not None
        for table in tree.find_all(exp.Table):
            assert (table.catalog, table.db, table.name) == (
                self.ref.source,
                self.ref.schema_name,
                self.ref.table,
            )
            table.replace(exp.to_table("records"))
        cmd = tree.sql(dialect="sqlite")
        self.db.execute("EXPLAIN QUERY PLAN " + cmd)
        rows = self.db.execute(cmd).fetchall()
        self.reads.append(rows)
        if len(self.reads) == 1 and self.extra:
            self.db.executemany("INSERT INTO records VALUES (?)", [(value,) for value in self.extra])
        return rows


@pytest.mark.parametrize(
    ("n", "extra", "enabled", "requests", "expected"),
    [
        (0, (), True, 1, ()),
        (2, (), True, 2, ("B", "A")),
        (12, (), True, 2, ("B", "A", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L")),
        (13, (), True, 1, ()),
        (2, (), False, 1, ()),
        (2, ("B",), True, 2, ()),
        (2, ("C",), True, 2, ()),
        (2, tuple(str(i) for i in range(500)), True, 2, ()),
    ],
)
@pytest.mark.parametrize("name", ["status", 'driver\'s "state"'])
def test_profile_reads_only_stable_low_cardinality_values(
    n: int, extra: tuple[str, ...], enabled: bool, requests: int, expected: tuple[str, ...], name: str
) -> None:
    ref = TableRef(source='fleet "east"', schema_name="day's end", table="trips.Δ")
    table = CatalogTable(ref=ref, columns=(CatalogColumn(name=name, type="varchar"),))
    with closing(sqlite3.connect(":memory:")) as db:
        column = '"' + name.replace('"', '""') + '"'
        db.execute(f"CREATE TABLE records ({column} text)")
        entries = [chr(65 + i) for i in range(n)] + (["B"] if n else [])
        db.executemany("INSERT INTO records VALUES (?)", [(item,) for item in entries + [None]])
        source = Profiles(db, ref, extra, enabled)
        profile = source.profile(table)
        assert len(source.reads) == requests and profile.rows == len(entries) + 1
        (field,) = profile.columns
        assert (field.column.name, field.filled, field.distinct) == (name, len(entries), n)
        assert field.values == expected
        if requests == 2:
            assert len(source.reads[1]) == len(expected)


def test_scope_preserves_catalog_and_literal_schema_names(monkeypatch: pytest.MonkeyPatch) -> None:
    catalog = 'Dispatch "Europe"'
    schemas = ("daily", "Nadia's files")
    monkeypatch.setattr(truth, "SCHEMAS", {catalog: schemas})

    class Inventory(TrinoMetadataSource):
        def query(self, sql: str) -> list[tuple]:
            (tree,) = sqlglot.parse(sql, read="trino")
            assert isinstance(tree, exp.Select)
            (table,) = tree.find_all(exp.Table)
            assert (table.catalog, table.db, table.name) == (catalog, "information_schema", "tables")
            (condition,) = tree.find_all(exp.In)
            assert [value.this for value in condition.expressions] == list(schemas)
            return [("daily", "routes"), ("Nadia's files", "stops"), ("unrelated", "events")]

    refs = common.scope_tables(Inventory())
    assert [(r.source, r.schema_name, r.table) for r in refs] == [
        (catalog, "daily", "routes"),
        (catalog, "Nadia's files", "stops"),
    ]


@pytest.mark.parametrize(
    "values",
    [
        [("kind", "A", 1), ("kind", "B", 2)],
        [("kind", "A", 1), ("kind", "A", 12)],
        [("kind", "A", 13), ("kind", "B", 0)],
        [("kind", "A", 14), ("kind", "B", -1)],
        [("kind", "A", 12), ("kind", "B", True)],
        [("kind", "A", 12), ("kind", None, 1)],
        [("kind", "A", 12), ("kind", 42, 1)],
        [("kind", "A", 13)],
        [("kind", str(i), 1) for i in range(13)],
    ],
)
def test_malformed_frequency_groups_do_not_reach_the_profile(values: list[tuple]) -> None:
    class Inconsistent(TrinoMetadataSource):
        def query(self, sql: str) -> list[tuple]:
            if "OVER" not in sql:
                return [(13, 13, 2, 13, 1, 13, 13)]
            return [*values, ("stable", "ok", 13), ("unique", "unknown", 13)]

    ref = TableRef(source="erp", schema_name="daily", table="trips")
    table = CatalogTable(
        ref=ref,
        columns=tuple(CatalogColumn(name=name, type="varchar") for name in ("kind", "stable", "unique")),
    )
    result = Inconsistent().profile(table)
    assert [c.values for c in result.columns] == [(), ("ok",), ()]


def test_casting_to_text_cannot_hide_a_distinct_value_change() -> None:
    ref = TableRef(source="erp", schema_name="daily", table="trips")
    table = CatalogTable(ref=ref, columns=(CatalogColumn(name="code", type="integer"),))
    with closing(sqlite3.connect(":memory:")) as db:
        # A dynamically typed fixture distinguishes the integer 1 from the string "1".
        db.execute("CREATE TABLE records(code)")
        db.executemany("INSERT INTO records VALUES (?)", [(i,) for i in range(12)] + [(1,)])

        class Changed(Profiles):
            def query(self, sql: str) -> list[tuple]:
                rows = super().query(sql)
                if len(self.reads) == 1:
                    db.execute("UPDATE records SET code = '1' WHERE rowid = 13")
                return rows

        reader = Changed(db, ref, ())
        profile = reader.profile(table)
        assert not reader.reads[1] and not profile.columns[0].values


@pytest.mark.parametrize(
    "response",
    [
        [],
        [(4, 4, 1), (4, 4, 1)],
        [(4, 4)],
        [(4, 4, 1, 1)],
        [(True, 1, 1)],
        [(4, 4.0, 1)],
        [(4, 4, "1")],
        [(4, 4, True)],
        [(1.5, 1, 1)],
        [(4, -1, 0)],
        [(4, 5, 1)],
        [(4, 1, 2)],
        [(4, 2, 0)],
        [(4, 0, 1)],
        [(4, 4, None)],
        [(4, 4, "private_marker")],
    ],
)
def test_bad_count_evidence_stops_before_a_frequency_read(response: list[tuple]) -> None:
    class Broken(TrinoMetadataSource):
        calls = 0

        def query(self, sql: str) -> list[tuple]:
            self.calls += 1
            if self.calls > 1:
                pytest.fail("tried to read examples from invalid counts")
            return response

    reader = Broken()
    ref = TableRef(source="erp", schema_name="daily", table="trips")
    table = CatalogTable(ref=ref, columns=(CatalogColumn(name="state", type="varchar"),))
    with pytest.raises(ValueError, match="inventory") as error:
        reader.profile(table)
    assert reader.calls == 1 and "private_marker" not in str(error.value)
