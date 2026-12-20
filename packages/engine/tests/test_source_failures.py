"""An unavailable source cannot establish a gap or send a partial request to the model."""

from __future__ import annotations

import sqlite3
import traceback
from contextlib import closing

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.models.profile import ColumnProfile, TableProfile
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_draft_hints import CATALOG, FIELD, REF, SQL, TABLE, Changing
from tests.test_native_engine import FakeModel

SCOPE = DiscoveryScope(tables=(TABLE,))
ACTIONS = ("discovery", "answerability", "drafting")


def invoke(engine: NativeEngine, action: str) -> None:
    if action == "discovery":
        assert engine.discover(SCOPE).new_concepts[0].table == TABLE
    elif action == "answerability":
        assert engine.check_answerable("How many scans?", CATALOG).answerable
    else:
        assert action == "drafting"
        assert isinstance(engine.draft_query("How many scans?", CATALOG), DraftedQuery)


def assert_unavailable(engine: NativeEngine, action: str) -> None:
    with pytest.raises(EngineUnavailableError) as error:
        invoke(engine, action)
    assert "private_marker" not in "".join(traceback.format_exception(error.value))
    assert error.value.__cause__ is error.value.__context__ is None


class Scans(Changing):
    """The SQLite view and its backing table can change between the two reads."""

    def __init__(self, db: sqlite3.Connection) -> None:
        super().__init__()
        self.db = db
        self.fail_after_metadata = False
        self.reads: list[str] = []
        self.failure: int | None = None
        self.table = CatalogTable(ref=TABLE, columns=(REF, FIELD), key=(REF.name,))

    def execute(self, sql: str) -> sqlite3.Cursor:
        try:
            return self.db.execute(sql)
        except sqlite3.Error as error:
            self.failure = error.sqlite_errorcode
            raise

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        assert refs == (TABLE,)
        self.reads.append("tables")
        cursor = self.execute("SELECT * FROM scans LIMIT 0")
        assert tuple(col[0] for col in cursor.description) == (REF.name, FIELD.name)
        if self.fail_after_metadata:
            self.db.execute("DROP TABLE private_marker")
            self.fail_after_metadata = False
        return [self.table]

    def profile(self, table: CatalogTable) -> TableProfile:
        assert table.ref == TABLE
        self.reads.append("profile")
        columns = []
        count = 0
        for field in table.columns:
            assert field in (REF, FIELD)
            count, filled, distinct = self.execute(
                f"SELECT count(*), count({field.name}), count(DISTINCT {field.name}) FROM scans"
            ).fetchone()
            columns.append(ColumnProfile(column=field, filled=filled, distinct=distinct))
        return TableProfile(table=TABLE, rows=count, columns=tuple(columns))


