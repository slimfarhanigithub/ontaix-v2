"""An unavailable plan must never become a checker read or a confirmed business gap."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from typing import Any

import pytest

from ontaix_engine.engine import EngineUnavailableError
from ontaix_engine.models.catalog import CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.native_engine import NativeEngine
from tests.test_native_engine import FakeModel
from tests.test_trial_drafting import CATALOG, COUNT, GAP, _draft
from trial.check_draft_profiles import TABLE, Generated
from trial.score_drafting import score_draft
from trial.trino_source import TrinoMetadataSource, _qualified

SQL = "SELECT COUNT(*) FROM orders"
EXPLAIN = "EXPLAIN (TYPE VALIDATE) " + SQL
MARKER = "private connector diagnostic"
REPLY = {"answerable": True, "sql": SQL}
GAP_REPLY = {"answerable": False, "missing": ["Payment"]}


class Instrumented(TrinoMetadataSource):
    def __init__(self, response: object) -> None:
        super().__init__()
        self.response = response
        self.calls: list[str] = []

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        return []

    def query(self, sql: str) -> list[tuple]:
        self.calls.append(sql)
        if sql.startswith("EXPLAIN"):
            reply: Any = self.response
            self.response = [(True,)]
            if isinstance(reply, Exception):
                raise reply
            return reply
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("CREATE TABLE orders(id INTEGER); INSERT INTO orders VALUES(6), (83);")
            return db.execute(sql).fetchall()


def _unavailable(reply: object) -> None:
    with pytest.raises(EngineUnavailableError) as error:
        Instrumented(reply).plan(SQL)
    assert MARKER not in str(error.value)

    for executed in (False, True):
        source = Instrumented(reply)
        row = score_draft(COUNT, _draft(SQL, executed=executed), CATALOG, source)
        assert not row["correct"] and not row["plan_validated"] and row["figure"] is None
        assert row["executed_by_engine"] is executed and MARKER not in str(row)
        assert source.calls == [EXPLAIN]

    for next_reply in (REPLY, GAP_REPLY):
        source = Instrumented(reply)
        model = FakeModel([REPLY, next_reply])
        draft = NativeEngine(model, source).draft_query(GAP.text, CATALOG)
        assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
        assert draft.attempts == 1 and not draft.executed_by_engine and MARKER not in draft.reason
        assert not score_draft(GAP, draft, CATALOG, source)["correct"]
        assert source.calls == [EXPLAIN] and len(model.prompts) == 1


@pytest.mark.parametrize(
    "reply",
    [
        None,
        [],
        [()],
        [(True, False)],
        [(True,), (True,)],
        [[True]],
        [(False,)],
        [(1,)],
        [(1.0,)],
        [("true",)],
        [(None,)],
        [(MARKER,)],
        TimeoutError(MARKER),
        ConnectionError(MARKER),
    ],
)
def test_the_trial_requires_an_explicit_positive_validation(reply: object) -> None:
    _unavailable(reply)


@pytest.mark.parametrize(
    ("kind", "category", "name", "message"),
    [
        ("TrinoUserError", "USER_ERROR", "PERMISSION_DENIED", MARKER),
        ("TrinoUserError", "USER_ERROR", "TABLE_NOT_FOUND", MARKER),
        ("TrinoUserError", "USER_ERROR", "EXCEEDED_TIME_LIMIT", MARKER),
        ("TrinoUserError", "USER_ERROR", "USER_CANCELED", MARKER),
        ("TrinoUserError", "USER_ERROR", "NEW_ERROR", MARKER),
        ("TrinoUserError", "USER_ERROR", "TYPE_MISMATCH", None),
        ("TrinoUserError", "USER_ERROR", "TYPE_MISMATCH", 4),
        ("TrinoUserError", "USER_ERROR", ["TYPE_MISMATCH"], MARKER),
        ("TrinoUserError", "INTERNAL_ERROR", "TYPE_MISMATCH", MARKER),
        ("TrinoInternalError", "INTERNAL_ERROR", "GENERIC_INTERNAL_ERROR", MARKER),
        ("TrinoExternalError", "EXTERNAL", "CONNECTION_ERROR", MARKER),
        ("TrinoExternalError", "USER_ERROR", "SYNTAX_ERROR", MARKER),
        ("TrinoQueryError", "USER_ERROR", "SYNTAX_ERROR", None),
    ],
)
def test_operational_or_inconsistent_driver_errors_stop_without_a_retry(
    kind: str, category: str, name: object, message: object
) -> None:
    driver = pytest.importorskip("trino.exceptions")
    _unavailable(getattr(driver, kind)({"errorType": category, "errorName": name, "message": message}))


STATEMENT_ERRORS = [
    "SYNTAX_ERROR",
    "TYPE_MISMATCH",
    "EXPRESSION_NOT_AGGREGATE",
    "FUNCTION_NOT_FOUND",
    "COLUMN_NOT_FOUND",
    "AMBIGUOUS_NAME",
]


@pytest.mark.parametrize("name", STATEMENT_ERRORS)
def test_known_statement_errors_allow_correction_without_the_server_diagnostic(name: str) -> None:
    driver = pytest.importorskip("trino.exceptions")
    error = driver.TrinoUserError({"errorType": "USER_ERROR", "errorName": name, "message": MARKER})
    notice = Instrumented(error).plan(SQL)
    assert notice and MARKER not in notice
    checker = Instrumented(error)
    assert not score_draft(COUNT, _draft(SQL), CATALOG, checker)["correct"]
    assert checker.calls == [EXPLAIN]
    model = FakeModel([REPLY, REPLY])
    source = Instrumented(error)
    draft = NativeEngine(model, source).draft_query(COUNT.text, CATALOG)
    assert isinstance(draft, DraftedQuery) and draft.attempts == 2 and not draft.executed_by_engine
    assert source.calls == [EXPLAIN, EXPLAIN]
    assert "planner refused" in model.prompts[1] and MARKER not in model.prompts[1]
    result = score_draft(COUNT, draft, CATALOG, source)
    assert result["correct"] and result["figure"] == "2"
    assert source.calls == [EXPLAIN, EXPLAIN, EXPLAIN, SQL]


@pytest.mark.parametrize(
    "bad", [False, True, 0, [], {}, "", "  ", TimeoutError(MARKER), EngineUnavailableError(MARKER)]
)
def test_an_adapter_incident_during_a_retry_preserves_the_actual_attempt(bad: Any) -> None:
    class Broken(Instrumented):
        def plan(self, sql: str) -> str | None:
            self.calls.append(sql)
            if isinstance(bad, Exception):
                raise bad
            return bad

    source = Broken(None)
    outside = {"answerable": True, "sql": "SELECT COUNT(*) FROM outside_release"}
    model = FakeModel([outside, REPLY, GAP_REPLY])
    draft = NativeEngine(model, source).draft_query(GAP.text, CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert draft.attempts == 2 and MARKER not in draft.reason and not draft.executed_by_engine
    assert len(model.prompts) == 2 and source.calls == [SQL]


def test_an_approved_draft_still_needs_its_own_checker_plan() -> None:
    source = Instrumented([(True,)])
    draft = NativeEngine(FakeModel([REPLY]), source).draft_query(COUNT.text, CATALOG)
    assert isinstance(draft, DraftedQuery) and source.calls == [EXPLAIN]
    source.response = [(False,)]
    row = score_draft(COUNT, draft, CATALOG, source)
    assert source.calls == [EXPLAIN, EXPLAIN]
    assert not row["correct"] and not row["plan_validated"] and row["figure"] is None


@pytest.mark.parametrize("name", STATEMENT_ERRORS)
def test_an_omitted_diagnostic_is_not_a_complete_rejection(name: str) -> None:
    driver = pytest.importorskip("trino.exceptions")
    _unavailable(driver.TrinoUserError({"errorType": "USER_ERROR", "errorName": name}))


@pytest.mark.parametrize("sample", [True, False])
def test_the_generated_profile_reader_also_stops_on_a_failed_plan(
    monkeypatch: pytest.MonkeyPatch, sample: bool
) -> None:
    calls: list[str] = []

    def query(self: TrinoMetadataSource, sql: str) -> list[tuple]:
        calls.append(sql)
        return [(False,)]

    monkeypatch.setattr(TrinoMetadataSource, "query", query)
    reader = Generated(18087, 64)
    reader.sampled = not sample
    statement = f"SELECT COUNT(*) FROM {_qualified(TABLE.ref)}"
    with pytest.raises(EngineUnavailableError):
        reader.query(statement + (" LIMIT 64" if sample else ""))
    assert len(calls) == 1 and calls[0].startswith("EXPLAIN (TYPE VALIDATE) ")
