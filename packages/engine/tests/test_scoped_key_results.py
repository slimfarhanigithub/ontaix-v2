"""A formatted parcel reference is distinct from the decimal text of a booking key."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel
from tests.test_text_keys import CATALOG, Source

REFERENCE = "p.booking_ref"
TEXT_KEY = "CAST(b.booking_id AS VARCHAR)"


def _sqlite(sql: str) -> str:
    """Keep the original expressions and map the two Trino schemas to attached databases."""
    tree = sqlglot.parse_one(sql, read="trino")
    for table in tree.find_all(exp.Table):
        table.set("catalog", None)
    return tree.sql(dialect="sqlite")


@pytest.mark.parametrize(
    ("pattern", "negative"),
    [
        pytest.param(
            "SELECT count(*) FROM warehouse.dispatch.parcel p JOIN sales.online.booking b ON {ref} = {key}",
            False,
            id="direct",
        ),
        pytest.param(
            "WITH labels AS (SELECT {ref} AS label FROM warehouse.dispatch.parcel p) "
            "SELECT count(*) FROM labels l JOIN sales.online.booking b ON {key} = l.label",
            False,
            id="cte",
        ),
        pytest.param(
            "SELECT count(*) FROM (SELECT d.label AS code FROM "
            "(SELECT {ref} AS label FROM warehouse.dispatch.parcel p) d) scan "
            "JOIN (SELECT {key} AS code FROM sales.online.booking b) booked ON scan.code = booked.code",
            False,
            id="nested-derived-tables",
        ),
        pytest.param(
            "SELECT count(*) FROM warehouse.dispatch.parcel p "
            "WHERE {ref} IN (SELECT {key} FROM sales.online.booking b)",
            False,
            id="in",
        ),
        pytest.param(
            "SELECT count(*) FROM warehouse.dispatch.parcel p "
            "WHERE {ref} NOT IN (SELECT {key} FROM sales.online.booking b)",
            True,
            id="not-in",
        ),
    ],
)
@pytest.mark.parametrize(
    ("ref", "key", "padding"),
    [
        pytest.param("CAST(p.booking_ref AS BIGINT)", "b.booking_id", "00{}", id="leading-zeros"),
        pytest.param("TRIM(p.booking_ref)", TEXT_KEY, " {} ", id="spaces"),
    ],
)
def test_only_the_exact_booking_count_reaches_planning(
    pattern: str, negative: bool, ref: str, key: str, padding: str
) -> None:
    exact = pattern.format(ref=REFERENCE, key=TEXT_KEY)
    lossy = pattern.format(ref=ref, key=key)
    # All numeric conversions are in range. The difference comes from losing the spelling.
    for ids in ((7,), (18, 904), (410, 509, 6_000_000_000)):
        keys = {str(i) for i in ids}
        parcels = [None, "0", str(ids[0]), padding.format(ids[-1])]
        parcels.extend(str(i) for i in ids)
        parcels.extend(padding.format(i) for i in ids)
        # A null reference qualifies for neither IN nor NOT IN against these nonempty sets.
        expected = sum((value in keys) != negative for value in parcels if value is not None)
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(
                """
                ATTACH ':memory:' AS dispatch;
                ATTACH ':memory:' AS online;
                CREATE TABLE dispatch.parcel(booking_ref TEXT);
                CREATE TABLE online.booking(booking_id INTEGER PRIMARY KEY);
                """
            )
            db.executemany("INSERT INTO dispatch.parcel VALUES (?)", [(value,) for value in parcels])
            db.executemany("INSERT INTO online.booking VALUES (?)", [(i,) for i in ids])
            assert db.execute(_sqlite(exact)).fetchone()[0] == expected
            assert db.execute(_sqlite(lossy)).fetchone()[0] != expected

    assert validate_drafted_sql(exact, CATALOG).ok
    assert not validate_drafted_sql(lossy, CATALOG).ok
    source = Source()
    model = FakeModel([{"answerable": True, "sql": sql} for sql in (lossy, exact)])
    question = "How many parcels have no matching booking?" if negative else "How many parcels have bookings?"
    draft = NativeEngine(model, source, max_attempts=2).draft_query(question, CATALOG)
    assert source.planned == [exact]
    assert isinstance(draft, DraftedQuery) and draft.sql == exact and draft.attempts == 2
