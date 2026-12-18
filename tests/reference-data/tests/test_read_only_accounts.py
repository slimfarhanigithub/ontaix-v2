"""US-140: the product's account on every data source reads and cannot write (AGENTS.md section 2:
data sources are read-only by contract and by test)."""

from __future__ import annotations

import pytest
from conftest import mssql_reader, mysql_reader, pg_admin, pg_reader

pytestmark = pytest.mark.stack

PG_WRITES = [
    "INSERT INTO masterdata.plant VALUES ('P999', 'x', 'DE', 'x', 'Europe/Berlin', DATE '2026-01-01')",
    "UPDATE purchasing.po_header SET status = 'CL' WHERE po_id = 4500000001",
    "DELETE FROM logistics.inbound_delivery WHERE delivery_id = 80000001",
    "CREATE TABLE masterdata.probe (x int)",
    "TRUNCATE purchasing.po_item",
]


@pytest.mark.parametrize("statement", PG_WRITES)
def test_us140_erp_reader_cannot_write(loaded, statement):
    con = pg_reader("erp")
    try:
        assert con.run("SELECT count(*) FROM purchasing.po_header")[0][0] > 0
        with pytest.raises(Exception) as refused:
            con.run(statement)
        assert "read-only transaction" in str(refused.value) or "permission denied" in str(refused.value)
    finally:
        con.close()


def test_us140_erp_reader_cannot_lift_read_only_and_write(loaded):
    con = pg_reader("erp")
    try:
        con.run("SET default_transaction_read_only = off")
        con.run("SET transaction_read_only = off")
        with pytest.raises(Exception) as refused:
            con.run("UPDATE purchasing.po_header SET status = 'CL' WHERE po_id = 4500000001")
        assert "permission denied" in str(refused.value)
    finally:
        con.close()


@pytest.mark.tpch
def test_us140_tpch_reader_reads_and_cannot_write(tpch_loaded):
    con = pg_reader("tpch")
    try:
        assert con.run("SELECT count(*) FROM region")[0][0] == 5
        con.run("SET default_transaction_read_only = off")
        with pytest.raises(Exception) as refused:
            con.run("DELETE FROM region")
        assert "permission denied" in str(refused.value)
    finally:
        con.close()


def test_us140_reader_cannot_open_the_load_markers(loaded):
    with pytest.raises(Exception) as refused:
        pg_reader("refdata_meta")
    assert "permission denied" in str(refused.value)
    pg_admin("refdata_meta").close()


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO dbo.cost_centre VALUES (999, 'CC999', 'probe', 'P100')",
        "UPDATE dbo.invoice SET invoice_status = 'Posted'",
        "DELETE FROM dbo.budget",
        "CREATE TABLE dbo.probe (x int)",
        "CREATE TABLE dbo.payment (x int)",
    ],
)
def test_us140_fin_reader_cannot_write(loaded, statement):
    with mssql_reader() as con, con.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dbo.invoice")
        assert cur.fetchone()[0] > 0
        with pytest.raises(Exception) as refused:
            cur.execute(statement)
        assert "permission was denied" in str(refused.value).lower() or "denied" in str(refused.value).lower()


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO lager VALUES (99, 'probe', 'P100', 'x')",
        "UPDATE wareneingang SET werk = 'P100'",
        "DELETE FROM lagerbestand",
        "CREATE TABLE probe (x int)",
        "DROP TABLE warenausgang",
    ],
)
def test_us140_wms_reader_cannot_write(loaded, statement):
    con = mysql_reader()
    try:
        with con.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM wareneingang")
            assert cur.fetchone()[0] > 0
            with pytest.raises(Exception) as refused:
                cur.execute(statement)
            assert "denied" in str(refused.value).lower()
    finally:
        con.close()
