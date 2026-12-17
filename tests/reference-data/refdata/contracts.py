"""The `contracts` data source: supplier contracts with penalty rates (Parquet) and monthly price
lists (one CSV file per month)."""

from __future__ import annotations

import random
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal

from refdata import config
from refdata.erp import ErpWorld
from refdata.lifecycle import to_date
from refdata.model import Column, Table


def months() -> list[date]:
    result, d = [], date(config.FIRST_DAY.year, config.FIRST_DAY.month, 1)
    while d <= config.CUTOFF.date():
        result.append(d)
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return result


def build(seed: int, world: ErpWorld) -> list[Table]:
    rng = random.Random(f"{seed}:contracts")
    return [_contracts(rng, world), *_price_lists(rng, world)]


def _contracts(rng: random.Random, world: ErpWorld) -> Table:
    t = Table(
        "contracts",
        "contracts",
        "supplier_contracts",
        [
            Column("contract_id", "varchar(12)", False),
            Column("vendor_id", "bigint", False),
            Column("valid_from", "date", False),
            Column("valid_to", "date", False),
            Column("signed_on", "date", False),
            Column("penalty_rate_pct_per_week", "numeric(5,2)", False),
            Column("penalty_cap_pct", "numeric(5,2)", False),
            Column("negotiated_discount_pct", "numeric(5,2)", False),
            Column("currency_code", "char(3)", False),
        ],
        ["contract_id"],
    )
    vendors = sorted((v for v in world.vendors if v.duplicate_of is None and v.active), key=lambda v: v.vendor_id)
    chosen = sorted(rng.sample(vendors, 900), key=lambda v: v.vendor_id)
    rows, n = [], 1
    for v in chosen:
        start = date(2024, 1, 1) + timedelta(days=rng.randint(0, 400))
        for _ in range(rng.choice([1, 1, 2])):
            end = start + timedelta(days=rng.choice([365, 730]) - 1)
            rows.append(
                (
                    f"C{start.year}-{n:05d}",
                    v.vendor_id,
                    start,
                    end,
                    start - timedelta(days=rng.randint(5, 40)),
                    Decimal(rng.choice([50, 100, 150, 200])) / Decimal(100),
                    Decimal(rng.choice([500, 1000])) / Decimal(100),
                    Decimal(rng.randint(0, 120)) / Decimal(10),
                    "EUR",
                )
            )
            n += 1
            start = end + timedelta(days=1)
    t.rows = rows
    return t


def _price_lists(rng: random.Random, world: ErpWorld) -> list[Table]:
    pairs = Counter((o.vendor_id, mat) for o in world.orders for mat, _, _ in o.lines)
    top = sorted(p for p, _ in pairs.most_common(3000))
    materials = {m.mat_id: m for m in world.materials}
    drift = {p: Decimal(str(round(rng.uniform(0.99, 1.05), 3))) for p in top}
    first_month = {}
    for o in world.orders:
        for mat, _, _ in o.lines:
            key = (o.vendor_id, mat)
            if key in drift:
                d = to_date(o.created).replace(day=1)
                first_month[key] = min(first_month.get(key, d), d)
    tables = []
    for m in months():
        t = Table(
            "contracts",
            "contracts",
            f"price_list_{m.year}_{m.month:02d}",
            [
                Column("vendor_id", "bigint", False),
                Column("mat_no", "varchar(18)", False),
                Column("valid_month", "date", False),
                Column("unit_price_eur", "numeric(11,2)", False),
            ],
            ["vendor_id", "mat_no"],
        )
        t.rows = [
            (v, materials[mat].mat_no, m, (materials[mat].std_price * drift[(v, mat)]).quantize(Decimal("0.01")))
            for v, mat in top
            if first_month[(v, mat)] <= m and (v * 31 + mat + m.month) % 41 != 0
        ]
        tables.append(t)
    return tables
