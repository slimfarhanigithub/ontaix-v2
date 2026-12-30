"""Preserve original Trino expressions when supplying missing catalog names."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.models.catalog import (
    Catalog,
    ConceptBinding,
    PropertyBinding,
    RelationshipBinding,
    TableRef,
)
from trial.score_drafting import checked_sql

invoice = TableRef(source="fin", schema_name="dbo", table="invoice")
order = TableRef(source="erp", schema_name="purchasing", table="po_header")
release = Catalog(
    concepts=(
        ConceptBinding(concept="Invoice", table=invoice, key=("invoice_id",)),
        ConceptBinding(concept="Order", table=order, key=("po_id",)),
    ),
    properties=tuple(
        PropertyBinding(concept=c, property=k, column=k)
        for c, k in (
            ("Invoice", "invoice_id"),
            ("Invoice", "amount_net"),
            ("Invoice", "purchase_order_number"),
            ("Order", "po_id"),
            ("Order", "net_val"),
        )
    ),
    relationships=(
        RelationshipBinding(
            name="Order billed",
            from_concept="Invoice",
            to_concept="Order",
            from_table=invoice,
            from_column="purchase_order_number",
            to_table=order,
            to_column="po_id",
        ),
    ),
)

Q13 = (
    "SELECT COUNT(*) AS invoice_count FROM fin.dbo.invoice AS i JOIN erp.purchasing.po_header AS po "
    "ON i.purchase_order_number = CAST(po.po_id AS VARCHAR) "
    "WHERE i.amount_net > po.net_val * DECIMAL '1.02'"
)


@pytest.mark.parametrize("left", ["fin.dbo.invoice", "dbo.invoice", '"dbo"."invoice"'])
@pytest.mark.parametrize("right", ["erp.purchasing.po_header", "purchasing.po_header"])
def test_explicit_decimal_keeps_scale_and_only_missing_prefixes_are_added(left: str, right: str) -> None:
    sql = Q13.replace("fin.dbo.invoice", left).replace("erp.purchasing.po_header", right)
    expected = Q13.replace("fin.dbo.invoice", 'fin."dbo"."invoice"') if '"' in left else Q13
    sent, check, tree = checked_sql(sql, release)
    assert check.ok and tree is not None
    assert sent == expected


@pytest.mark.parametrize("literal", ["DECIMAL '1.02'", "1.02", "CAST('1.02' AS DECIMAL)", "1.02e0"])
def test_qualification_preserves_comments_aliases_literals_and_non_ascii(literal: str) -> None:
    sql = (
        "WITH c AS (select amount_net from dbo.invoice i /* dbo.invoice */)\n"
        "SELECT COUNT(*) FROM c WHERE '🟢 dbo.invoice' = '🟢 dbo.invoice' AND amount_net > " + literal
    )
    sent, check, _ = checked_sql(sql, release)
    assert check.ok and sent == sql.replace("from dbo.invoice", "from fin.dbo.invoice")


def test_mixed_quoted_case_and_spacing_are_preserved() -> None:
    sql = 'SELECT count(*) FROM "dbo" /* dbo */ . "invoice"'
    sent, check, _ = checked_sql(sql, release)
    assert check.ok and sent == 'SELECT count(*) FROM fin."dbo" /* dbo */ . "invoice"'


@pytest.mark.parametrize("bad", ["missing", "negative", "boolean", "wrong", "past_end"])
def test_uncertain_schema_position_stops_before_planning(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    sql = "SELECT COUNT(*) FROM dbo.invoice"
    parse = sqlglot.parse_one

    def damaged(*args, **kwargs):
        tree = parse(*args, **kwargs)
        if not args or args[0] != sql:
            return tree
        node = next(tree.find_all(exp.Table)).args["db"]
        if bad == "missing":
            node.meta.clear()
        else:
            node.meta["start"] = {"negative": -2, "boolean": True, "wrong": 1, "past_end": 999}[bad]
        return tree

    monkeypatch.setattr(sqlglot, "parse_one", damaged)
    _, check, tree = checked_sql(sql, release)
    assert not check.ok and tree is None


def test_empty_leading_statement_fails_closed() -> None:
    _, check, tree = checked_sql(";SELECT count(*) FROM dbo.invoice", release)
    assert not check.ok and tree is None


@pytest.mark.parametrize("extra", ["WHERE 'dbo'='dbo'", "/* dbo */", "-- dbo"])
def test_schema_offsets_must_identify_a_real_table_not_matching_text(
    monkeypatch: pytest.MonkeyPatch, extra: str
) -> None:
    sql = "SELECT COUNT(*) FROM dbo.invoice " + extra
    parse = sqlglot.parse_one

    def damaged(*args, **kwargs):
        tree = parse(*args, **kwargs)
        if not args or args[0] != sql:
            return tree
        node = next(tree.find_all(exp.Table)).args["db"]
        node.meta.update(start=sql.rindex("dbo"), end=sql.rindex("dbo") + 2)
        return tree

    monkeypatch.setattr(sqlglot, "parse_one", damaged)
    _, check, tree = checked_sql(sql, release)
    assert not check.ok and tree is None
