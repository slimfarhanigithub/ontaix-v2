"""Run the T-001 grading path on a local database with an observable query history."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from ontaix_engine.models.catalog import Catalog, ConceptBinding, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.nvidia.nvidia_engine import NvidiaEngine
from trial import score_drafting
from trial.questions import Kind, Question
from trial.score_drafting import correct_answer, score_draft

ORDERS = TableRef(source="erp", schema_name="purchasing", table="orders")
CATALOG = Catalog(concepts=(ConceptBinding(concept="Order", table=ORDERS, key=("id",)),), properties=())
COUNT = Question("count", "How many orders?", "count", Decimal(2), "orders", ("erp",))
GAP = Question("gap", "How many payments?", "refuse", None, "gaps.Payment", ("fin",))


class LocalChecker:
    """Run the actual planner and observe the order offered to the checker."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.calls: list[tuple[str, str]] = []

    def plan(self, sql: str) -> str | None:
        self.calls.append(("plan", sql))
        try:
            self.db.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()
        except sqlite3.OperationalError as error:
            return str(error)
        return None

    def query(self, sql: str) -> list[tuple]:
        self.calls.append(("read", sql))
        return self.db.execute(sql).fetchall()


@pytest.fixture
def database() -> Iterator[tuple[sqlite3.Connection, list[str]]]:
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(
            """
            CREATE TABLE orders(id INTEGER PRIMARY KEY);
            INSERT INTO orders VALUES (1), (2);
            CREATE TABLE deliveries(id INTEGER PRIMARY KEY);
            INSERT INTO deliveries VALUES (1), (2);
            """
        )
        queries: list[str] = []
        connection.set_trace_callback(queries.append)
        yield connection, queries


def _draft(sql: str, *, executed: bool = False) -> DraftedQuery:
    return DraftedQuery(
        engine="trial",
        sql=sql,
        dialect="trino",
        tables=(),
        columns=(),
        confidence=None,
        executed_by_engine=executed,
    )


@pytest.mark.parametrize("executed", [False, True])
def test_rejected_draft_is_never_run_by_the_trial_checker(
    database: tuple[sqlite3.Connection, list[str]], executed: bool
) -> None:
    db, queries = database
    draft = _draft("SELECT count(*) FROM deliveries", executed=executed)
    checker = LocalChecker(db)
    row = score_draft(COUNT, draft, CATALOG, checker)
    assert not checker.calls and row["plan_validated"] is None
    assert queries == []
    assert row["in_release_catalog"] is False
    assert row["catalog_errors"]
    assert row["figure"] is None
    assert row["correct"] is False
    assert row["executed_by_engine"] is executed


