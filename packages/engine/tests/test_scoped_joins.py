"""Join validation follows the named outputs of the query block that defines each alias."""

from __future__ import annotations

import pytest

from ontaix_engine.validation import validate_drafted_sql
from tests.test_text_keys import CATALOG, GOOD, LOSSY, START
from tests.test_validation import CATALOG as PURCHASES

PARCEL = "warehouse.dispatch.parcel"
BOOKING = "sales.online.booking"
BASE = f"SELECT count(*) FROM {PARCEL} p WHERE "
TEXT = "CAST(b.booking_id AS VARCHAR)"


@pytest.mark.parametrize(
    "sql",
    [
        f"WITH r(code) AS (SELECT p.booking_ref FROM {PARCEL} p) "
        f"SELECT count(*) FROM r JOIN {BOOKING} b ON TRY_CAST(r.code AS BIGINT) = b.booking_id",
        f"WITH r AS (SELECT TRIM(booking_ref) AS x FROM {PARCEL}), s AS (SELECT x AS y FROM r) "
        f"SELECT count(*) FROM s JOIN {BOOKING} b ON s.y IS NOT DISTINCT FROM {TEXT}",
        f"SELECT count(*) FROM {BOOKING} b WHERE b.booking_id NOT IN "
        f"(SELECT r.value FROM (SELECT CAST(booking_ref AS BIGINT) AS value FROM {PARCEL}) r)",
        f"{BASE}p.booking_ref IN "
        f"(SELECT {TEXT} FROM {BOOKING} b UNION ALL SELECT CAST(booking_id AS VARCHAR(3)) FROM {BOOKING})",
        f"{BASE}p.booking_ref IN (SELECT CAST(q.value AS VARCHAR) FROM "
        f"(SELECT booking_id + 0 AS value FROM {BOOKING}) q)",
        f"WITH k AS (SELECT booking_id FROM {BOOKING}) {BASE}EXISTS (SELECT 1 FROM k b WHERE {LOSSY})",
        f"WITH k AS (SELECT {TEXT} AS x FROM {BOOKING} b) {BASE}TRIM(p.booking_ref) IN (SELECT x FROM k)",
        f"{START}{LOSSY} WHERE EXISTS (SELECT 1 FROM {BOOKING} p WHERE p.booking_id > 0)",
        f"WITH q AS (SELECT booking_id FROM {BOOKING}) {BASE}"
        "CAST(p.booking_ref AS BIGINT) = (SELECT booking_id FROM q LIMIT 1)",
        f"{BASE}p.booking_ref IN (SELECT {TEXT} FROM {BOOKING} b WHERE {LOSSY})",
    ],
)
def test_a_lossy_key_is_refused_across_query_blocks(sql: str) -> None:
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok
    assert any("preserve the text reference" in reason for reason in result.errors)


@pytest.mark.parametrize(
    "sql",
    [
        f"WITH r(code) AS (SELECT p.booking_ref FROM {PARCEL} p) "
        f"SELECT count(*) FROM r JOIN {BOOKING} b ON r.code = {TEXT}",
        f"WITH k AS (SELECT {TEXT} AS x FROM {BOOKING} b) "
        f"{BASE}p.booking_ref IN (SELECT x FROM k UNION ALL SELECT x FROM k)",
        f"{BASE}p.booking_ref NOT IN (SELECT CAST(p.booking_id AS VARCHAR) FROM {BOOKING} p)",
        f"{BASE}p.booking_ref IN (SELECT CAST(b.booking_id AS VARCHAR) FROM {BOOKING} b "
        "WHERE b.booking_id IN (1, 2))",
        f"{START}{GOOD} WHERE EXISTS (SELECT 1 FROM {BOOKING} p WHERE p.booking_id = 1)",
        f"WITH x AS (SELECT count(p.booking_ref) AS n FROM {PARCEL} p), "
        f"y AS (SELECT count(b.booking_id) AS n FROM {BOOKING} b) "
        "SELECT n FROM x WHERE n IN (SELECT n FROM y)",
        f"SELECT count(*) FROM {BOOKING} b WHERE {TEXT} IN "
        f"(SELECT p.booking_ref FROM {PARCEL} p WHERE p.booking_ref IN ('1', '03'))",
    ],
)
def test_qualified_sources_do_not_leak_between_scopes(sql: str) -> None:
    result = validate_drafted_sql(sql, CATALOG)
    assert result.ok, result.errors
    assert result.tables == tuple(sorted((PARCEL, BOOKING)))
    assert result.columns == tuple(sorted((PARCEL + ".booking_ref", BOOKING + ".booking_id")))


@pytest.mark.parametrize(
    "sql",
    [
        "WITH q AS (SELECT promised_date AS d FROM erp.purchasing.po_header) "
        "SELECT count(*) FROM q JOIN erp.logistics.inbound_delivery i ON q.d = i.received_date",
        "SELECT count(*) FROM erp.logistics.inbound_delivery i WHERE i.delivery_id IN "
        "(SELECT o.po_id FROM erp.purchasing.po_header o)",
        "SELECT count(*) FROM erp.logistics.inbound_delivery i JOIN "
        "(SELECT po_id AS x FROM erp.purchasing.po_header) p ON p.x = i.delivery_id",
    ],
)
def test_unapproved_relationships_cannot_use_projected_aliases(sql: str) -> None:
    result = validate_drafted_sql(sql, PURCHASES)
    assert not result.ok and any("not an approved relationship" in e for e in result.errors)


