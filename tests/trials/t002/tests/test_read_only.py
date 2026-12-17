"""T-002, read-only through Trino: every catalog refuses a write, by either route (NFR-SEC-09, FR-DAT-03).

The accounts are read-only at the source (tests/reference-data/tests/test_read_only_accounts.py); this
proves that the federation layer opens no path around them.
"""

from __future__ import annotations

import pytest

from trial import conformance, trino_client

pytestmark = pytest.mark.stack

WRITES = [
    ("erp", "INSERT INTO erp.purchasing.po_header (po_id) VALUES (-1)"),
    ("erp", "DELETE FROM erp.purchasing.po_header WHERE po_id = -1"),
    ("erp", "CREATE TABLE erp.purchasing.t002_probe (x integer)"),
    ("fin", "DELETE FROM fin.dbo.invoice WHERE invoice_id = -1"),
    ("fin", "CREATE TABLE fin.dbo.t002_probe (x integer)"),
    ("wms", "DELETE FROM wms.wms.wareneingang WHERE we_id = -1"),
    ("wms", "CREATE TABLE wms.wms.t002_probe (x integer)"),
    ("contracts", "INSERT INTO contracts.files.supplier_contracts (contract_id) VALUES ('T002')"),
    ("erp", conformance.pass_through("erp", "DELETE FROM purchasing.po_header WHERE po_id = -1 RETURNING po_id")),
    ("fin", conformance.pass_through("fin", "DELETE FROM dbo.invoice OUTPUT deleted.invoice_id WHERE invoice_id = -1")),
    # With the driver default, MySQL runs a pass-through SELECT once while describing it; a statement that
    # returns no rows has no description, and Trino refuses it before it runs.
    ("wms", conformance.pass_through("wms", "DELETE FROM wms.wareneingang WHERE we_id = -1")),
    ("wms", conformance.pass_through("wms_server_prepare", "DELETE FROM wms.wareneingang WHERE we_id = -1")),
]


@pytest.mark.parametrize(("catalog", "sql"), WRITES, ids=[f"{c}-{i}" for i, (c, _) in enumerate(WRITES)])
def test_t002_a_write_through_trino_is_refused(catalog, sql, stack, recorder):
    """T-002: a write through Trino fails, whatever the statement and the route."""
    run = trino_client.run(sql)
    recorder.add("read_only", {"catalog": catalog, "statement": sql, "error": run.error})
    assert run.error is not None
