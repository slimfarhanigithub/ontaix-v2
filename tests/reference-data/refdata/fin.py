"""The `fin` data source (SQL Server 2022): suppliers, invoices and lines, credit notes, cost centres,
budgets. Readable names. There is no payment table: payments are a planted gap."""

from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import Decimal

from refdata import config
from refdata.erp import ErpWorld
from refdata.lifecycle import CUT, DAY, to_date
from refdata.model import Column, Table

N_CREDIT_NOTES_OF_DELETED_INVOICES = 24
TAX_RATE = {"CZ": "0.21", "DE": "0.19", "FR": "0.20", "PL": "0.23", "NL": "0.21", "PT": "0.23"}


def build(seed: int, world: ErpWorld) -> list[Table]:
    rng = random.Random(f"{seed}:fin")
    suppliers = _suppliers(world)
    centres = _cost_centres()
    budgets = _budgets(rng, centres)
    invoices, lines, credits = _invoices(rng, world, centres)
    return [suppliers, centres, budgets, invoices, lines, credits]


def _suppliers(world: ErpWorld) -> Table:
    t = Table(
        "fin",
        "dbo",
        "supplier_account",
        [
            Column("supplier_account_id", "int", False),
            Column("erp_vendor_number", "varchar(10)", False),
            Column("supplier_name", "varchar(80)", False),
            Column("country_code", "char(2)", False),
            Column("payment_terms_days", "int", False),
            Column("created_on", "date", False),
        ],
        ["supplier_account_id"],
    )
    t.rows = [
        (7000001 + i, str(v.vendor_id), v.name, v.country, int(v.pay_terms[1:]), v.created)
        for i, v in enumerate(world.vendors)
    ]
    return t


def _cost_centres() -> Table:
    t = Table(
        "fin",
        "dbo",
        "cost_centre",
        [
            Column("cost_centre_id", "int", False),
            Column("cost_centre_code", "varchar(10)", False),
            Column("cost_centre_name", "varchar(60)", False),
            Column("plant_code", "varchar(4)", False),
        ],
        ["cost_centre_id"],
    )
    kinds = ["Production", "Maintenance", "Logistics", "Quality", "Packaging", "Administration"]
    rows = []
    for p, (code, city, _, _) in enumerate(config.PLANTS):
        for k, kind in enumerate(kinds):
            rows.append((100 + p * 10 + k, f"CC{code[1:]}{k + 1}", f"{kind} {city}", code))
    t.rows = rows
    return t


def _budgets(rng: random.Random, centres: Table) -> Table:
    t = Table(
        "fin",
        "dbo",
        "budget",
        [
            Column("budget_id", "int", False),
            Column("cost_centre_id", "int", False),
            Column("budget_month", "date", False),
            Column("amount_eur", "numeric(14,2)", False),
        ],
        ["budget_id"],
    )
    rows, bid = [], 1
    for cc in centres.rows:
        base = Decimal(rng.randint(150, 2400) * 1000)
        for year in (2025, 2026):
            for month in range(1, 13):
                rows.append((bid, cc[0], date(year, month, 1), base + Decimal(rng.randint(-40, 40) * 1000)))
                bid += 1
    t.rows = rows
    return t


def _centre_for(plant: str, group: str) -> int:
    p = [c for c, *_ in config.PLANTS].index(plant)
    kind = {"RM": 0, "CP": 0, "MR": 1, "PK": 4}[group[:2]]
    return 100 + p * 10 + kind


