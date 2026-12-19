"""A matching figure cannot replace evidence from the sources required by the question."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from ontaix_engine.models.catalog import (
    Catalog,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from ontaix_engine.models.draft import DraftedQuery
from tests.drafting_reference import reference_data
from trial import check_drafting, rescore
from trial.questions import Question, build
from trial.score_drafting import score_draft

ORDERS = TableRef(source="erp", schema_name="purchasing", table="orders")
BILLS = TableRef(source="fin", schema_name="dbo", table="bills")
RELEASE = Catalog(
    concepts=(
        ConceptBinding(concept="Order", table=ORDERS, key=("id",)),
        ConceptBinding(concept="Bill", table=BILLS, key=("bill_id",)),
    ),
    properties=(
        PropertyBinding(concept="Order", property="Value", column="total"),
        PropertyBinding(concept="Bill", property="Price", column="price"),
    ),
    relationships=(
        RelationshipBinding(
            name="Order of bill",
            from_concept="Bill",
            from_table=BILLS,
            from_column="order_id",
            to_concept="Order",
            to_table=ORDERS,
            to_column="id",
        ),
    ),
)
QUESTION = Question("paired", "How many matched bills?", "count", Decimal(2), "control", ("fin", "erp"))
JOIN = "bills b JOIN orders o ON b.order_id = o.id"


class Local:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.calls: list[str] = []

    def plan(self, sql: str) -> None:
        self.db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
        self.calls.append("plan")

    def query(self, sql: str) -> list[tuple]:
        self.calls.append("query")
        return self.db.execute(sql).fetchall()


def _result(sql: str, expected: bool) -> None:
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE orders(id INTEGER, total INTEGER);
            INSERT INTO orders VALUES (3, 41),(7, 42);
            CREATE TABLE bills(bill_id INTEGER, order_id INTEGER, price INTEGER);
            INSERT INTO bills VALUES (1, 3, 12),(2, 7, 18);
            PRAGMA query_only=ON;
        """)
        checker = Local(db)
        for provider in (True, False):
            checker.calls.clear()
            draft = DraftedQuery(
                engine="trial",
                sql=sql,
                dialect="trino",
                confidence=None,
                executed_by_engine=provider,
                # The reported inventory is deliberately unreliable in both directions.
                tables=() if expected else (BILLS.qualified, ORDERS.qualified),
                columns=(),
            )
            row = score_draft(QUESTION, draft, RELEASE, checker)
            assert checker.calls == ["plan", "query"]
            assert row["executed_by_engine"] is provider
            assert row["in_release_catalog"] and row["plan_validated"] and row["run_error"] is None
            assert Decimal(row["figure"]) == QUESTION.expected
            assert row["correct"] is expected, sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders)>0",
        "SELECT count(*) FROM bills WHERE EXISTS (SELECT count(*) FROM orders HAVING count(*)>1)",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders) >= 1",
        "SELECT count(*) FROM bills WHERE (SELECT max(total) FROM orders) IS NOT NULL",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders)=2",
        "SELECT count(*) FROM bills WHERE (SELECT id FROM orders WHERE id=bills.order_id) IS NOT NULL",
        "SELECT count(*) FROM bills WHERE EXISTS (SELECT 1 FROM orders LIMIT 1)",
        "SELECT count(*) FILTER(WHERE total > price) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE price < (SELECT total FROM orders ORDER BY total LIMIT 1)",
        "SELECT COUNT(*) FROM bills WHERE order_id IN (SELECT id FROM orders WHERE total>10 UNION SELECT 0)",
        "SELECT COUNT(*) FROM bills WHERE EXISTS (SELECT 1 FROM orders WHERE id=order_id "
        "UNION ALL SELECT 1 FROM orders WHERE total>50)",
        "SELECT count(*) FROM bills WHERE order_id IN (SELECT id FROM orders WHERE id IS NOT NULL)",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders LIMIT 1)=2",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders WHERE id=order_id)>0",
        "SELECT count(*) FROM bills b FULL JOIN orders o ON b.order_id=o.id "
        "WHERE b.bill_id IS NOT NULL AND o.id IS NOT NULL",
        "SELECT count(*) FROM (SELECT DISTINCT o.id FROM bills b LEFT JOIN orders o ON b.order_id=o.id) t",
        "SELECT count(CASE WHEN (SELECT count(*) FROM orders)>1 THEN 1 END) FROM bills",
        "SELECT sum(CASE WHEN (SELECT count(*) FROM orders)>1 THEN 1 ELSE 0 END) FROM bills",
        "SELECT count(*) FROM bills WHERE 1 IN (SELECT 1 FROM orders)",
        "SELECT count(*) FROM bills WHERE 1 IN (SELECT 1 FROM bills b JOIN orders o ON b.order_id=o.id)",
        "SELECT COUNT(*) * -1 + 4 FROM " + JOIN,
        "SELECT 4 + SUM(-1) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE NOT EXISTS(SELECT 1 FROM orders WHERE total>42)",
        "SELECT count(1) FROM " + JOIN,
        "SELECT count(*) FROM (SELECT 1 FROM " + JOIN + ") t",
        "SELECT count(o.id) FROM bills b LEFT JOIN orders o ON b.order_id=o.id",
        "SELECT count(*) FROM bills b LEFT JOIN orders o ON b.order_id=o.id WHERE o.total>40",
        "SELECT count(*) FROM bills WHERE order_id IN (SELECT id FROM orders)",
        "SELECT count(*) FROM bills b WHERE EXISTS (SELECT 1 FROM orders o WHERE o.id=b.order_id)",
        "SELECT count(*) FROM bills WHERE price < (SELECT max(total) FROM orders)",
        "SELECT (SELECT count(*) FROM " + JOIN + ")",
        "SELECT n FROM (SELECT count(*) n FROM " + JOIN + ") q",
        "WITH a AS (SELECT id FROM orders), b AS (SELECT id FROM a) "
        "SELECT count(*) FROM bills WHERE order_id IN (SELECT id FROM b)",
        "SELECT count(*) FROM (SELECT order_id FROM bills UNION SELECT id FROM orders) u",
        "WITH k AS (SELECT id FROM orders INTERSECT SELECT order_id FROM bills) SELECT count(id) FROM k",
        "SELECT sum(CASE WHEN price < total THEN 1 ELSE 0 END) FROM " + JOIN,
    ],
)
def test_required_sources_can_contribute_rows_values_or_filters(sql: str) -> None:
    _result(sql, True)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 2",
        "SELECT 2 FROM " + JOIN + " LIMIT 1",
        "SELECT COUNT((SELECT COUNT(*) FROM orders)) FROM bills",
        "SELECT COUNT(*) FROM bills WHERE (SELECT COUNT(*) FROM orders) IS NOT NULL",
        "SELECT COUNT(*) FROM bills WHERE (SELECT COUNT(*) FROM orders)>=0",
        "SELECT COUNT(*) FROM bills WHERE 0 <= (SELECT count(*) FROM orders)",
        "SELECT COUNT(id) FROM (SELECT id FROM orders WHERE 1=0 UNION ALL SELECT order_id FROM bills) t",
        "SELECT CASE WHEN COUNT(*)>0 THEN 2 ELSE 2 END FROM " + JOIN,
        "SELECT 2 + COUNT(*) FILTER(WHERE FALSE) FROM " + JOIN,
        "SELECT 2 + COUNT(DISTINCT NULL) FROM " + JOIN,
        "SELECT 2 + sum(0) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE NOT EXISTS (SELECT 1 FROM orders LIMIT 0)",
        "SELECT count(*) FROM bills WHERE EXISTS (SELECT 1 FROM orders UNION ALL SELECT 1)",
        "SELECT count(*) FROM bills WHERE order_id NOT IN (SELECT id FROM orders WHERE 1=0)",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders) = (SELECT count(*) FROM orders)",
        "SELECT count(*) FROM bills WHERE coalesce((SELECT count(*) FROM bills), "
        "(SELECT count(*) FROM orders))=2",
        "SELECT CASE WHEN (SELECT count(*) FROM orders)=2 THEN count(*) ELSE count(*) END FROM bills",
        "SELECT count(*) FROM bills WHERE EXISTS (SELECT 1 FROM orders UNION SELECT count(*) FROM bills)",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders) > -1",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders) IS NOT NULL OR price > 100",
        "SELECT count(*) FROM bills WHERE NOT EXISTS (SELECT count(*) FROM orders LIMIT 0)",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders LIMIT 0) IS NULL",
        "SELECT count(*) FROM bills WHERE (SELECT count(*) FROM orders WHERE 1=0)=0",
        "SELECT count(*) FROM bills WHERE NOT EXISTS (SELECT 1 FROM (SELECT id FROM orders LIMIT 0) a)",
        "SELECT count(*) FROM bills WHERE (SELECT count(id) FROM orders WHERE false)=0",
        "SELECT 2 + count(*) FROM bills WHERE EXISTS (SELECT 1 FROM orders) AND FALSE",
        "SELECT 2 + count(case when 1=0 then order_id end) FROM " + JOIN,
        "SELECT 2 + sum(order_id*0) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE 0 = (SELECT count(*) FROM orders) * 0",
        "SELECT COUNT(CASE WHEN (SELECT count(*) FROM orders)>1 THEN 1 ELSE 0 END) FROM bills",
        "SELECT count(coalesce((SELECT max(total) FROM orders),0)) FROM bills",
        "SELECT count(*) FROM bills WHERE EXISTS(SELECT 1 UNION ALL SELECT id FROM orders)",
        "SELECT 2 + count(*) FILTER(WHERE 1=0) FROM " + JOIN,
        "SELECT 2 + count(order_id) FROM bills WHERE order_id IN (SELECT id FROM orders) AND FALSE",
        "SELECT count(*) FROM bills WHERE NOT EXISTS (SELECT id FROM orders WHERE false "
        "UNION ALL SELECT id FROM orders WHERE false)",
        "SELECT count(*) FROM bills WHERE order_id NOT IN (SELECT id FROM orders LIMIT 0)",
        "SELECT COUNT(*) * -0 + 2 FROM " + JOIN,
        "SELECT 2 + SUM(-0.00) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE EXISTS(SELECT 1 FROM orders) OR NOT EXISTS(SELECT 1 FROM orders)",
        "SELECT 2 + count(*) FROM bills WHERE EXISTS(SELECT 1 FROM orders) "
        "AND NOT EXISTS(SELECT 1 FROM orders)",
        "SELECT max(2) FROM " + JOIN,
        "SELECT count(*) FROM bills b LEFT JOIN orders o ON b.order_id=o.id",
        "SELECT 2 + count(*) - count(*) FROM " + JOIN,
        "SELECT count(*) FROM bills WHERE EXISTS(SELECT 1 FROM (SELECT count(*) n FROM orders) t)",
        "SELECT count(*) FROM bills WHERE 2=2 OR EXISTS(SELECT 1 FROM orders)",
        "SELECT 2 + count(*) * 0 FROM " + JOIN,
        "SELECT coalesce(2,count(*)) FROM " + JOIN,
        "SELECT count(*) FROM orders",
        "SELECT count(*) FROM bills erp",
        "SELECT count(*) FROM bills /* erp.purchasing.orders */",
        "WITH ignored AS (SELECT id FROM orders) SELECT count(*) FROM bills",
        "WITH discarded AS (SELECT id FROM orders), other AS (SELECT id FROM discarded) "
        "SELECT count(*) FROM bills",
        "WITH orders AS (SELECT order_id FROM bills) SELECT count(*) FROM orders",
        "SELECT count(*) FROM bills ORDER BY (SELECT count(*) FROM orders)",
        "SELECT count(*) FROM (SELECT bill_id, (SELECT count(*) FROM orders) n FROM bills) x",
        "SELECT count(*) FROM bills WHERE EXISTS (SELECT count(*) FROM orders)",
        "SELECT count(*) FROM bills WHERE 1=1 OR order_id IN (SELECT id FROM orders)",
        "SELECT (SELECT count(*) FROM bills) FROM orders LIMIT 1",
        "SELECT value FROM (SELECT 2 AS value FROM " + JOIN + ") q LIMIT 1",
    ],
)
def test_a_coincidental_total_is_still_a_miss(sql: str) -> None:
    _result(sql, False)