def test_malformed_draft_records_a_failure_without_running_the_checker(
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, queries = database
    row = score_draft(COUNT, _draft('SELECT count(*) FROM "orders'), CATALOG, LocalChecker(db))
    assert not queries
    assert row["catalog_errors"] and row["run_error"]
    assert row["correct"] is False


def test_checker_runs_a_valid_draft_once_and_scores_the_observed_value(
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, queries = database
    draft = _draft("SELECT count(*) FROM orders")
    row = score_draft(COUNT, draft, CATALOG, LocalChecker(db))
    assert len(queries) == 1
    assert row["in_release_catalog"] is True
    assert row["figure"] == "2"
    assert row["correct"] is True
    db.execute("INSERT INTO orders VALUES (3)")
    row = score_draft(COUNT, draft, CATALOG, LocalChecker(db))
    assert row["figure"] == "3"
    assert row["correct"] is False


def test_an_explicit_refusal_only_answers_a_gap(database: tuple[sqlite3.Connection, list[str]]) -> None:
    db, queries = database
    draft = DraftRefused(engine="trial", reason="No payment data", missing=("Payment",))
    checker = LocalChecker(db)
    for question in (COUNT, GAP):
        row = score_draft(question, draft, CATALOG, checker)
        assert not checker.calls
        assert row["correct"] is (question == GAP)
    assert queries == []


@pytest.mark.parametrize(
    "change",
    [
        {"in_release_catalog": False},
        {"catalog_errors": ["outside"]},
        {"run_error": "query failed"},
        {"figure": "not a number"},
        {"figure": "NaN"},
    ],
)
def test_rescoring_does_not_credit_a_matching_number_from_an_invalid_draft(change: dict[str, Any]) -> None:
    row = {
        "sql": "SELECT count(*) FROM deliveries",
        "figure": "2",
        "in_release_catalog": True,
        "executed_by_engine": False,
        **change,
    }
    assert not correct_answer(COUNT, row)


def test_missing_or_empty_sql_is_not_a_refusal() -> None:
    for row in ({"sql": None}, {"sql": ""}, {"sql": None, "refused": "", "run_error": "no response"}):
        assert not correct_answer(GAP, {"in_release_catalog": True, **row})


def test_engine_failure_is_never_credited_as_a_required_refusal(
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, queries = database
    draft = DraftRefused(engine="trial", reason="No valid draft after retries", failed=True)
    row = score_draft(GAP, draft, CATALOG, LocalChecker(db))
    assert not queries
    assert row["correct"] is False
    assert row["run_error"] and not row.get("refused")
    assert not correct_answer(GAP, row)


@pytest.mark.parametrize("engine", ["native", "nvidia"])
def test_scoring_the_saved_drafts_with_their_recorded_expectations_preserves_the_evidence(
    engine: str,
) -> None:
    path = Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001" / f"drafting-{engine}.json"
    evidence = json.loads(path.read_text(encoding="utf-8"))
    rows = evidence["rows"]
    assert len(rows) == evidence["questions"] == len({row["id"] for row in rows})
    for row in rows:
        expected = None if row["expected"] == "refusal" else Decimal(row["expected"])
        question = Question(row["id"], row["question"], row["kind"], expected, row["origin"], ())
        assert correct_answer(question, row) == row["correct"], row["id"]
    assert evidence["drafts_outside_release_catalog"] == sum(
        row["in_release_catalog"] is False for row in rows
    )


@pytest.mark.parametrize("text", ["12", "It is 12.", "I cannot answer this."])
def test_free_text_alone_cannot_establish_a_catalog_gap(
    text: str, database: tuple[sqlite3.Connection, list[str]]
) -> None:
    db, queries = database
    draft = DraftRefused(engine="trial", reason=text)
    row = score_draft(GAP, draft, CATALOG, LocalChecker(db))
    assert not queries
    assert row["correct"] is False
    assert not row["refused"] and row["run_error"]
    assert text not in row["run_error"]
    old = {"sql": None, "in_release_catalog": True, "refused": text, "missing": []}
    assert not correct_answer(GAP, old)


@pytest.mark.parametrize(
    "failure", ["http", "transport", "bad_stream", "number", "list", "answer", "sql_code", "sql_event"]
)
def test_failed_draft_does_not_stop_the_next_question(
    failure: str, database: tuple[sqlite3.Connection, list[str]]
) -> None:
    db, queries = database

    def respond(request: httpx.Request) -> httpx.Response:
        if json.loads(request.content)["question"] == GAP.text:
            if failure == "http":
                return httpx.Response(503)
            if failure == "transport":
                raise httpx.ReadTimeout("internal details", request=request)
            if failure == "bad_stream":
                return httpx.Response(200, text="data: incomplete\n\n")
            malformed = {
                "list": [],
                "answer": {"type": "result", "answer": "internal details"},
                "sql_code": {"type": "result", "answer": {"sql_code": ["internal details"]}},
                "sql_event": {"type": "sql", "sql": ["internal details"]},
            }
            if failure in malformed:
                return httpx.Response(200, text=f"data: {json.dumps(malformed[failure])}\n\n")
            answer = {"response": "12"}
        else:
            answer = {"sql_code": "SELECT count(*) FROM orders"}
        event = json.dumps({"type": "result", "answer": answer})
        return httpx.Response(200, text=f"data: {event}\n\ndata: [DONE]\n\n")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    first, second = [
        score_drafting.score_question(engine, question, CATALOG, LocalChecker(db))
        for question in (GAP, COUNT)
    ]
    assert first["id"] == GAP.id and first["correct"] is False
    assert first["run_error"] and not first.get("refused")
    assert "internal details" not in str(first)
    assert not correct_answer(GAP, first)
    assert second["id"] == COUNT.id and second["correct"] is True
    assert len(queries) == 1


@pytest.mark.parametrize(
    "change",
    [{"missing": ["Payment", None]}, {"missing": ["", "Payment"]}, {"refused": [1]}],
)
def test_rescoring_rejects_malformed_refusal_evidence(change: dict[str, Any]) -> None:
    row = {
        "sql": None,
        "in_release_catalog": True,
        "refused": "No payments",
        "missing": ["Payment"],
        "executed_by_engine": False,
    }
    assert correct_answer(GAP, row)
    assert not correct_answer(GAP, {**row, **change})


@pytest.mark.parametrize(
    "tail",
    [
        "",
        "data: [DONE]\n\n",
        'data: {"type":"result"}\n\ndata: [DONE]\n\n',
        'data: {"type":"result","answer":{"sql_code":"  ","response":" "}}\n\n',
        'data: [DONE]\n\ndata: {"type":"result","answer":{"sql_code":"SELECT 2"}}\n\n',
    ],
)
def test_a_preview_is_never_an_answer_after_an_interrupted_stream(
    tail: str, database: tuple[sqlite3.Connection, list[str]]
) -> None:
    db, queries = database
    preview = json.dumps({"type": "sql", "sql": "SELECT count(*) FROM orders"})

    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=f"data: {preview}\n\n{tail}")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    row = score_drafting.score_question(engine, COUNT, CATALOG, LocalChecker(db))
    assert not queries
    assert row["correct"] is False and row["run_error"]
    assert row["executed_by_engine"] is None and row["in_release_catalog"] is None
    assert row["sql"] is None and not row.get("figure") and not row.get("refused")


@pytest.mark.parametrize(
    "terminal",
    [
        {"type": "result", "answer": {"sql_code": "", "response": "Cannot construct a query."}},
        {"type": "error", "message": "internal details"},
    ],
)
def test_a_final_answer_without_sql_does_not_resurrect_a_failed_attempt(
    terminal: dict[str, Any],
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, queries = database
    events = [
        {"type": "sql", "sql": "SELECT count(*) FROM orders"},
        terminal,
    ]

    def respond(request: httpx.Request) -> httpx.Response:
        body = "".join(f"data: {json.dumps(event)}\n\n" for event in events)
        return httpx.Response(200, text=body + "data: [DONE]\n\n")

    engine = NvidiaEngine("http://engine", "http://ingestion", transport=httpx.MockTransport(respond))
    for question in (COUNT, GAP):
        row = score_drafting.score_question(engine, question, CATALOG, LocalChecker(db))
        assert not queries
        assert row["correct"] is False and row["run_error"]
        assert row["sql"] is None and not row.get("figure") and not row.get("refused")
        assert row["executed_by_engine"] is None and "internal details" not in str(row)


@pytest.mark.parametrize("executed", [True, False])
def test_the_checker_plans_the_exact_statement_before_reading_one_figure(
    database: tuple[sqlite3.Connection, list[str]], executed: bool
) -> None:
    db, _ = database
    checker = LocalChecker(db)
    draft = _draft("SELECT count(*) FROM orders", executed=executed)
    row = score_draft(COUNT, draft, CATALOG, checker)
    assert row["correct"] and row["figure"] == "2"
    assert checker.calls == [("plan", "SELECT COUNT(*) FROM orders"), ("read", "SELECT COUNT(*) FROM orders")]
    assert row["plan_validated"] is True and row["executed_by_engine"] is executed


def test_a_catalog_match_needs_a_plan_under_the_checkers_identity(
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, queries = database
    db.execute("ALTER TABLE orders RENAME TO private_name")
    queries.clear()
    checker = LocalChecker(db)
    row = score_draft(COUNT, _draft("SELECT COUNT(*) FROM orders"), CATALOG, checker)
    assert checker.calls == [("plan", "SELECT COUNT(*) FROM orders")]
    assert not queries and row["in_release_catalog"] is True
    assert row["plan_validated"] is False
    assert row["figure"] is None and not row["correct"]
    assert row["run_error"] and "no such table" not in row["run_error"]


def test_a_planner_outage_never_reaches_a_read(database: tuple[sqlite3.Connection, list[str]]) -> None:
    db, _ = database
    db.close()
    checker = LocalChecker(db)
    row = score_draft(COUNT, _draft("SELECT COUNT(*) FROM orders"), CATALOG, checker)
    assert checker.calls == [("plan", "SELECT COUNT(*) FROM orders")]
    assert row["plan_validated"] is False and row["figure"] is None and not row["correct"]
    assert "closed database" not in row["run_error"]


def test_a_query_failure_keeps_the_successful_plan_without_disclosing_database_errors(
    database: tuple[sqlite3.Connection, list[str]],
) -> None:
    db, _ = database
    checker = LocalChecker(db)
    draft = _draft("SELECT abs(-9223372036854775808) FROM orders")
    row = score_draft(COUNT, draft, CATALOG, checker)
    assert [operation for operation, _ in checker.calls] == ["plan", "read"]
    assert row["plan_validated"] is True and not row["correct"]
    assert row["run_error"] and "integer overflow" not in row["run_error"]


@pytest.mark.parametrize("plan", [False, None, "true", 1])
def test_replay_never_credits_an_unconfirmed_plan(plan: object) -> None:
    row = {
        "sql": "SELECT COUNT(*) FROM orders",
        "in_release_catalog": True,
        "executed_by_engine": False,
        "figure": "2",
    }
    assert correct_answer(COUNT, row)  # Historic run with no separate plan marker.
    assert not correct_answer(COUNT, {**row, "plan_validated": plan})


@pytest.mark.parametrize(
    "expressions",
    [
        "count(*), max(id) + 1",
        "max(id) + 1, count(*)",
        "count(*), count(*)",
        "count(*), NULL",
        "max(NULL)",
        "max('2')",
        "max('_2__')",
        "'two', count(*)",
        "max('NaN')",
        "max('Infinity')",
        "max('-Infinity')",
    ],
)
def test_one_figure_requires_a_single_finite_cell(
    expressions: str, database: tuple[sqlite3.Connection, list[str]]
) -> None:
    db, _ = database
    checker = LocalChecker(db)
    sql = f"SELECT {expressions} FROM orders"
    row = score_draft(COUNT, _draft(sql), CATALOG, checker)
    assert row["plan_validated"] is True and row["in_release_catalog"] is True
    assert [operation for operation, _ in checker.calls] == ["plan", "read"]
    assert row["figure"] is None and row["run_error"]
    assert not row["correct"] and not correct_answer(COUNT, row)


def test_swapped_refusals_do_not_earn_credit(database: tuple[sqlite3.Connection, list[str]]) -> None:
    db, queries = database
    checker = LocalChecker(db)
    path = Path(__file__).resolve().parents[3] / "docs" / "trials" / "T-001" / "drafting-native.json"
    refusals = [r for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if r["kind"] == "refuse"]
    assert len(refusals) == 2
    for target in refusals:
        question = Question(target["id"], target["question"], "refuse", None, target["origin"], ())
        for reply in refusals:
            draft = DraftRefused(engine="trial", reason=reply["refused"], missing=tuple(reply["missing"]))
            observed = score_draft(question, draft, CATALOG, checker)
            expected = target["id"] == reply["id"]
            assert observed["correct"] is expected
            assert correct_answer(question, reply) is expected
    assert not queries and not checker.calls


@pytest.mark.parametrize(
    ("origin", "missing", "expected"),
    [
        ("gaps.Payment", "invoice PAYMENT date", True),
        ("gaps.Payment", "Payments", True),
        ("gaps.Payment", "repayment dates", False),
        ("gaps.Payment", "PaymentPlan", False),
        ("gaps.Penalty claim: no rows", "penalty-claims by supplier", True),
        ("gaps.Penalty claim: no rows", "Penalty rate and total claim value", False),
        ("gaps.Crate", "Crate_ID", True),
        ("gaps.Crate", "Crater", False),
        ("unknown", "unknown", False),
    ],
)
def test_gap_label_must_match_the_expected_concept(origin: str, missing: str, expected: bool) -> None:
    question = Question("gap", "Can we measure it?", "refuse", None, origin, ())
    row = {
        "sql": None,
        "in_release_catalog": True,
        "refused": "No data",
        "missing": [missing],
        "executed_by_engine": False,
    }
    assert correct_answer(question, row) is expected


@pytest.mark.parametrize(
    "change",
    [{"figure": "2"}, {"executed_by_engine": True}, {"executed_by_engine": None}, {"plan_validated": True}],
)
def test_execution_evidence_conflicts_with_a_refusal(change: dict[str, Any]) -> None:
    row = {
        "sql": None,
        "in_release_catalog": True,
        "refused": "No data",
        "missing": ["Payment"],
        "executed_by_engine": False,
    }
    assert correct_answer(GAP, row)
    assert not correct_answer(GAP, {**row, **change})


def test_unknown_execution_does_not_confirm_a_refusal() -> None:
    row = {"sql": None, "in_release_catalog": True, "refused": "No data", "missing": ["Payment"]}
    assert not correct_answer(GAP, row)


@pytest.mark.parametrize("figure", ["_2__", "1e999999999", "2_"])
@pytest.mark.parametrize("kind", ["rate", "amount"])
def test_corrupt_numeric_evidence_does_not_score_or_stop_a_replay(figure: str, kind: Kind) -> None:
    target = Question("x", "How much?", kind, Decimal(2), "metric", ("erp",))
    row = {
        "sql": "SELECT sum(id) FROM orders",
        "in_release_catalog": True,
        "executed_by_engine": False,
        "figure": figure,
    }
    assert not correct_answer(target, row)
    assert correct_answer(target, {**row, "figure": "2.0"})


@pytest.mark.parametrize(
    ("source", "schema"), [("unlisted", "purchasing"), ("erp", "unlisted"), ("fin", "purchasing")]
)
def test_a_draft_outside_the_trial_schemas_is_never_planned(
    database: tuple[sqlite3.Connection, list[str]], source: str, schema: str
) -> None:
    db, queries = database
    ref = TableRef(source=source, schema_name=schema, table="orders")
    supplied = Catalog(concepts=(ConceptBinding(concept="Order", table=ref),), properties=())
    checker = LocalChecker(db)
    row = score_draft(COUNT, _draft("SELECT count(*) FROM orders"), supplied, checker)
    assert not checker.calls and queries == []
    assert row["in_release_catalog"] is False and row["plan_validated"] is None and not row["correct"]
