"""Fresh, complete example groups for the database connectors in T-001."""

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel
from tests.test_profile_scope import Profiles
from trial.draft_profiles import TrinoDraftSource
from trial.trino_source import quote_identifier

FIELDS = (
    ("lot", "bigint"),
    ("bay's #", "varchar"),
    ("dock", "integer"),
    ("price", "decimal(10,2)"),
    ("packed", "date"),
    ("seen", "timestamp(3)"),
    ("hold", "boolean"),
    ("note", "varchar"),
    ("label", "varchar"),
)
BAYS = ("", " ", "O'Hare", 'a"b', "0007", "7", "A", "a", "\xc9", "E\u0301", "\u6771\u4eac", "x\ny")
REF = TableRef(source="fin", schema_name="day's end", table='gate "A"')
COLUMNS = tuple(CatalogColumn(name=name, type=kind) for name, kind in FIELDS)


def freight(i: int) -> tuple[object, ...]:
    dt = datetime(2026, 1, 1, 6) + timedelta(days=i % 17, milliseconds=i % 7)
    return (
        9007199254740993 + i,
        None if i % 29 == 0 else BAYS[i % 12],
        -1 if i < 4096 else i - 4096,
        Decimal(("12.00", "12.10", "-1.25")[i % 3]),
        dt.date(),
        dt,
        i % 5 == 0,
        None,
        "DEP_" + str(i % 13),
    )


def display(value: object) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, datetime):
        return value.isoformat(" ", timespec="milliseconds")
    return str(value)


class Local(Profiles, TrinoDraftSource):
    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        return [CatalogTable(ref=self.ref, columns=COLUMNS)]


@pytest.mark.parametrize("size", [0, 1, 12, 13, 14, 4096, 4107, 4108])
@pytest.mark.parametrize("reverse", [False, True])
def test_freight_examples_agree_with_native_python_values(size: int, reverse: bool) -> None:
    rows = [freight(i) for i in range(size)]
    if reverse:
        rows.reverse()
    names = ", ".join(
        quote_identifier(c.name) + (" INTEGER" if c.type in ("bigint", "integer") else " TEXT")
        for c in COLUMNS
    )
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"CREATE TABLE records ({names})")
        db.executemany(
            "INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?)",
            [tuple(v if v is None or type(v) is int else display(v) for v in row) for row in rows],
        )
        reader = Local(db, REF, ())
        for begin, end in ((0, 6), (6, 9)):
            table = CatalogTable(ref=REF, columns=COLUMNS[begin:end])
            result = reader.draft_profile(table)
            assert result is None or (result.rows == size and result.table == REF)
            expected_labels = 0
            for index in range(begin, end):
                counts = Counter(r[index] for r in rows if r[index] is not None)
                col = COLUMNS[index]
                field = result.column(col.name) if result else None
                if 1 <= len(counts) <= 12:
                    labels = tuple(display(x) for x in sorted(counts, key=lambda x: (-counts[x], display(x))))
                    expected_labels += len(labels)
                    assert (
                        field
                        and field.column == col
                        and (field.filled, field.distinct, field.values)
                        == (sum(counts.values()), len(counts), labels)
                    )
                else:
                    assert field is None
            if size:
                assert len(reader.reads[-1]) == expected_labels
            else:
                assert reader.reads[-1] == [(0,) * (1 + 2 * len(table.columns))]
        assert len(reader.reads) == (4 if size else 2)


@pytest.mark.parametrize("source", ["erp", "fin", "wms", "contracts", "another"])
@pytest.mark.parametrize("enabled", [False, True])
def test_only_measured_connectors_use_the_single_statement(source: str, enabled: bool) -> None:
    ref = REF.model_copy(update={"source": source})
    table = CatalogTable(ref=ref, columns=(COLUMNS[-1],))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE records(label TEXT)")
        db.executemany("INSERT INTO records VALUES (?)", [("A",), ("B",), ("B",), (None,)])
        reader = Local(db, ref, (), enabled)
        result = reader.draft_profile(table)
        if not enabled:
            assert not reader.reads and result is None
            return
        assert result and result.rows == 4 and result.columns[0].values == ("B", "A")
        assert len(reader.reads) == (1 if source in ("fin", "wms") else 2)
        reader.reads.clear()
        assert reader.profile(table) == result and len(reader.reads) == 2