def restore(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE private_marker(scan_id INTEGER, status TEXT)")
    db.executemany("INSERT INTO private_marker VALUES(?, ?)", [(1, "In"), (2, "Out"), (3, None)])


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("missing", ["tables", "profile"])
def test_failed_view_read_and_recovery(action: str, missing: str) -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE VIEW scans AS SELECT scan_id, status FROM private_marker")
        reader = Scans(db)
        if missing == "profile":
            restore(db)
            reader.fail_after_metadata = True
        model = FakeModel([{"answerable": True, **({"sql": SQL} if action == "drafting" else {})}])
        engine = NativeEngine(model, reader)
        assert_unavailable(engine, action)
        assert reader.failure == sqlite3.SQLITE_ERROR
        assert not model.prompts and not reader.planned
        assert reader.reads == (["tables"] if missing == "tables" else ["tables", "profile"])
        restore(db)
        reader.reads.clear()
        invoke(engine, action)
        assert reader.reads == ["tables", "profile"]
        assert len(model.prompts) == int(action != "discovery")
        assert all("private_marker" not in prompt for prompt in model.prompts)
        assert reader.planned == ([SQL] if action == "drafting" else [])


@pytest.mark.parametrize("action", ("answerability", "drafting"))
@pytest.mark.parametrize("failure", [TimeoutError, PermissionError, EngineUnavailableError])
def test_narrow_reader_cannot_fall_back_to_wider_scan_or_use_previous_data(
    action: str, failure: type[Exception]
) -> None:
    class Narrow(Changing):
        calls = 0

        def draft_profile(self, table: CatalogTable):
            self.calls += 1
            if self.calls == 1:
                return self.result
            raise failure("private_marker")

    reader = Narrow()
    model = FakeModel([{"answerable": True}])
    engine = NativeEngine(model, reader)
    invoke(engine, "answerability")
    assert "PRIOR" in model.prompts[0]
    assert_unavailable(engine, action)
    assert reader.calls == 2 and not reader.requests
    assert len(model.prompts) == 1 and not reader.planned


@pytest.mark.parametrize("action", ACTIONS)
def test_cancellation_still_propagates(action: str) -> None:
    from asyncio import CancelledError

    class Cancelled(Changing):
        def tables(self, refs):
            raise CancelledError()

    model = FakeModel([])
    with pytest.raises(CancelledError):
        invoke(NativeEngine(model, Cancelled()), action)
    assert not model.prompts


@pytest.mark.parametrize("action", ACTIONS)
def test_incomplete_listing_never_becomes_a_working_partial_catalog(action: str) -> None:
    class Listing(list[CatalogTable]):
        def __iter__(self):
            yield self[0]
            raise OSError("private_marker")

    class Partial(Changing):
        def tables(self, refs):
            return Listing([self.table])

    model = FakeModel([])
    reader = Partial()
    assert_unavailable(NativeEngine(model, reader), action)
    assert not reader.requests and not model.prompts and not reader.planned


@pytest.mark.parametrize("action", ACTIONS)
def test_denied_sqlite_input_cannot_trigger_a_second_read_or_model_request(action: str) -> None:
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        restore(db)
        db.execute("CREATE VIEW scans AS SELECT scan_id, status FROM private_marker")
        denied = []

        def authorize(op, table, column, database, view):
            if op == sqlite3.SQLITE_READ and table == "private_marker":
                denied.append((column, database, view))
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        db.set_authorizer(authorize)
        reader = Scans(db)
        model = FakeModel([])
        assert_unavailable(NativeEngine(model, reader), action)
        assert reader.failure == sqlite3.SQLITE_AUTH
        assert denied == [("scan_id", "main", "scans")]
        assert reader.reads == ["tables"] and not reader.planned and not model.prompts


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("location", ["metadata", "columns", "values"])
def test_failed_nested_iteration_cannot_escape_or_send_a_partial_prompt(action: str, location: str) -> None:
    from tests.test_profile_examples import prepared

    class Incomplete(tuple):
        def __iter__(self):
            yield self[0]
            raise OSError("private_marker")

    reader = prepared()
    if location == "metadata":
        reader.table = reader.table.model_copy(update={"columns": Incomplete(reader.table.columns)})
    elif location == "columns":
        reader.result = reader.result.model_copy(update={"columns": Incomplete(reader.result.columns)})
    else:
        first, second = reader.result.columns
        field = first.model_copy(update={"values": Incomplete(first.values)})
        reader.result = reader.result.model_copy(update={"columns": (field, second)})
    model = FakeModel([])
    assert_unavailable(NativeEngine(model, reader), action)
    assert not reader.planned and not model.prompts


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("fault", ["ref", "column", "source_text", "field_text", "field_type", "key"])
def test_copied_metadata_stays_inside_the_read_boundary(action: str, fault: str) -> None:
    class BrokenText(str):
        def strip(self, *args, **kwargs):
            raise OSError("private_marker")

        def __format__(self, spec):
            raise OSError("private_marker")

    reader = Changing()
    broken = BrokenText("status")
    change = {
        "ref": {"ref": None},
        "column": {"columns": (None,)},
        "source_text": {"ref": TABLE.model_copy(update={"source": BrokenText(TABLE.source)})},
        "field_text": {"columns": (FIELD.model_copy(update={"name": broken}),)},
        "field_type": {"columns": (FIELD.model_copy(update={"type": BrokenText("varchar")}),)},
        "key": {"key": (BrokenText(REF.name),)},
    }[fault]
    reader.table = reader.table.model_copy(update=change)
    model = FakeModel([])
    assert_unavailable(NativeEngine(model, reader), action)
    assert not reader.requests and not reader.planned and not model.prompts


@pytest.mark.parametrize("action", ACTIONS)
def test_access_can_change_between_metadata_and_profile_on_each_call(action: str) -> None:
    with closing(sqlite3.connect(":memory:", cached_statements=0)) as db:
        restore(db)
        db.execute("CREATE VIEW scans AS SELECT scan_id, status FROM private_marker")
        reader = Scans(db)
        rounds = 25
        reply = {"answerable": True, **({"sql": SQL} if action == "drafting" else {})}
        model = FakeModel([reply] * rounds)
        engine = NativeEngine(model, reader)

        def metadata_only(op, table, column, database, view):
            if op == sqlite3.SQLITE_READ and table == "private_marker" and reader.reads[-1] == "profile":
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        for i in range(rounds):
            reader.reads.clear()
            reader.failure = None
            db.set_authorizer(metadata_only)
            assert_unavailable(engine, action)
            assert reader.failure == sqlite3.SQLITE_AUTH
            assert reader.reads == ["tables", "profile"]
            assert len(model.prompts) == i * (action != "discovery")
            assert len(reader.planned) == i * (action == "drafting")

            db.set_authorizer(None)
            reader.failure = None
            invoke(engine, action)
            assert reader.failure is None and reader.reads == ["tables", "profile"] * 2
            assert len(model.prompts) == (i + 1) * (action != "discovery")
            assert len(reader.planned) == (i + 1) * (action == "drafting")
