"""The conformance set of trial T-002: one statement per operation and data source, written for each route.

Routes:
- `trino`: the federation dialect, planned by Trino, which pushes down what its connector can.
- `pass_through`: the native statement, sent whole through the catalog's `system.query` table function.
- `direct`: the same native statement run on the source as ontaix_reader without Trino (the reference).

A statement on one data source has all three routes. A statement across data sources has the `trino` route
only; where both sides can be read directly, `reference` joins the direct reads in Python. The figures of
`erp-window` are those of the truth file of the reference data (1-25 Nov 2026: 2,480 deliveries, 74 that
cannot be evaluated, 130 late).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from trial import sources

Operation = str  # filter, aggregation, calculation in aggregate, join, time window, top-n, large scan, cross-source


@dataclass(frozen=True)
class Case:
    id: str
    operation: Operation
    catalogs: tuple[str, ...]
    trino: str
    native: str | None = None
    reference: Callable[[], list[tuple]] | None = None
    expected: tuple | None = None
    tpch: bool = False
    note: str = ""
    variants: dict[str, dict] = field(default_factory=dict)


COLLATE = {"collate": {"{catalog}.enable_string_pushdown_with_collate": True}}


def pass_through(catalog: str, native: str) -> str:
    escaped = native.replace("'", "''")
    return f"SELECT * FROM TABLE({catalog}.system.query(query => '{escaped}'))"


def normalise(rows: list[tuple]) -> list[tuple]:
    """Rows as sorted tuples of text, so that equal values of different driver types compare equal."""
    return sorted(tuple(_text(v) for v in row) for row in rows)


def _text(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, float):
        return format(Decimal(repr(value)).normalize(), "f")
    if isinstance(value, date):
        return value.isoformat()
    return str(value).rstrip()


def _invoices_above_order() -> list[tuple]:
    invoices, _ = sources.direct(
        "fin",
        """SELECT purchase_order_number, amount_net FROM dbo.invoice
           WHERE invoice_date BETWEEN '2026-11-01' AND '2026-11-25'""",
    )
    orders = dict(sources.direct("erp", "SELECT po_id::text, net_val FROM purchasing.po_header")[0])
    matched = [(po, amount) for po, amount in invoices if po in orders]
    above = sum(1 for po, amount in matched if Decimal(amount) * 100 > Decimal(orders[po]) * 102)
    return [(len(matched), above)]


def _receipts_per_plant_with_order() -> list[tuple]:
    receipts, _ = sources.direct(
        "wms",
        """SELECT bestellnummer, werk FROM wareneingang
           WHERE eingangsdatum >= '2026-11-01' AND eingangsdatum < '2026-11-26'""",
    )
    orders = {r[0] for r in sources.direct("erp", "SELECT po_id::text FROM purchasing.po_header")[0]}
    counts = Counter(plant for po, plant in receipts if po in orders)
    return list(counts.items())


CASES: list[Case] = [
    # erp: PostgreSQL
    Case(
        "erp-filter",
        "filter",
        ("erp",),
        "SELECT po_id, vendor_id, net_val FROM erp.purchasing.po_header WHERE plant_id = 'P600' AND status = 'SE'",
        "SELECT po_id, vendor_id, net_val FROM purchasing.po_header WHERE plant_id = 'P600' AND status = 'SE'",
    ),
    Case(
        "erp-agg-text-key",
        "aggregation",
        ("erp",),
        "SELECT plant_id, status, count(*) AS n, sum(net_val) AS v FROM erp.purchasing.po_header "
        "GROUP BY plant_id, status",
        "SELECT plant_id, status, count(*) AS n, CAST(sum(net_val) AS numeric(18,2)) AS v "
        "FROM purchasing.po_header GROUP BY plant_id, status",
        variants=COLLATE,
    ),
    Case(
        "erp-agg-number-key",
        "aggregation",
        ("erp",),
        "SELECT vendor_id, count(*) AS n, sum(net_val) AS v FROM erp.purchasing.po_header GROUP BY vendor_id",
        "SELECT vendor_id, count(*) AS n, CAST(sum(net_val) AS numeric(18,2)) AS v "
        "FROM purchasing.po_header GROUP BY vendor_id",
    ),
    Case(
        "erp-agg-calculation",
        "calculation in aggregate",
        ("erp",),
        "SELECT sum(qty * net_price) AS v FROM erp.purchasing.po_item",
        "SELECT CAST(sum(qty * net_price) AS numeric(30,5)) AS v FROM purchasing.po_item",
    ),
    Case(
        "erp-join",
        "join",
        ("erp",),
        "SELECT d.plant_id, count(*) AS n, count_if(d.received_date <= o.promised_date) AS on_time "
        "FROM erp.logistics.inbound_delivery d JOIN erp.purchasing.po_header o ON o.po_id = d.po_id "
        "WHERE d.received_date IS NOT NULL AND o.promised_date IS NOT NULL GROUP BY d.plant_id",
        "SELECT d.plant_id, count(*) AS n, count(*) FILTER (WHERE d.received_date <= o.promised_date) AS on_time "
        "FROM logistics.inbound_delivery d JOIN purchasing.po_header o ON o.po_id = d.po_id "
        "WHERE d.received_date IS NOT NULL AND o.promised_date IS NOT NULL GROUP BY d.plant_id",
    ),
    Case(
        "erp-join-count",
        "join",
        ("erp",),
        "SELECT count(*) AS n FROM erp.logistics.inbound_delivery d "
        "JOIN erp.purchasing.po_header o ON o.po_id = d.po_id WHERE o.plant_id = 'P600'",
        "SELECT count(*) AS n FROM logistics.inbound_delivery d "
        "JOIN purchasing.po_header o ON o.po_id = d.po_id WHERE o.plant_id = 'P600'",
    ),
    Case(
        "erp-window",
        "time window",
        ("erp",),
        "SELECT count(*) AS deliveries, count_if(o.promised_date IS NULL) AS not_evaluated, "
        "count_if(d.received_date > o.promised_date) AS late FROM erp.logistics.inbound_delivery d "
        "JOIN erp.purchasing.po_header o ON o.po_id = d.po_id "
        "WHERE d.received_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25'",
        "SELECT count(*) AS deliveries, count(*) FILTER (WHERE o.promised_date IS NULL) AS not_evaluated, "
        "count(*) FILTER (WHERE d.received_date > o.promised_date) AS late FROM logistics.inbound_delivery d "
        "JOIN purchasing.po_header o ON o.po_id = d.po_id "
        "WHERE d.received_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25'",
        expected=(2480, 74, 130),
    ),
    Case(
        "erp-top-n",
        "top-n",
        ("erp",),
        "SELECT po_id, net_val FROM erp.purchasing.po_header WHERE plant_id = 'P600' "
        "ORDER BY net_val DESC, po_id LIMIT 10",
        "SELECT po_id, net_val FROM purchasing.po_header WHERE plant_id = 'P600' ORDER BY net_val DESC, po_id LIMIT 10",
    ),
    # fin: SQL Server
    Case(
        "fin-filter",
        "filter",
        ("fin",),
        "SELECT invoice_id, amount_net FROM fin.dbo.invoice WHERE invoice_status = 'Blocked'",
        "SELECT invoice_id, amount_net FROM dbo.invoice WHERE invoice_status = 'Blocked'",
    ),
    Case(
        "fin-filter-number",
        "filter",
        ("fin",),
        "SELECT invoice_id, amount_net FROM fin.dbo.invoice WHERE cost_centre_id = 100",
        "SELECT invoice_id, amount_net FROM dbo.invoice WHERE cost_centre_id = 100",
    ),
    Case(
        "fin-agg-text-key",
        "aggregation",
        ("fin",),
        "SELECT invoice_status, count(*) AS n, sum(amount_net) AS v FROM fin.dbo.invoice GROUP BY invoice_status",
        "SELECT invoice_status, COUNT_BIG(*) AS n, SUM(amount_net) AS v FROM dbo.invoice GROUP BY invoice_status",
    ),
    Case(
        "fin-agg-number-key",
        "aggregation",
        ("fin",),
        "SELECT cost_centre_id, count(*) AS n, sum(amount_net) AS v FROM fin.dbo.invoice GROUP BY cost_centre_id",
        "SELECT cost_centre_id, COUNT_BIG(*) AS n, SUM(amount_net) AS v FROM dbo.invoice GROUP BY cost_centre_id",
    ),
    Case(
        "fin-agg-calculation",
        "calculation in aggregate",
        ("fin",),
        "SELECT sum(amount_net + tax_amount) AS v FROM fin.dbo.invoice",
        "SELECT SUM(amount_net + tax_amount) AS v FROM dbo.invoice",
    ),
    Case(
        "fin-join",
        "join",
        ("fin",),
        "SELECT c.plant_code, count(*) AS n, sum(i.amount_net) AS v FROM fin.dbo.invoice i "
        "JOIN fin.dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id GROUP BY c.plant_code",
        "SELECT c.plant_code, COUNT_BIG(*) AS n, SUM(i.amount_net) AS v FROM dbo.invoice i "
        "JOIN dbo.cost_centre c ON c.cost_centre_id = i.cost_centre_id GROUP BY c.plant_code",
    ),
    Case(
        "fin-window",
        "time window",
        ("fin",),
        "SELECT count(*) AS n, sum(amount_net) AS v FROM fin.dbo.invoice "
        "WHERE invoice_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25'",
        "SELECT COUNT_BIG(*) AS n, SUM(amount_net) AS v FROM dbo.invoice "
        "WHERE invoice_date BETWEEN '2026-11-01' AND '2026-11-25'",
    ),
    Case(
        "fin-top-n",
        "top-n",
        ("fin",),
        "SELECT invoice_id, amount_net FROM fin.dbo.invoice WHERE cost_centre_id = 100 "
        "ORDER BY amount_net DESC, invoice_id LIMIT 10",
        "SELECT TOP 10 invoice_id, amount_net FROM dbo.invoice WHERE cost_centre_id = 100 "
        "ORDER BY amount_net DESC, invoice_id",
    ),
    # wms: MySQL
    Case(
        "wms-filter",
        "filter",
        ("wms",),
        "SELECT we_id, bestellnummer FROM wms.wms.wareneingang WHERE werk = 'P100' AND lieferschein_nr IS NULL",
        "SELECT we_id, bestellnummer FROM wms.wareneingang WHERE werk = 'P100' AND lieferschein_nr IS NULL",
    ),
    Case(
        "wms-filter-number",
        "filter",
        ("wms",),
        "SELECT we_id, bestellnummer FROM wms.wms.wareneingang WHERE lager_id = 3",
        "SELECT we_id, bestellnummer FROM wms.wareneingang WHERE lager_id = 3",
    ),
    Case(
        "wms-agg-text-key",
        "aggregation",
        ("wms",),
        "SELECT werk, count(*) AS n FROM wms.wms.wareneingang GROUP BY werk",
        "SELECT werk, COUNT(*) AS n FROM wms.wareneingang GROUP BY werk",
    ),
    Case(
        "wms-agg-number-key",
        "aggregation",
        ("wms",),
        "SELECT lager_id, count(*) AS n FROM wms.wms.wareneingang GROUP BY lager_id",
        "SELECT lager_id, COUNT(*) AS n FROM wms.wareneingang GROUP BY lager_id",
    ),
    Case(
        "wms-agg-calculation",
        "calculation in aggregate",
        ("wms",),
        "SELECT sum(menge_geliefert - menge_abgelehnt) AS v FROM wms.wms.wareneingang_position",
        "SELECT SUM(menge_geliefert - menge_abgelehnt) AS v FROM wms.wareneingang_position",
    ),
    Case(
        "wms-join",
        "join",
        ("wms",),
        "SELECT w.werk, count(*) AS n, sum(p.menge_geliefert) AS v FROM wms.wms.wareneingang_position p "
        "JOIN wms.wms.wareneingang w ON w.we_id = p.we_id GROUP BY w.werk",
        "SELECT w.werk, COUNT(*) AS n, SUM(p.menge_geliefert) AS v FROM wms.wareneingang_position p "
        "JOIN wms.wareneingang w ON w.we_id = p.we_id GROUP BY w.werk",
    ),
    Case(
        "wms-window",
        "time window",
        ("wms",),
        "SELECT count(*) AS n FROM wms.wms.wareneingang "
        "WHERE eingangsdatum >= TIMESTAMP '2026-11-01 00:00:00' AND eingangsdatum < TIMESTAMP '2026-11-26 00:00:00'",
        "SELECT COUNT(*) AS n FROM wms.wareneingang "
        "WHERE eingangsdatum >= '2026-11-01 00:00:00' AND eingangsdatum < '2026-11-26 00:00:00'",
    ),
    Case(
        "wms-top-n",
        "top-n",
        ("wms",),
        "SELECT we_id, eingangsdatum FROM wms.wms.wareneingang WHERE lager_id = 3 "
        "ORDER BY eingangsdatum DESC, we_id LIMIT 10",
        "SELECT we_id, eingangsdatum FROM wms.wareneingang WHERE lager_id = 3 "
        "ORDER BY eingangsdatum DESC, we_id LIMIT 10",
    ),
    # contracts: Parquet and CSV files through the Hive connector; no pass-through exists for files.
    Case(
        "contracts-filter",
        "filter",
        ("contracts",),
        "SELECT contract_id, valid_from FROM contracts.files.supplier_contracts WHERE vendor_id < 100100",
    ),
    Case(
        "contracts-agg",
        "aggregation",
        ("contracts",),
        "SELECT valid_month, count(*) AS n, sum(unit_price_eur) AS v FROM contracts.files.price_lists "
        "GROUP BY valid_month",
    ),
    Case(
        "contracts-window",
        "time window",
        ("contracts",),
        "SELECT count(*) AS n FROM contracts.files.price_lists WHERE valid_month = DATE '2026-11-01'",
    ),
    # tpch: PostgreSQL, TPC-H scale factor 1 (lineitem: 6,001,215 rows). Internal use only.
    Case(
        "tpch-large-scan",
        "large scan",
        ("tpch",),
        "SELECT l_returnflag, l_linestatus, sum(l_quantity) AS qty, "
        "sum(l_extendedprice * (1 - l_discount)) AS revenue, count(*) AS n FROM tpch.public.lineitem "
        "WHERE l_shipdate <= DATE '1998-09-02' GROUP BY l_returnflag, l_linestatus",
        "SELECT l_returnflag, l_linestatus, CAST(sum(l_quantity) AS numeric(38,2)) AS qty, "
        "CAST(sum(l_extendedprice * (1 - l_discount)) AS numeric(38,4)) AS revenue, count(*) AS n "
        "FROM public.lineitem WHERE l_shipdate <= DATE '1998-09-02' GROUP BY l_returnflag, l_linestatus",
        tpch=True,
    ),
    Case(
        "tpch-agg-number-key",
        "large scan",
        ("tpch",),
        "SELECT l_suppkey, count(*) AS n, sum(l_quantity) AS qty FROM tpch.public.lineitem GROUP BY l_suppkey",
        "SELECT l_suppkey, count(*) AS n, CAST(sum(l_quantity) AS numeric(38,2)) AS qty "
        "FROM public.lineitem GROUP BY l_suppkey",
        tpch=True,
    ),
    # Across data sources: Trino only.
    Case(
        "x-fin-erp-cast-on-erp",
        "cross-source",
        ("fin", "erp"),
        "SELECT count(*) AS matched, count_if(i.amount_net * 100 > o.net_val * 102) AS above "
        "FROM fin.dbo.invoice i JOIN erp.purchasing.po_header o ON CAST(o.po_id AS varchar) = i.purchase_order_number "
        "WHERE i.invoice_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25'",
        reference=_invoices_above_order,
        note="the join key is cast on the erp side: no dynamic filter can reach erp",
    ),
    Case(
        "x-fin-erp-cast-on-fin",
        "cross-source",
        ("fin", "erp"),
        "SELECT count(*) AS matched, count_if(i.amount_net * 100 > o.net_val * 102) AS above "
        "FROM fin.dbo.invoice i "
        "JOIN erp.purchasing.po_header o ON o.po_id = try_cast(i.purchase_order_number AS bigint) "
        "WHERE i.invoice_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-25'",
        reference=_invoices_above_order,
        note="the join key is cast on the fin side: Trino can send the keys it found to erp (dynamic filter)",
    ),
    Case(
        "x-wms-erp",
        "cross-source",
        ("wms", "erp"),
        "SELECT w.werk, count(*) AS n FROM wms.wms.wareneingang w "
        "JOIN erp.purchasing.po_header o ON o.po_id = CAST(w.bestellnummer AS bigint) "
        "WHERE w.eingangsdatum >= TIMESTAMP '2026-11-01 00:00:00' "
        "AND w.eingangsdatum < TIMESTAMP '2026-11-26 00:00:00' "
        "GROUP BY w.werk",
        reference=_receipts_per_plant_with_order,
    ),
    Case(
        "x-contracts-erp",
        "cross-source",
        ("contracts", "erp"),
        "SELECT count(*) AS lines, count_if(i.net_price * 100 > p.unit_price_eur * 102) AS above_contract "
        "FROM erp.purchasing.po_item i JOIN erp.purchasing.po_header o ON o.po_id = i.po_id "
        "JOIN erp.masterdata.material m ON m.mat_id = i.mat_id "
        "JOIN contracts.files.price_lists p ON p.vendor_id = o.vendor_id AND p.mat_no = m.mat_no "
        "AND p.valid_month = DATE '2026-11-01' "
        "WHERE o.crt_ts >= TIMESTAMP '2026-11-01 00:00:00' AND o.crt_ts < TIMESTAMP '2026-12-01 00:00:00'",
        note="no independent reference: the files are read by Trino only in this trial",
    ),
]


def case(case_id: str) -> Case:
    return next(c for c in CASES if c.id == case_id)
