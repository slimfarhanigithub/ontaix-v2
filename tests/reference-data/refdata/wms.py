"""The `wms` data source (MySQL 8): warehouses, stock levels, goods receipts and their lines,
outbound deliveries. German column names, as in the warehouse system of a plant."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from decimal import Decimal

from refdata import config
from refdata.erp import ErpWorld
from refdata.model import Column, Table


def build(seed: int, world: ErpWorld) -> list[Table]:
    rng = random.Random(f"{seed}:wms")
    lager = _warehouses()
    artikel = _articles(world)
    bestand = _stock(rng, world)
    eingang, positionen = _receipts(rng, world)
    _leave_uncounted(random.Random(f"{seed}:wms:uncounted"), eingang, positionen)
    ausgang = _outbound(rng, world)
    return [lager, artikel, bestand, eingang, positionen, ausgang]


def _leave_uncounted(rng: random.Random, eingang: Table, positionen: Table) -> None:
    """Lines of the receipts of the last ten days whose delivered quantity is not counted yet: the
    quantity is empty, a missing value. A delivered quantity of zero is a value and stays one."""
    since = config.CUTOFF - timedelta(days=10)
    recent = {r[0] for r in eingang.rows if r[7] >= since}
    rows = []
    for r in positionen.rows:
        if r[1] in recent and rng.random() < 0.05:
            r = (*r[:5], None, Decimal(0).quantize(Decimal("0.001")))
        rows.append(r)
    positionen.rows = rows


def _warehouse_of(plant: str, n: int) -> int:
    return [c for c, *_ in config.PLANTS].index(plant) * 2 + 1 + n


def _warehouses() -> Table:
    t = Table(
        "wms",
        "wms",
        "lager",
        [
            Column("lager_id", "smallint", False),
            Column("lager_bez", "varchar(40)", False),
            Column("werk", "varchar(4)", False),
            Column("lagerort", "varchar(30)", False),
        ],
        ["lager_id"],
    )
    rows = []
    for code, city, _, _ in config.PLANTS:
        rows.append((_warehouse_of(code, 0), f"Rohstofflager {city}", code, city))
        rows.append((_warehouse_of(code, 1), f"Teilelager {city}", code, city))
    t.rows = rows
    return t


def _articles(world: ErpWorld) -> Table:
    t = Table(
        "wms",
        "wms",
        "artikel",
        [
            Column("artikel_nr", "varchar(18)", False),
            Column("bezeichnung", "varchar(60)", False),
            Column("mengeneinheit", "varchar(3)", False),
            Column("warengruppe", "varchar(4)", False),
        ],
        ["artikel_nr"],
    )
    t.rows = [(m.mat_no, m.description, m.uom, m.group) for m in world.materials]
    return t


def _stock(rng: random.Random, world: ErpWorld) -> Table:
    t = Table(
        "wms",
        "wms",
        "lagerbestand",
        [
            Column("lager_id", "smallint", False),
            Column("artikel_nr", "varchar(18)", False),
            Column("menge", "numeric(13,3)", False),
            Column("mindestbestand", "numeric(13,3)"),
            Column("stand_datum", "timestamp", False),
        ],
        ["lager_id", "artikel_nr"],
    )
    stamp = datetime(2026, 11, 25, 5, 0, 0)
    rows = []
    for m in world.materials:
        for plant in m.plants:
            lager = _warehouse_of(plant, 0 if m.group.startswith("RM") else 1)
            safety = None if m.safety_stock is None else Decimal(m.safety_stock)
            quantity = Decimal(max(0, int(rng.lognormvariate(5.5, 1.0)) - (60 if rng.random() < 0.07 else 0)))
            rows.append(
                (
                    lager,
                    m.mat_no,
                    quantity.quantize(Decimal("0.001")),
                    None if safety is None else safety.quantize(Decimal("0.001")),
                    stamp,
                )
            )
    rows.sort(key=lambda r: (r[0], r[1]))
    t.rows = rows
    return t


def _receipts(rng: random.Random, world: ErpWorld):
    eingang = Table(
        "wms",
        "wms",
        "wareneingang",
        [
            Column("we_id", "int", False),
            Column("we_nr", "int", False),
            Column("lieferschein_nr", "varchar(20)"),
            Column("bestellnummer", "varchar(10)", False),
            Column("lieferant_nr", "varchar(10)", False),
            Column("werk", "varchar(4)", False),
            Column("lager_id", "smallint", False),
            Column("eingangsdatum", "timestamp", False),
        ],
        ["we_id"],
    )
    positionen = Table(
        "wms",
        "wms",
        "wareneingang_position",
        [
            Column("we_pos_id", "int", False),
            Column("we_id", "int", False),
            Column("pos_nr", "smallint", False),
            Column("artikel_nr", "varchar(18)", False),
            Column("menge_bestellt", "numeric(13,3)", False),
            Column("menge_geliefert", "numeric(13,3)"),
            Column("menge_abgelehnt", "numeric(13,3)", False),
        ],
        ["we_pos_id"],
    )
    receipts = next(t for t in world.tables if t.name == "goods_receipt")
    deliveries = {d.delivery_id: (o, d) for o in world.orders for d in o.deliveries if d.delivery_id}
    materials = {m.mat_id: m for m in world.materials}
    rows, pos_rows, pid = [], [], 1
    for i, (_, delivery_id, _, plant, _, gr_ts, _) in enumerate(receipts.rows):
        o, d = deliveries[delivery_id]
        we_id = 1 + i
        note = None if rng.random() < 0.012 else f"LS{rng.randint(10**7, 10**8 - 1)}"
        first = materials[o.lines[0][0]]
        lager = _warehouse_of(plant, 0 if first.group.startswith("RM") else 1)
        rows.append(
            (
                we_id,
                600000 + i,
                note,
                str(o.po_id),
                str(o.vendor_id),
                plant,
                lager,
                gr_ts + timedelta(minutes=rng.randint(5, 90)),
            )
        )
        total = sum(q for _, q, _ in o.lines)
        for n, (mat_id, qty, _) in enumerate(o.lines, start=1):
            delivered = Decimal(max(0, round(qty * d.qty / total)))
            rejected = Decimal(0)
            if delivered > 0 and rng.random() < 0.04:
                rejected = Decimal(max(1, int(delivered * Decimal(str(rng.uniform(0.005, 0.1))))))
            pos_rows.append(
                (
                    pid,
                    we_id,
                    n,
                    materials[mat_id].mat_no,
                    Decimal(qty).quantize(Decimal("0.001")),
                    delivered.quantize(Decimal("0.001")),
                    rejected.quantize(Decimal("0.001")),
                )
            )
            pid += 1
    # A key that is not unique: the receipt number range restarted, and some numbers came twice.
    reused = rng.sample(range(len(rows) // 2, len(rows)), config.N_DUPLICATE_RECEIPT_NUMBERS)
    for k, idx in enumerate(sorted(reused)):
        r = rows[idx]
        rows[idx] = (r[0], 600000 + k * 997, *r[2:])
    eingang.rows = rows
    positionen.rows = pos_rows
    return eingang, positionen


def _outbound(rng: random.Random, world: ErpWorld) -> Table:
    t = Table(
        "wms",
        "wms",
        "warenausgang",
        [
            Column("wa_id", "int", False),
            Column("wa_nr", "varchar(14)", False),
            Column("lager_id", "smallint", False),
            Column("artikel_nr", "varchar(18)", False),
            Column("menge", "numeric(13,3)", False),
            Column("empfaenger_kst", "varchar(10)", False),
            Column("ausgangsdatum", "timestamp", False),
        ],
        ["wa_id"],
    )
    start = datetime(2025, 1, 2, 6, 0, 0)
    span = int((config.CUTOFF - start).total_seconds())
    stamps = sorted(rng.randint(0, span - 1) for _ in range(52000))
    rows = []
    for i, s in enumerate(stamps):
        m = rng.choice(world.materials)
        plant = rng.choice(m.plants)
        p = [c for c, *_ in config.PLANTS].index(plant)
        lager = _warehouse_of(plant, 0 if m.group.startswith("RM") else 1)
        rows.append(
            (
                1 + i,
                f"WA{2025 + s // (365 * 86400)}{i + 1:07d}",
                lager,
                m.mat_no,
                Decimal(rng.randint(1, 400)).quantize(Decimal("0.001")),
                f"CC{plant[1:]}{1 + (p + i) % 6}",
                start + timedelta(seconds=s),
            )
        )
    t.rows = rows
    return t
