"""An explicit join needs an approved link for every possible match."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from decimal import Decimal

import pytest

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel, FakeSource
from tests.test_release_projections import BOTH
from tests.test_validation import CATALOG, DELIVERY, ORDER, VENDOR
from trial.questions import Question
from trial.score_drafting import score_draft

BASE = "SELECT count(*) FROM inbound_delivery d JOIN po_header o "
LINK = "d.po_id = o.po_id"
GOOD = BASE + "ON " + LINK


@pytest.mark.parametrize(
    "condition",
    [
        "true",
        "1 = 1",
        "d.po_id IS NOT NULL",
        "o.vendor_id = 1",
        "d.po_id = d.po_id",
        "d.received_date > o.promised_date",
        "d.po_id <> o.po_id",
        "NOT (" + LINK + ")",
        LINK + " OR d.plant_id = 1",
        "(" + LINK + " OR o.po_id IS NULL) AND d.plant_id = 1",
        "CASE WHEN " + LINK + " THEN true ELSE true END",
        "d.po_id + 1 = o.po_id",
        "abs(o.po_id) = d.po_id",
        "CAST(d.po_id AS VARCHAR(2)) = CAST(o.po_id AS VARCHAR(2))",
        "coalesce(o.po_id, 1) = d.po_id",
        "d.po_id IN (o.po_id, 1)",
        "d.po_id IS NOT DISTINCT FROM o.po_id",
        "EXISTS (SELECT 1 FROM vendor v WHERE o.vendor_id = v.vendor_id)",
        "true WHERE " + LINK,
    ],
)
def test_a_filter_or_an_optional_key_cannot_supply_a_relationship(condition: str) -> None:
    result = validate_drafted_sql(BASE + "ON " + condition, CATALOG)
    assert not result.ok and "approved relationship" in str(result.errors)


@pytest.mark.parametrize(
    "sql",
    [
        GOOD,
        BASE + "USING (po_id)",
        BASE + "ON (o.po_id) = (d.po_id)",
        BASE + "ON d.po_id IN (o.po_id)",
        BASE + "ON d.plant_id = 1 AND (" + LINK + " OR o.po_id = d.po_id)",
        BASE + "ON (" + LINK + " AND d.plant_id = 2) OR (o.po_id = d.po_id AND d.plant_id = 3)",
        GOOD + " AND (o.promised_date IS NULL OR d.received_date > o.promised_date)",
        GOOD + " AND NOT (d.plant_id = 3)",
        GOOD + " JOIN vendor v ON o.vendor_id = v.vendor_id",
        GOOD + " JOIN inbound_delivery e ON o.po_id = e.po_id",
        "SELECT count(*) FROM po_header o JOIN vendor v USING (vendor_id) "
        "LEFT JOIN inbound_delivery d ON d.po_id = o.po_id",
        "SELECT count(*) FROM (inbound_delivery d JOIN po_header o ON d.po_id = o.po_id) "
        "JOIN vendor v ON o.vendor_id = v.vendor_id",
        "SELECT count(*) FROM inbound_delivery d JOIN "
        "(po_header o JOIN vendor v ON o.vendor_id = v.vendor_id) ON d.po_id = o.po_id",
        "WITH notes AS (SELECT po_id AS ref FROM inbound_delivery) "
        "SELECT count(*) FROM notes d FULL JOIN (SELECT po_id FROM po_header) o ON d.ref = o.po_id",
    ],
)
def test_approved_links_survive_aliases_grouping_and_filters(sql: str) -> None:
    result = validate_drafted_sql(sql, CATALOG)
    assert result.ok, result.errors


@pytest.mark.parametrize(
    "sql",
    [
        GOOD + " JOIN vendor v ON " + LINK,
        GOOD + " LEFT JOIN po_header x ON " + LINK,
        GOOD + " JOIN vendor v ON o.vendor_id = v.vendor_id OR " + LINK,
        "SELECT count(*) FROM po_header o JOIN inbound_delivery d ON o.vendor_id = v.vendor_id "
        "JOIN vendor v ON o.vendor_id = v.vendor_id",
        "SELECT count(*) FROM inbound_delivery d JOIN "
        "(po_header o JOIN vendor v ON true) ON d.po_id = o.po_id",
        "SELECT count(*) FROM inbound_delivery d JOIN "
        "(po_header o JOIN vendor v ON o.vendor_id = v.vendor_id) ON o.vendor_id = v.vendor_id",
        "SELECT count(*) FROM po_header o WHERE EXISTS "
        "(SELECT 1 FROM vendor v JOIN inbound_delivery d ON o.po_id = d.po_id)",
        "WITH notes AS (SELECT po_id FROM inbound_delivery) "
        "SELECT count(*) FROM po_header o JOIN notes d ON d.po_id=o.po_id JOIN notes e ON d.po_id=o.po_id",
        "SELECT count(*) FROM inbound_delivery d NATURAL JOIN po_header o",
        "SELECT count(*) FROM inbound_delivery d CROSS JOIN UNNEST(ARRAY[1, 2]) AS u(x)",
        "SELECT count(*) FROM inbound_delivery d JOIN (VALUES 1, 2) v ON true",
    ],
)
def test_each_join_needs_its_own_link_between_its_actual_sides(sql: str) -> None:
    assert not validate_drafted_sql(sql, CATALOG).ok


@pytest.mark.parametrize(
    "projection",
    [
        "1",
        "po_id + 1",
        "coalesce(po_id, 1)",
        "max(po_id)",
        "row_number() OVER ()",
        "(SELECT po_id FROM po_header LIMIT 1)",
        "CAST((SELECT po_id FROM po_header LIMIT 1) AS VARCHAR)",
    ],
)
@pytest.mark.parametrize("union", [False, True])
def test_each_projected_branch_must_carry_a_key(projection: str, union: bool) -> None:
    first = "SELECT po_id AS k FROM po_header UNION ALL " if union else ""
    sql = (
        f"WITH orders AS ({first}SELECT {projection} AS k FROM po_header), "
        "renamed AS (SELECT k AS po_id FROM orders) "
        "SELECT count(*) FROM inbound_delivery JOIN renamed USING (po_id)"
    )
    assert not validate_drafted_sql(sql, CATALOG).ok


def test_a_count_only_concept_cannot_be_multiplied_by_an_unrelated_source() -> None:
    assert not validate_drafted_sql("SELECT count(*) FROM stock t JOIN scans s ON true", BOTH).ok


def test_only_the_repaired_join_reaches_the_planner() -> None:
    unsafe = GOOD + " OR o.po_id IS NULL"
    model = FakeModel([{"answerable": True, "sql": sql} for sql in (unsafe, GOOD)])
    source = FakeSource([], {})
    result = NativeEngine(model, source).draft_query("How many deliveries match orders?", CATALOG)
    assert isinstance(result, DraftedQuery) and result.sql == GOOD and result.attempts == 2
    assert "approved relationship" in model.prompts[1] and source.planned == [GOOD]


def test_an_executed_provider_join_without_a_mandatory_link_cannot_earn_credit() -> None:
    draft = DraftedQuery(
        engine="nvidia",
        sql=BASE + "ON true",
        dialect="trino",
        tables=(),
        columns=(),
        confidence=None,
        executed_by_engine=True,
    )
    question = Question(
        id="total",
        text="How many deliveries match orders?",
        kind="count",
        origin="deliveries",
        expected=Decimal(1),
        sources=("erp",),
    )
    source = FakeSource([], {})
    row = score_draft(question, draft, CATALOG, source)
    assert row["executed_by_engine"] and row["in_release_catalog"] is False
    assert not row["correct"] and not source.planned


def test_unlinked_matches_change_the_actual_pairs_even_when_the_count_agrees() -> None:
    deliveries = [1, 1, 3, 5, None, None]
    orders = [1, 2, 4, None]
    expected = [
        (i, j) for i, d in enumerate(deliveries) for j, o in enumerate(orders) if d is not None and d == o
    ]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE inbound_delivery(delivery_id, po_id)")
        db.execute("CREATE TABLE po_header(vendor_id, po_id)")
        db.executemany("INSERT INTO inbound_delivery VALUES (?, ?)", enumerate(deliveries))
        db.executemany("INSERT INTO po_header VALUES (?, ?)", enumerate(orders))
        query = BASE.replace("count(*)", "d.delivery_id, o.vendor_id") + "ON "
        for condition, allowed in (
            (LINK, True),
            ("o.po_id = d.po_id", True),
            ("d.po_id IN (o.po_id)", True),
            ("d.po_id IS NOT DISTINCT FROM o.po_id", False),
            (LINK + " OR d.po_id IS NULL", False),
            ("d.po_id - 1 = o.po_id", False),
            ("1 = 1", False),
        ):
            sql = query + condition
            pairs = sorted(db.execute(sql))
            assert (pairs == expected) == allowed
            if condition == "d.po_id - 1 = o.po_id":
                assert len(pairs) == len(expected)
            assert validate_drafted_sql(sql, CATALOG).ok == allowed


@pytest.mark.parametrize(
    ("left_type", "right_type", "allowed"),
    [
        ("", "", True),
        ("unknown", "unknown", True),
        ("integer", "bigint", True),
        ("SMALLINT", "int", True),
        ("tinyint", "", True),
        ("", "integer", False),
        ("varchar", "bigint", False),
        ("varchar", "", False),
        ("decimal(15,2)", "bigint", False),
        ("double", "double", False),
    ],
)
@pytest.mark.parametrize("projected", [True, False])
def test_bigint_cast_depends_on_the_two_keys_only(
    left_type: str, right_type: str, allowed: bool, projected: bool
) -> None:
    typed = tuple(
        CatalogTable(ref=ref, columns=(CatalogColumn(name="po_id", type=kind),))
        for ref, kind in ((DELIVERY, left_type), (ORDER, right_type))
        if kind
    )
    unrelated = CatalogTable(ref=VENDOR, columns=(CatalogColumn(name="vendor_id", type="varchar"),))
    if projected:
        sql = (
            "WITH docs AS (SELECT CAST(po_id AS BIGINT) AS po_id FROM inbound_delivery) "
            "SELECT count(*) FROM po_header JOIN docs USING (po_id)"
        )
    else:
        sql = BASE + "ON o.po_id = CAST(d.po_id AS BIGINT)"
    for tables in (typed, (*typed, unrelated)):
        release = CATALOG.model_copy(update={"tables": tables})
        assert validate_drafted_sql(sql, release).ok == allowed
