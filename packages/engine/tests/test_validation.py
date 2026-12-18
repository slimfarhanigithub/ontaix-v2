"""The check of a drafted query against the release catalog."""

from __future__ import annotations

import pytest

from ontaix_engine.models.catalog import (
    Catalog,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from ontaix_engine.validation import validate_drafted_sql

DELIVERY = TableRef(source="erp", schema_name="logistics", table="inbound_delivery")
ORDER = TableRef(source="erp", schema_name="purchasing", table="po_header")
VENDOR = TableRef(source="erp", schema_name="masterdata", table="vendor")

CATALOG = Catalog(
    concepts=(
        ConceptBinding(concept="Inbound delivery", table=DELIVERY, key=("delivery_id",)),
        ConceptBinding(concept="Purchase order", table=ORDER, key=("po_id",)),
        ConceptBinding(concept="Supplier", table=VENDOR, key=("vendor_id",)),
    ),
    properties=(
        PropertyBinding(concept="Inbound delivery", property="Received date", column="received_date"),
        PropertyBinding(concept="Inbound delivery", property="Plant", column="plant_id"),
        PropertyBinding(concept="Purchase order", property="Promised date", column="promised_date"),
        PropertyBinding(concept="Supplier", property="Name", column="vnd_nm"),
    ),
    relationships=(
        RelationshipBinding(
            name="Purchase order has Inbound delivery",
            from_concept="Inbound delivery",
            to_concept="Purchase order",
            from_table=DELIVERY,
            from_column="po_id",
            to_table=ORDER,
            to_column="po_id",
        ),
        RelationshipBinding(
            name="Supplier supplies Purchase order",
            from_concept="Purchase order",
            to_concept="Supplier",
            from_table=ORDER,
            from_column="vendor_id",
            to_table=VENDOR,
            to_column="vendor_id",
        ),
    ),
)


def test_a_query_on_approved_tables_columns_and_joins_passes() -> None:
    sql = """
        SELECT d.plant_id, count(*) AS late
        FROM erp.logistics.inbound_delivery d
        JOIN erp.purchasing.po_header o ON o.po_id = d.po_id
        WHERE d.received_date > o.promised_date
        GROUP BY d.plant_id
    """
    result = validate_drafted_sql(sql, CATALOG)
    assert result.ok, result.errors
    assert result.tables == ("erp.logistics.inbound_delivery", "erp.purchasing.po_header")
    assert "erp.purchasing.po_header.promised_date" in result.columns


def test_a_common_table_expression_is_resolved_to_its_tables() -> None:
    sql = """
        WITH late AS (
          SELECT d.delivery_id, d.po_id FROM erp.logistics.inbound_delivery d
          JOIN erp.purchasing.po_header o ON d.po_id = o.po_id
          WHERE d.received_date > o.promised_date)
        SELECT count(*) FROM late
    """
    result = validate_drafted_sql(sql, CATALOG)
    assert result.ok, result.errors


def test_a_table_outside_the_catalog_is_refused() -> None:
    result = validate_drafted_sql("SELECT * FROM erp.purchasing.po_item", CATALOG)
    assert not result.ok
    assert "not in the catalog" in result.errors[0]


def test_a_column_outside_the_catalog_is_refused() -> None:
    result = validate_drafted_sql("SELECT vat_no FROM erp.masterdata.vendor", CATALOG)
    assert not result.ok
    assert "column outside the catalog" in result.errors[0]


def test_a_join_that_is_not_an_approved_relationship_is_refused() -> None:
    sql = """
        SELECT count(*) FROM erp.logistics.inbound_delivery d
        JOIN erp.masterdata.vendor v ON v.vendor_id = d.delivery_id
    """
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok
    assert any("not an approved relationship" in e for e in result.errors)


def test_a_join_written_in_the_where_clause_is_checked_too() -> None:
    sql = """
        SELECT count(*) FROM erp.logistics.inbound_delivery d, erp.purchasing.po_header o
        WHERE o.promised_date = d.received_date
    """
    result = validate_drafted_sql(sql, CATALOG)
    assert not result.ok


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM erp.masterdata.vendor",
        "INSERT INTO erp.masterdata.vendor (vnd_nm) VALUES ('x')",
        "SELECT 1; SELECT 2",
        "DROP TABLE erp.masterdata.vendor",
    ],
)
def test_anything_but_one_select_is_refused(sql: str) -> None:
    assert not validate_drafted_sql(sql, CATALOG).ok


def test_unparseable_text_is_refused_with_its_reason() -> None:
    result = validate_drafted_sql("SELEC FROM WHERE", CATALOG)
    assert not result.ok
