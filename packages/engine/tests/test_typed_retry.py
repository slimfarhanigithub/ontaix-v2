"""Only an exact key match should reach the planner, including on a later proposal."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.native_engine import NativeEngine
from ontaix_engine.validation import validate_drafted_sql
from tests.test_native_engine import FakeModel
from tests.test_scoped_joins import BASE, BOOKING, PARCEL, TEXT
from tests.test_scoped_key_results import _sqlite
from tests.test_text_keys import CATALOG, GOOD, LOSSY, START, Source
from tests.test_validation import CATALOG as PURCHASES

REF = "p.booking_ref"
NUMBER = "CAST(p.booking_ref AS BIGINT)"
KEY = "b.booking_id"


def _retry(first: str, second: str, third: str) -> None:
    model = FakeModel([{"answerable": True, "sql": sql} for sql in (first, second, third)])
    source = Source()
    draft = NativeEngine(model, source).draft_query("Which references match bookings?", CATALOG)
    assert source.planned == [third]
    assert isinstance(draft, DraftedQuery) and draft.sql == third and draft.attempts == 3
    for prompt in model.prompts[1:]:
        assert "preserve the text reference" in prompt


@pytest.mark.parametrize("op", ["INTERSECT", "EXCEPT"])
@pytest.mark.parametrize("reverse", [True, False])
@pytest.mark.parametrize(("ref", "key"), [(NUMBER, KEY), ("TRIM(p.booking_ref)", TEXT)])
def test_sets_compare_by_position_and_return_only_expected_identities(
    op: str, reverse: bool, ref: str, key: str
) -> None:
    def query(left: str, right: str) -> str:
        a = f"SELECT 1 AS n, {left} AS label FROM {PARCEL} p"
        b = f"SELECT 1 AS n, {right} AS id FROM {BOOKING} b"
        if reverse:
            a, b = b, a
        return f"WITH matches AS ({a} {op} {b}) SELECT * FROM matches"

    bookings = [9_007_199_254_740_993 + i * 19 for i in range(113)]
    labels: list[str | None] = [
        ("{}", "00{}", " {} ", "+{}")[i % 4].format(n) for i, n in enumerate(bookings)
    ]
    labels.extend([labels[0], None, "181"])
    a, b = set(labels), {str(n) for n in bookings}
    if reverse:
        a, b = b, a
    expected = a & b if op == "INTERSECT" else a - b
    exact = query(REF, TEXT)
    lossy = query(ref, key)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(
            """
            ATTACH ':memory:' AS dispatch;
            ATTACH ':memory:' AS online;
            CREATE TABLE dispatch.parcel(booking_ref TEXT);
            CREATE TABLE online.booking(booking_id INTEGER PRIMARY KEY);
            """
        )
        db.executemany("INSERT INTO dispatch.parcel VALUES (?)", [(v,) for v in labels])
        db.executemany("INSERT INTO online.booking VALUES (?)", [(v,) for v in bookings])
        rows = db.execute(_sqlite(exact)).fetchall()
        assert len(rows) == len(expected) and set(rows) == {(1, v) for v in expected}
        assert len(db.execute(_sqlite(lossy)).fetchall()) != len(expected)
    _retry(START + LOSSY, lossy, exact)


@pytest.mark.parametrize(
    "pattern",
    [
        "EXISTS (SELECT {ref} INTERSECT SELECT {key} FROM " + BOOKING + " b)",
        "NOT EXISTS (SELECT {ref} EXCEPT SELECT {key} FROM " + BOOKING + " b)",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE NOT ({ref} <> {key}))",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE NOT ({ref} IS DISTINCT FROM {key}))",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE {ref} BETWEEN {key} AND {key})",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE {ref} <= {key} AND {ref} >= {key})",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE CASE {ref} WHEN {key} THEN true ELSE false END)",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE {ref} IS NOT NULL AND NULLIF({ref}, {key}) IS NULL)",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE contains(ARRAY[{key}], {ref}))",
        "EXISTS (SELECT 1 FROM " + BOOKING + " b WHERE array_position(ARRAY[{key}], {ref}) > 0)",
        "{ref} = ANY (SELECT {key} FROM " + BOOKING + " b)",
        "{ref} <> ALL (SELECT {key} FROM " + BOOKING + " b)",
    ],
)
def test_indirect_comparisons_follow_the_same_types(pattern: str) -> None:
    _retry(
        START + LOSSY, BASE + pattern.format(ref=NUMBER, key=KEY), BASE + pattern.format(ref=REF, key=TEXT)
    )


@pytest.mark.parametrize(
    "expression",
    [
        "(array_agg({key}))[1]",
        "element_at(array_agg({key} ORDER BY b.booking_id), 1)",
        "array_max(array_agg({key}))",
        "max({key})",
        "min(DISTINCT {key})",
        "max({key}) FILTER (WHERE b.booking_id > 0)",
        "max_by({key}, b.booking_id)",
        "any_value({key})",
        "max({key}) OVER (PARTITION BY b.booking_id)",
        "first_value({key}) IGNORE NULLS OVER (ORDER BY b.booking_id)",
        "last_value({key}) OVER (ORDER BY b.booking_id)",
        "nth_value({key}, 1) OVER (ORDER BY b.booking_id)",
        "lag({key}) OVER (ORDER BY b.booking_id)",
        "lead(NULL, 1, {key}) OVER (ORDER BY b.booking_id)",
    ],
)
def test_functions_returning_a_key_still_require_the_exact_text(expression: str) -> None:
    def query(ref: str, key: str) -> str:
        return BASE + f"{ref} IN (SELECT {expression.format(key=key)} FROM {BOOKING} b)"

    _retry(START + LOSSY, query(NUMBER, KEY), query(REF, TEXT))


def test_a_conversion_around_a_grouped_result_cannot_conceal_a_lossy_key() -> None:
    sql = BASE + f"{REF} IN (SELECT TRIM(MAX({TEXT})) FROM {BOOKING} b)"
    _retry(START + LOSSY, sql, START + GOOD)
    sql = START + f"{REF} = (SELECT MAX({TEXT}) FROM {BOOKING} b)"
    assert not validate_drafted_sql(sql, CATALOG).ok


@pytest.mark.parametrize(
    "sql",
    [
        START + f"{REF} = CAST({TEXT} AS VARCHAR)",
        START + f"{REF} = CAST(CAST({KEY} AS BIGINT) AS VARCHAR)",
        f"WITH k AS (SELECT {TEXT} AS code FROM {BOOKING} b) "
        f"SELECT count(*) FROM {PARCEL} p JOIN k ON {REF} = CAST(k.code AS VARCHAR)",
        BASE + f"{REF} IN (SELECT CAST(max({KEY}) AS VARCHAR) FROM {BOOKING} b)",
    ],
)
def test_redundant_unbounded_text_and_proven_integer_widening_are_lossless(sql: str) -> None:
    _retry(START + LOSSY, START + LOSSY, sql)


@pytest.mark.parametrize("op", ["INTERSECT", "EXCEPT", "INTERSECT ALL", "EXCEPT ALL"])
def test_set_operations_cannot_invent_a_relationship(op: str) -> None:
    sql = f"SELECT delivery_id FROM inbound_delivery {op} SELECT po_id FROM po_header"
    result = validate_drafted_sql(sql, PURCHASES)
    assert not result.ok and "not an approved relationship" in str(result.errors)
    assert validate_drafted_sql(sql.replace("delivery_id", "po_id"), PURCHASES).ok
    assert validate_drafted_sql(
        sql.replace("po_id FROM po_header", "delivery_id FROM inbound_delivery"), PURCHASES
    ).ok


@pytest.mark.parametrize(
    "sql",
    [
        f"SELECT {NUMBER} FROM {PARCEL} p UNION SELECT {KEY} FROM {BOOKING} b",
        f"SELECT {NUMBER} FROM {PARCEL} p UNION ALL SELECT {KEY} FROM {BOOKING} b",
        f"SELECT count({NUMBER}) FROM {PARCEL} p EXCEPT SELECT count({KEY}) FROM {BOOKING} b",
        f"SELECT count({REF}) OVER () FROM {PARCEL} p INTERSECT SELECT count({KEY}) FROM {BOOKING} b",
        BASE + f"CAST({REF} AS BIGINT) IN (SELECT row_number() OVER (ORDER BY {KEY}) FROM {BOOKING} b)",
    ],
)
def test_independent_results_and_combined_lists_are_not_key_membership(sql: str) -> None:
    assert validate_drafted_sql(sql, CATALOG).ok


def test_comparing_independent_date_aggregates_still_works() -> None:
    sql = (
        "SELECT count(*) FROM inbound_delivery d JOIN po_header o ON d.po_id = o.po_id "
        "HAVING max(d.received_date) = max(o.promised_date)"
    )
    assert validate_drafted_sql(sql, PURCHASES).ok


def test_repeated_lossy_aggregates_fail_without_a_plan_or_a_business_gap() -> None:
    sql = BASE + f"{NUMBER} IN (SELECT max({KEY}) FROM {BOOKING} b GROUP BY {KEY})"
    source = Source()
    model = FakeModel([{"answerable": True, "sql": sql}] * 3)
    draft = NativeEngine(model, source).draft_query("Which parcels have bookings?", CATALOG)
    assert isinstance(draft, DraftRefused) and draft.failed and not draft.missing
    assert not source.planned