def _invoices(rng: random.Random, world: ErpWorld, centres: Table):
    invoice = Table(
        "fin",
        "dbo",
        "invoice",
        [
            Column("invoice_id", "int", False),
            Column("invoice_number", "varchar(20)", False),
            Column("supplier_account_id", "int", False),
            Column("purchase_order_number", "varchar(10)"),
            Column("cost_centre_id", "int", False),
            Column("invoice_date", "date", False),
            Column("due_date", "date", False),
            Column("amount_net", "numeric(14,2)", False),
            Column("tax_amount", "numeric(14,2)", False),
            Column("currency_code", "char(3)", False),
            Column("invoice_status", "varchar(10)", False),
        ],
        ["invoice_id"],
    )
    line = Table(
        "fin",
        "dbo",
        "invoice_line",
        [
            Column("invoice_line_id", "int", False),
            Column("invoice_id", "int", False),
            Column("line_number", "int", False),
            Column("material_number", "varchar(18)"),
            Column("quantity", "numeric(13,3)", False),
            Column("unit_price", "numeric(11,2)", False),
            Column("line_amount", "numeric(14,2)", False),
        ],
        ["invoice_line_id"],
    )
    credit = Table(
        "fin",
        "dbo",
        "credit_note",
        [
            Column("credit_note_id", "int", False),
            Column("invoice_id", "int", False),
            Column("credit_note_date", "date", False),
            Column("amount_net", "numeric(14,2)", False),
            Column("reason_code", "varchar(12)", False),
        ],
        ["credit_note_id"],
    )

    account = {v.vendor_id: 7000001 + i for i, v in enumerate(world.vendors)}
    terms = {v.vendor_id: int(v.pay_terms[1:]) for v in world.vendors}
    plant_country = {c: k for c, _, k, _ in config.PLANTS}
    materials = {m.mat_id: m for m in world.materials}
    drafts = []
    for o in world.orders:
        if not o.deliveries or max(d.recv for d in o.deliveries) > CUT:
            continue
        if o.rc > CUT:
            continue
        if o.cl <= CUT:
            when = o.rc + int((o.cl - o.rc) * rng.uniform(0.1, 0.9))
        else:
            when = o.rc + int(rng.uniform(0, 6) * DAY)
            if when > CUT:
                continue
        factor = Decimal(1)
        if rng.random() < 0.03:
            factor = Decimal(str(round(rng.uniform(1.025, 1.08), 3)))
        elif rng.random() < 0.05:
            factor = Decimal(str(round(rng.uniform(0.995, 1.015), 3)))
        lines = [(materials[mat].mat_no, Decimal(q), (p * factor).quantize(Decimal("0.01"))) for mat, q, p in o.lines]
        group = materials[o.lines[0][0]].group
        drafts.append(
            (
                to_date(when),
                o.vendor_id,
                str(o.po_id),
                _centre_for(o.plant, group),
                lines,
                plant_country[o.plant],
                factor,
            )
        )
    # Invoices of services, booked without a purchase order.
    for _ in range(640):
        vendor = rng.choice(world.vendors)
        plant = rng.choice(config.PLANTS)[0]
        day = config.FIRST_DAY + timedelta(days=rng.randint(10, (config.CUTOFF.date() - config.FIRST_DAY).days - 1))
        amount = Decimal(rng.randint(200, 18000))
        drafts.append(
            (
                day,
                vendor.vendor_id,
                None,
                _centre_for(plant, "MR01"),
                [(None, Decimal(1), amount)],
                plant_country[plant],
                Decimal(1),
            )
        )
    drafts.sort(key=lambda d: (d[0], d[2] or "", d[1]))

    rows, line_rows, lid = [], [], 1
    for i, (day, vendor_id, po, centre, lines, ctry, factor) in enumerate(drafts):
        inv_id = 300001 + i
        net = sum((q * p for _, q, p in lines), Decimal(0)).quantize(Decimal("0.01"))
        tax = (net * Decimal(TAX_RATE[ctry])).quantize(Decimal("0.01"))
        status = "Blocked" if factor > Decimal("1.02") else "Posted"
        rows.append(
            (
                inv_id,
                f"INV{day.year}-{inv_id:07d}",
                account[vendor_id],
                po,
                centre,
                day,
                day + timedelta(days=terms[vendor_id]),
                net,
                tax,
                "EUR",
                status,
            )
        )
        for n, (mat_no, q, p) in enumerate(lines, start=1):
            amount = (q * p).quantize(Decimal("0.01"))
            line_rows.append((lid, inv_id, n, mat_no, q.quantize(Decimal("0.001")), p, amount))
            lid += 1

    # Orphan invoice lines: invoices deleted in a clean-up whose lines stayed behind.
    by_invoice: dict[int, int] = {}
    for r in line_rows:
        by_invoice[r[1]] = by_invoice.get(r[1], 0) + 1
    old_ids = sorted(r[0] for r in rows if r[5] < date(2025, 9, 1) and r[3] is not None)
    rng.shuffle(old_ids)
    deleted, total = [], 0
    for inv_id in old_ids:
        n = by_invoice[inv_id]
        if total + n <= config.N_ORPHAN_INVOICE_LINES:
            deleted.append(inv_id)
            total += n
        if total == config.N_ORPHAN_INVOICE_LINES:
            break
    if total != config.N_ORPHAN_INVOICE_LINES:
        raise RuntimeError("could not plant the orphan invoice lines")
    gone = set(deleted)
    invoice.rows = [r for r in rows if r[0] not in gone]
    line.rows = line_rows

    credit_rows = []
    candidates = [r for r in invoice.rows if r[3] is not None]
    for n, r in enumerate(sorted(rng.sample(candidates, 1850), key=lambda r: r[0])):
        day = r[5] + timedelta(days=rng.randint(3, 40))
        if day > config.CUTOFF.date():
            day = config.CUTOFF.date() - timedelta(days=1)
        share = Decimal(str(round(rng.uniform(0.01, 0.3), 3)))
        credit_rows.append(
            (
                900001 + n,
                r[0],
                day,
                (r[7] * share).quantize(Decimal("0.01")),
                rng.choice(["PRICE", "QUANTITY", "QUALITY", "RETURN"]),
            )
        )
    # Credit notes of the deleted invoices: they keep their amount and their date, and no longer reach a
    # cost centre, so they have no plant.
    extra = random.Random(rng.getrandbits(64))
    deleted_rows = sorted((r for r in rows if r[0] in gone), key=lambda r: r[0])
    for k, r in enumerate(extra.sample(deleted_rows, N_CREDIT_NOTES_OF_DELETED_INVOICES)):
        share = Decimal(str(round(extra.uniform(0.01, 0.3), 3)))
        credit_rows.append(
            (
                900001 + len(candidates) + k,
                r[0],
                r[5] + timedelta(days=extra.randint(3, 40)),
                (r[7] * share).quantize(Decimal("0.01")),
                extra.choice(["PRICE", "QUANTITY", "QUALITY", "RETURN"]),
            )
        )
    credit.rows = sorted(credit_rows, key=lambda c: c[0])
    return invoice, line, credit