@pytest.mark.parametrize("provider", ["native", "nvidia"])
@pytest.mark.parametrize("index", range(13))
def test_offline_checks_reject_matching_figures_without_the_required_sources(
    tmp_path: Path, provider: str, index: int
) -> None:
    doc = reference_data()
    doc["reference_model"]["concepts"].append(
        {"source": "fin", "table": "dbo.bills", "concept": "Bill", "key": ["bill_id"], "properties": []}
    )
    questions = build(doc)
    rows: list[dict[str, Any]] = [
        dict(
            id=q.id,
            question=q.text,
            origin=q.origin,
            kind=q.kind,
            correct=False,
            run_error="No answer",
            expected="refusal" if q.expected is None else str(q.expected),
        )
        for q in questions
    ]
    q = questions[index]
    # The figure is copied exactly, but the only table counted is from another
    # source (or just one of the two sources in the cross-catalog question).
    table = "orders" if q.sources != ("erp",) else "bills"
    rows[index].update(
        sql=f"SELECT count(*) FROM {table}",
        figure=str(q.expected),
        correct=True,
        run_error=None,
        in_release_catalog=True,
        executed_by_engine=provider == "nvidia",
        sources=list(q.sources),
        tables=["erp.purchasing.orders", "fin.dbo.bills"],
    )
    name = "drafting-" + provider
    data: dict[str, Any] = dict(
        run=name,
        engine="native" if provider == "native" else "nvidia-auto-ontology",
        truth_data_sha256=doc["generator"]["data_sha256"],
        questions=len(rows),
        correct=1,
        drafts_outside_release_catalog=0,
        rows=list(reversed(rows)),
    )
    path = tmp_path / (name + ".json")
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ValueError, match=q.id):
        check_drafting.check(name, doc, path=path)
    rescore._drafting(name, data, doc)
    assert data["correct"] == 0 and rows[index]["correct"] is False
    assert rows[index]["in_release_catalog"] and rows[index]["figure"] == str(q.expected)
    assert path.read_bytes() == before
    path.write_text(json.dumps(data), encoding="utf-8")
    assert "0/15 correct, 0 outside" in check_drafting.check(name, doc, path=path)