def test_engine_refreshes_only_the_selected_label_each_time() -> None:
    binding = ConceptBinding(concept="Batch", table=REF)
    prop = PropertyBinding(concept="Batch", property="Code", column="label")
    catalog = Catalog(concepts=(binding,), properties=(prop,))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE records(label TEXT)")
        db.execute("INSERT INTO records VALUES ('OLD')")
        reader = Local(db, REF, ())
        model = FakeModel([{"answerable": True}] * 2)
        engine = NativeEngine(model, reader)
        engine.check_answerable("First", catalog)
        db.execute("UPDATE records SET label='NEW'")
        engine.check_answerable("Second", catalog)
        assert len(reader.reads) == 2
        assert "OLD" in model.prompts[0] and "NEW" in model.prompts[1] and "OLD" not in model.prompts[1]


@pytest.mark.parametrize(
    "rows",
    [
        [(0, "x", 1, 2, 2, 2)],
        [(0, "x", 1, 2, 2, 2), (0, "x", 1, 2, 2, 2)],
        [(0, "x", 2, 1, 2, 1)],
        [(0, "x", 1, 1, 0, 1)],
        [(0, "x", 1, 13, 13, 13)],
        [(0, None, 1, 1, 1, 1)],
        [(0, "x", True, 1, 1, 1)],
        [(0, "x", 1, True, 1, 1)],
        [(False, "x", 1, 1, 1, 1)],
        [(1, "x", 1, 1, 1, 1)],
        [(-1, "x", 1, 1, 1, 1)],
        [(0, "x", 1, 2, 2, 2), (0, "y", 1, 2, 2, 3)],
        [(0, "x", 1, 2, 2, 2), (0, "y", 1, 1, 1, 2)],
        [(0, "x", 1, 1, 1)],
    ],
)
def test_complete_evidence_is_required(rows: list[tuple]) -> None:
    class Inconsistent(TrinoDraftSource):
        def query(self, sql: str) -> list[tuple]:
            return rows

    ref = CatalogTable(ref=REF, columns=(COLUMNS[-1],))
    assert Inconsistent().draft_profile(ref) is None


def test_an_impossible_population_does_not_trigger_a_second_value_read() -> None:
    class Inconsistent(TrinoDraftSource):
        calls = 0

        def query(self, sql: str) -> list[tuple]:
            self.calls += 1
            if self.calls == 1:
                return [(0, 1, 1)]
            return [("label", "impossible", 1)]

    reader = Inconsistent()
    table = CatalogTable(ref=REF, columns=(COLUMNS[-1],))
    # The complete profile itself is impossible. Reject it before reading any examples.
    with pytest.raises(InventoryError):
        reader.profile(table)
    assert reader.calls == 1


def test_a_wide_selection_falls_back_to_the_regular_profile() -> None:
    table = CatalogTable(ref=REF, columns=COLUMNS)
    with closing(sqlite3.connect(":memory:")) as db:
        fields = ", ".join(quote_identifier(c.name) + " TEXT" for c in COLUMNS)
        db.execute(f"CREATE TABLE records ({fields})")
        db.execute("INSERT INTO records(label) VALUES ('visible')")
        reader = Local(db, REF, ())
        profile = reader.draft_profile(table)
        assert profile and len(reader.reads) == 2 and len(profile.columns) == len(COLUMNS)
        assert profile.columns[-1].values == ("visible",)


def test_a_multi_field_population_must_agree() -> None:
    class Inconsistent(TrinoDraftSource):
        def query(self, sql: str) -> list[tuple]:
            if "LIMIT 64" in sql:
                return [(10, 1, 1, 1, 1)]
            return [(0, "inside", 1, 1, 1, 10), (1, "newer", 1, 1, 1, 11)]

    assert Inconsistent().draft_profile(CatalogTable(ref=REF, columns=COLUMNS[:2])) is None


def test_the_freight_reference_distinguishes_the_twelfth_and_thirteenth_dock() -> None:
    from trial.check_draft_profiles import expected

    assert expected(0) is None
    twelve = expected(4107)
    thirteen = expected(4108)
    assert twelve and thirteen and twelve.column("n") and not thirteen.column("n")
    dock = twelve.column("n")
    assert dock and dock.distinct == 12 and dock.values[0] == "-1" and dock.filled == 4107
    assert all(not p.column("lot") and not p.column("notes") for p in (twelve, thirteen))


def test_erp_uses_one_count_pass_when_no_field_needs_examples() -> None:
    ref = REF.model_copy(update={"source": "erp"})
    table = CatalogTable(ref=ref, columns=(COLUMNS[0], COLUMNS[2]))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE records(lot INTEGER,dock INTEGER)")
        db.executemany("INSERT INTO records VALUES (?,?)", [(i, i + 7) for i in range(50)])
        reader = Local(db, ref, ())
        actual = reader.draft_profile(table)
        assert actual and actual.rows == 50 and all(not col.values for col in actual.columns)
        assert reader.reads == [[(50, 50, 50, 50, 50)]]