def test_cte_name_only_applies_within_its_own_query_block() -> None:
    sql = (
        "SELECT count(*) FROM unrelated WHERE EXISTS "
        f"(WITH unrelated AS (SELECT * FROM {PARCEL}) SELECT 1 FROM unrelated)"
    )
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok and "unrelated" in str(result.errors)


@pytest.mark.parametrize("name,use", [("Labels", "labels"), ("labels", "LABELS"), ("Labels", "LaBeLs")])
def test_query_block_names_follow_the_dialect(name: str, use: str) -> None:
    sql = (
        f"WITH {name} AS (SELECT p.booking_ref AS label FROM {PARCEL} p) "
        f"SELECT count(*) FROM {use} JOIN {BOOKING} b ON "
    )
    assert validate_drafted_sql(sql + f"{use}.label = {TEXT}", CATALOG).ok
    result = validate_drafted_sql(sql + f"TRIM({use}.label) = {TEXT}", CATALOG)
    assert not result.ok and "preserve the text reference" in str(result.errors)


@pytest.mark.parametrize(
    "condition",
    [
        "TRIM({scalar}) = " + TEXT,
        "TRY_CAST({scalar} AS BIGINT) = b.booking_id",
        "COALESCE({scalar}, '0') = " + TEXT,
    ],
)
def test_transformed_scalar_projection_is_traced_separately_from_its_filters(condition: str) -> None:
    scalar = f"(SELECT p.booking_ref FROM {PARCEL} p WHERE p.booking_ref <> '0' LIMIT 1)"
    query = f"SELECT count(*) FROM {BOOKING} b WHERE "
    assert validate_drafted_sql(query + f"{scalar} = {TEXT}", CATALOG).ok
    result = validate_drafted_sql(query + condition.format(scalar=scalar), CATALOG)
    assert not result.ok and "preserve the text reference" in str(result.errors)


def test_key_in_an_expression_list_needs_the_same_check_as_a_subquery() -> None:
    condition = f"p.booking_ref IN ({TEXT}, '1')"
    assert not validate_drafted_sql(START + condition, CATALOG).ok
    assert validate_drafted_sql(START + GOOD + " WHERE " + condition, CATALOG).ok
    result = validate_drafted_sql(START + "TRY_CAST(p.booking_ref AS BIGINT) IN (b.booking_id, 1)", CATALOG)
    assert not result.ok and "preserve the text reference" in str(result.errors)


def test_derived_table_does_not_remove_the_join_condition_requirement() -> None:
    sql = f"SELECT count(*) FROM {PARCEL} p CROSS JOIN (SELECT booking_id FROM {BOOKING}) b"
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok and "no condition" in str(result.errors)


def test_ambiguous_projected_fields_and_multi_column_membership_are_refused() -> None:
    ambiguous = (
        f"WITH r AS (SELECT p.booking_ref code, TRIM(p.booking_ref) code FROM {PARCEL} p) "
        f"SELECT count(*) FROM r JOIN {BOOKING} b ON r.code = {TEXT}"
    )
    assert not validate_drafted_sql(ambiguous, CATALOG).ok
    multiple = BASE + f"p.booking_ref IN (SELECT {TEXT}, b.booking_id FROM {BOOKING} b)"
    assert not validate_drafted_sql(multiple, CATALOG).ok


def test_repeated_cte_references_do_not_authorize_an_unapproved_self_join() -> None:
    sql = (
        f"WITH r AS (SELECT p.booking_ref code FROM {PARCEL} p) "
        "SELECT count(*) FROM r x JOIN r y ON x.code = y.code"
    )
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok and "not an approved relationship" in str(result.errors)


def test_using_checks_the_key_conversion_captured_in_a_cte() -> None:
    sql = (
        f"WITH r AS (SELECT try_cast(p.booking_ref AS bigint) booking_id FROM {PARCEL} p) "
        f"SELECT count(*) FROM r JOIN {BOOKING} b USING (booking_id)"
    )
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok and "preserve the text reference" in str(result.errors)


def test_the_second_set_branch_follows_its_output_position_instead_of_its_label() -> None:
    query = (
        f"WITH k AS (SELECT 1 n, {TEXT} AS label FROM {BOOKING} b "
        f"UNION ALL SELECT 1 n, {{key}} AS another_name FROM {BOOKING} b) "
        f"SELECT count(*) FROM {PARCEL} p JOIN k ON p.booking_ref = k.label"
    )
    assert validate_drafted_sql(query.format(key=TEXT), CATALOG).ok
    result = validate_drafted_sql(query.format(key="CAST(b.booking_id AS VARCHAR(3))"), CATALOG)
    assert not result.ok and "preserve the text reference" in str(result.errors)
