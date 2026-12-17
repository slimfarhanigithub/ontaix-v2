"""The `erp` data source (PostgreSQL 16): master data, purchase orders, confirmations, deliveries."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from refdata import config, lifecycle, names
from refdata.lifecycle import CUT, DAY, Order, to_date, to_datetime
from refdata.model import Column, Table


@dataclass
class Vendor:
    vendor_id: int
    name: str
    country: str
    vat_no: str
    pay_terms: str
    active: bool
    blocked: bool
    cert_expiry: date | None
    created: date
    weight: float
    duplicate_of: int | None = None


@dataclass
class Material:
    mat_id: int
    mat_no: str
    description: str
    group: str
    uom: str
    std_price: Decimal
    plants: list[str]
    safety_stock: int | None


@dataclass
class ErpWorld:
    vendors: list[Vendor]
    materials: list[Material]
    groups: list[tuple[str, str, str]]  # code, name, plant
    buyers: list[tuple[str, str, str, date, date | None]]  # usr_id, name, group, valid from, valid to
    orders: list[Order]
    tables: list[Table] = field(default_factory=list)


def build(seed: int) -> ErpWorld:
    rng = random.Random(f"{seed}:erp:master")
    vendors = _vendors(rng)
    materials = _materials(random.Random(f"{seed}:erp:material"))
    groups, buyers = _groups_and_buyers(random.Random(f"{seed}:erp:groups"))
    orders = _orders(random.Random(f"{seed}:erp:orders"), vendors, materials, groups, buyers)
    plant = random.Random(f"{seed}:erp:plant")
    lifecycle.plant_order_states(plant, orders)
    lifecycle.plant_rework_and_skips(plant, orders)
    lifecycle.plant_delivery_states(plant, orders)
    lifecycle.plant_arrived_total(plant, orders)
    lifecycle.plant_confirmations(plant, orders)
    lifecycle.plant_november_volume(plant, orders)
    lifecycle.plant_missing_promised(plant, orders)
    lifecycle.plant_lateness(plant, orders, config.NOV_FROM, config.NOV_TO, config.NOV_LATE)
    oct_target = lifecycle.october_late_target(orders)
    lifecycle.plant_lateness(plant, orders, config.OCT_FROM, config.OCT_TO, oct_target)
    _plant_second_approvals(random.Random(f"{seed}:erp:approval2"), orders)
    _plant_blocked_suppliers(random.Random(f"{seed}:erp:blocked"), vendors, orders)
    _number_deliveries(orders)
    _self_check(orders)
    world = ErpWorld(vendors, materials, groups, buyers, orders)
    world.tables = _tables(random.Random(f"{seed}:erp:tables"), world)
    return world


def _vendors(rng: random.Random) -> list[Vendor]:
    groups_of_three = 3
    groups_of_two = config.N_DUPLICATE_VENDOR_GROUPS - groups_of_three
    extra = groups_of_two + 2 * groups_of_three
    base_count = config.N_VENDORS - extra
    vendors: list[Vendor] = []
    seen: set[str] = set()
    for i in range(base_count):
        vendor_id = 100001 + i
        country = rng.choice(names.SUPPLIER_COUNTRIES)
        name = names.company_name(rng, country)
        while name in seen:
            name = names.company_name(rng, country)
        seen.add(name)
        pay_terms = rng.choice(["Z014", "Z030", "Z030", "Z045", "Z060"])
        if vendor_id == 100214:
            country, pay_terms = "DE", "Z030"
            name = names.company_name(rng, "DE")
        vendors.append(
            Vendor(
                vendor_id=vendor_id,
                name=name,
                country=country,
                vat_no=f"{country}{rng.randint(100000000, 999999999)}",
                pay_terms=pay_terms,
                active=rng.random() > 0.06 or vendor_id == 100214,
                blocked=False,
                cert_expiry=(None if rng.random() < 0.08 else date(2026, 1, 1) + timedelta(days=rng.randint(0, 900))),
                created=date(2012, 1, 1) + timedelta(days=rng.randint(0, 4700)),
                weight=14.0 if vendor_id == 100214 else rng.lognormvariate(0.0, 1.0),
            )
        )
    originals = rng.sample([v for v in vendors if v.vendor_id != 100214], config.N_DUPLICATE_VENDOR_GROUPS)
    next_id = 100001 + base_count
    for index, original in enumerate(originals):
        copies = 2 if index < groups_of_three else 1
        for copy in range(copies):
            vendors.append(
                Vendor(
                    vendor_id=next_id,
                    name=names.name_variant(original.name, (index + copy) % 4),
                    country=original.country,
                    vat_no=original.vat_no,
                    pay_terms=original.pay_terms,
                    active=True,
                    blocked=False,
                    cert_expiry=original.cert_expiry,
                    created=date(2023, 1, 1) + timedelta(days=rng.randint(0, 600)),
                    weight=original.weight * 0.3,
                    duplicate_of=original.vendor_id,
                )
            )
            next_id += 1
    return vendors


def _materials(rng: random.Random) -> list[Material]:
    plants = [p[0] for p in config.PLANTS]
    materials = []
    for i in range(config.N_MATERIALS):
        group, _ = rng.choice(names.MATERIAL_GROUPS)
        uom = {"RM01": "KG", "RM02": "M", "RM03": "KG", "PK01": "PC"}.get(group, "PC")
        price = Decimal(str(round(rng.lognormvariate(2.6, 1.1), 2))).quantize(Decimal("0.01"))
        if price < Decimal("0.05"):
            price = Decimal("0.05")
        materials.append(
            Material(
                mat_id=2000001 + i,
                mat_no=f"{10000000 + i * 7 + rng.randint(0, 6):08d}",
                description=names.material_description(rng, group),
                group=group,
                uom=uom,
                std_price=price,
                plants=sorted(rng.sample(plants, rng.choice([1, 1, 2, 3]))),
                safety_stock=None if rng.random() < 0.04 else rng.choice([0, 10, 25, 50, 100, 200, 500]),
            )
        )
    return materials


def _groups_and_buyers(rng: random.Random):
    plants = [p for p in config.PLANTS]
    groups = []
    topics = ["Metals", "Plastics", "Electrical", "Indirect", "Packaging", "Maintenance"]
    for i in range(config.N_PURCHASING_GROUPS):
        code, city = plants[i // 4][0], plants[i // 4][1]
        groups.append((f"G{i + 1:02d}", f"{topics[i % 4 if i < 20 else 4 + i % 2]} {city}", code))
    buyers = []
    for i in range(41):
        group = groups[i % len(groups)][0]
        valid_to = date(2025, 6, 30) + timedelta(days=rng.randint(0, 300)) if i >= 36 else None
        buyers.append((f"U{1001 + i}", names.person_name(rng), group, date(2019, 1, 1), valid_to))
    return groups, buyers


def _orders(rng, vendors, materials, groups, buyers) -> list[Order]:
    days = lifecycle.working_days(config.FIRST_DAY, config.CUTOFF.date() - timedelta(days=1))
    counts = lifecycle.daily_counts(days, config.N_ORDERS)
    plants = [p[0] for p in config.PLANTS]
    plant_weights = [config.PLANT_WEIGHTS[p] for p in plants]
    by_plant = {p: [m for m in materials if p in m.plants] for p in plants}
    groups_by_plant = {p: [g[0] for g in groups if g[2] == p] for p in plants}
    buyers_by_group = {}
    for usr_id, _, group, _, valid_to in buyers:
        if valid_to is None:
            buyers_by_group.setdefault(group, []).append(usr_id)
    active_vendors = [v for v in vendors if v.active]
    vendor_weights = [v.weight for v in active_vendors]
    orders = []
    stamps = []
    for day, n in zip(days, counts, strict=True):
        start = lifecycle.day_start(day)
        stamps.extend(sorted(start + int(rng.uniform(7.0, 17.5) * 3600) for _ in range(n)))
    for i, created in enumerate(stamps):
        o = Order()
        o.po_id = 4500000001 + i
        o.created = created
        o.plant = rng.choices(plants, weights=plant_weights)[0]
        o.pgrp = rng.choice(groups_by_plant[o.plant])
        o.buyer = rng.choice(buyers_by_group.get(o.pgrp) or ["U1001"])
        o.vendor_id = rng.choices(active_vendors, weights=vendor_weights)[0].vendor_id
        n_lines = rng.choices([1, 2, 3, 4, 5, 6], weights=[30, 25, 18, 12, 9, 6])[0]
        lines = []
        for _ in range(n_lines):
            m = rng.choice(by_plant[o.plant])
            qty = max(5, int(rng.lognormvariate(4.6, 0.9)))
            price = (m.std_price * Decimal(str(round(rng.uniform(0.92, 1.08), 4)))).quantize(Decimal("0.01"))
            lines.append((m.mat_id, qty, price))
        o.lines = lines
        o.value = sum(Decimal(q) * p for _, q, p in lines).quantize(Decimal("0.01"))
        first_group = materials[lines[0][0] - 2000001].group
        low, high = {"RM": (20, 40), "CP": (12, 30), "PK": (8, 20), "MR": (10, 25)}[first_group[:2]]
        o.lead_days = rng.randint(low, high)
        lifecycle.build_timeline(
            rng, o, confirmed=rng.random() < 0.944, skip=rng.random() < 0.012, rework=rng.random() < 0.022
        )
        orders.append(o)
    return orders


def _plant_second_approvals(rng: random.Random, orders: list[Order]) -> None:
    """Orders above the limit need a second approval. In two purchasing groups it often arrives
    after the order was sent: the second real pattern of proof P6."""
    limit = Decimal(str(config.SECOND_APPROVAL_LIMIT_EUR))
    for o in orders:
        o.appr2 = None
        if o.value <= limit or o.approved is None:
            continue
        late_share = 0.45 if o.pgrp in ("G05", "G14") else 0.02
        if rng.random() < late_share:
            o.appr2 = o.sent + int(rng.uniform(0.1, 2.0) * DAY)
        else:
            o.appr2 = o.approved + max(60, int((o.sent - o.approved) * rng.uniform(0.1, 0.9)))


def _plant_blocked_suppliers(rng: random.Random, vendors: list[Vendor], orders: list[Order]) -> None:
    """Some suppliers are blocked; exactly N open orders are placed with a blocked supplier."""
    open_states = {"CR", "AP", "SE", "CF"}
    open_count: dict[int, int] = {}
    for o in orders:
        if o.state_at(CUT) in open_states:
            open_count[o.vendor_id] = open_count.get(o.vendor_id, 0) + 1
    without_open = sorted(v.vendor_id for v in vendors if v.vendor_id not in open_count and v.vendor_id != 100214)
    blocked = set(rng.sample(without_open, 21))
    remaining = config.N_BLOCKED_SUPPLIERS_WITH_OPEN_ORDERS
    small = sorted((vid for vid, n in open_count.items() if n <= 3 and vid != 100214), key=lambda v: v)
    rng.shuffle(small)
    for vid in small:
        if open_count[vid] <= remaining:
            blocked.add(vid)
            remaining -= open_count[vid]
        if remaining == 0:
            break
    if remaining:
        raise RuntimeError("could not plant the open orders of blocked suppliers")
    for v in vendors:
        v.blocked = v.vendor_id in blocked


def _number_deliveries(orders: list[Order]) -> None:
    every = [(d.ann, o.po_id, i, d) for o in orders for i, d in enumerate(o.deliveries) if d.ann <= CUT]
    every.sort(key=lambda x: (x[0], x[1], x[2]))
    for n, (_, _, _, d) in enumerate(every):
        d.delivery_id = 80000001 + n


def _self_check(orders: list[Order]) -> None:
    counts = lifecycle.state_counts(orders)
    if counts != config.PO_STATE_TARGETS:
        raise RuntimeError(f"order states {counts} differ from the planted counts")
    states: dict[str, int] = {}
    for o in orders:
        for d in o.deliveries:
            s = d.state_at(CUT)
            if s:
                states[s] = states.get(s, 0) + 1
    if states != config.DELIVERY_STATE_TARGETS:
        raise RuntimeError(f"delivery states {states} differ from the planted counts")
    for o in orders:
        ev = o.events()
        if [t for t, _ in ev] != sorted(t for t, _ in ev):
            raise RuntimeError(f"order {o.po_id} has events out of order")
        for d in o.deliveries:
            if not (o.cf <= d.ann < d.ship < d.recv):
                raise RuntimeError(f"order {o.po_id} has a delivery out of order")


def _tables(rng: random.Random, world: ErpWorld) -> list[Table]:
    from refdata import filler

    tables = [
        _plant_table(),
        _vendor_table(world.vendors),
        _vendor_contact_table(random.Random(rng.random()), world.vendors),
        _material_table(world.materials),
        _price_history_table(random.Random(rng.random()), world.materials),
        _group_table(world.groups),
        _buyer_table(world.buyers),
    ]
    tables += _order_tables(world.orders)
    tables += filler.tables(random.Random(rng.random()), "erp", tables)
    return tables


def _plant_table() -> Table:
    t = Table(
        "erp",
        "masterdata",
        "plant",
        [
            Column("plant_id", "varchar(4)", False),
            Column("plnt_nm", "varchar(30)", False),
            Column("ctry_cd", "char(2)", False),
            Column("city_nm", "varchar(30)", False),
            Column("tz_cd", "varchar(20)", False),
            Column("crt_dt", "date", False),
        ],
        ["plant_id"],
    )
    tz = {
        "CZ": "Europe/Prague",
        "DE": "Europe/Berlin",
        "FR": "Europe/Paris",
        "PL": "Europe/Warsaw",
        "NL": "Europe/Amsterdam",
        "PT": "Europe/Lisbon",
    }
    t.rows = [(c, n, k, city, tz[k], date(2011, 4, 1)) for c, n, k, city in config.PLANTS]
    return t


def _vendor_table(vendors: list[Vendor]) -> Table:
    t = Table(
        "erp",
        "masterdata",
        "vendor",
        [
            Column("vendor_id", "bigint", False),
            Column("vnd_nm", "varchar(80)", False),
            Column("ctry_cd", "char(2)", False),
            Column("vat_no", "varchar(20)"),
            Column("pay_terms_cd", "varchar(4)"),
            Column("act_flg", "char(1)", False),
            Column("blk_flg", "char(1)"),
            Column("cert_exp_dt", "date"),
            Column("crt_dt", "date", False),
            Column("chg_ts", "timestamp", False),
        ],
        ["vendor_id"],
    )
    t.rows = [
        (
            v.vendor_id,
            v.name,
            v.country,
            v.vat_no,
            v.pay_terms,
            "Y" if v.active else "N",
            "X" if v.blocked else None,
            v.cert_expiry,
            v.created,
            to_datetime(min(lifecycle.day_start(v.created) + 36000 + (v.vendor_id % 997) * DAY, CUT - 30 * DAY)),
        )
        for v in vendors
    ]
    return t


def _vendor_contact_table(rng: random.Random, vendors: list[Vendor]) -> Table:
    t = Table(
        "erp",
        "masterdata",
        "vendor_contact",
        [
            Column("cntct_id", "bigint", False),
            Column("vendor_id", "bigint", False),
            Column("cntct_nm", "varchar(60)", False),
            Column("role_cd", "varchar(4)", False),
            Column("email_addr", "varchar(120)"),
            Column("phone_no", "varchar(30)"),
        ],
        ["cntct_id"],
    )
    rows, cid = [], 1
    for v in vendors:
        for role in ["SALE", "LOGI"][: rng.choice([1, 1, 2])]:
            person = names.person_name(rng)
            domain = v.name.split()[0].lower().replace(".", "")
            email = f"{person.lower().replace(' ', '.')}@{domain}.example"
            phone = f"+{rng.choice(['420', '49', '33', '48', '31', '351'])} 555 {rng.randint(100000, 999999)}"
            rows.append((cid, v.vendor_id, person, role, email if rng.random() > 0.03 else None, phone))
            cid += 1
    t.rows = rows
    return t


def _material_table(materials: list[Material]) -> Table:
    t = Table(
        "erp",
        "masterdata",
        "material",
        [
            Column("mat_id", "bigint", False),
            Column("mat_no", "varchar(18)", False),
            Column("mat_desc", "varchar(60)", False),
            Column("mat_grp", "varchar(4)", False),
            Column("base_uom", "varchar(3)", False),
            Column("std_price", "numeric(12,2)", False),
            Column("crt_dt", "date", False),
        ],
        ["mat_id"],
    )
    t.rows = [
        (
            m.mat_id,
            m.mat_no,
            m.description,
            m.group,
            m.uom,
            m.std_price,
            date(2014, 1, 1) + timedelta(days=(m.mat_id * 37) % 3600),
        )
        for m in materials
    ]
    return t


def _price_history_table(rng: random.Random, materials: list[Material]) -> Table:
    """A stale table: nothing in it has changed for years."""
    t = Table(
        "erp",
        "masterdata",
        "mat_price_hist",
        [
            Column("mat_id", "bigint", False),
            Column("valid_fr", "date", False),
            Column("std_price", "numeric(12,2)", False),
            Column("chg_ts", "timestamp", False),
        ],
        ["mat_id", "valid_fr"],
    )
    rows = []
    for m in materials:
        start = date(2021, 1, 1) + timedelta(days=rng.randint(0, 600))
        for k in range(rng.choice([1, 1, 2])):
            valid = min(start + timedelta(days=300 * k), date(2024, 6, 28))
            ts = to_datetime(lifecycle.day_start(valid) + rng.randint(25000, 60000))
            rows.append((m.mat_id, valid, (m.std_price * Decimal("0.95")).quantize(Decimal("0.01")), ts))
    rows = list({(r[0], r[1]): r for r in rows}.values())
    rows.sort(key=lambda r: (r[0], r[1]))
    t.rows = rows
    return t


def _group_table(groups) -> Table:
    t = Table(
        "erp",
        "masterdata",
        "purchasing_group",
        [
            Column("pgrp_cd", "varchar(3)", False),
            Column("pgrp_nm", "varchar(40)", False),
            Column("plant_id", "varchar(4)", False),
        ],
        ["pgrp_cd"],
    )
    t.rows = list(groups)
    return t


def _buyer_table(buyers) -> Table:
    t = Table(
        "erp",
        "masterdata",
        "usr_buyer",
        [
            Column("usr_id", "varchar(8)", False),
            Column("usr_nm", "varchar(60)", False),
            Column("pgrp_cd", "varchar(3)", False),
            Column("valid_fr", "date", False),
            Column("valid_to", "date"),
        ],
        ["usr_id"],
    )
    t.rows = list(buyers)
    return t


def _order_tables(orders: list[Order]) -> list[Table]:
    header = Table(
        "erp",
        "purchasing",
        "po_header",
        [
            Column("po_id", "bigint", False),
            Column("vendor_id", "bigint", False),
            Column("plant_id", "varchar(4)", False),
            Column("pgrp_cd", "varchar(3)", False),
            Column("crt_usr", "varchar(8)", False),
            Column("crt_ts", "timestamp", False),
            Column("status", "char(2)", False),
            Column("promised_date", "date"),
            Column("doc_curr", "char(3)", False),
            Column("net_val", "numeric(14,2)", False),
            Column("chg_ts", "timestamp", False),
        ],
        ["po_id"],
    )
    item = Table(
        "erp",
        "purchasing",
        "po_item",
        [
            Column("po_id", "bigint", False),
            Column("item_no", "smallint", False),
            Column("mat_id", "bigint", False),
            Column("qty", "numeric(13,3)", False),
            Column("net_price", "numeric(11,2)", False),
            Column("net_val", "numeric(13,2)", False),
        ],
        ["po_id", "item_no"],
    )
    hist = Table(
        "erp",
        "purchasing",
        "po_status_hist",
        [
            Column("hist_id", "bigint", False),
            Column("po_id", "bigint", False),
            Column("old_st", "char(2)"),
            Column("new_st", "char(2)", False),
            Column("chg_ts", "timestamp", False),
            Column("chg_usr", "varchar(8)", False),
        ],
        ["hist_id"],
    )
    conf = Table(
        "erp",
        "purchasing",
        "po_confirmation",
        [
            Column("conf_id", "bigint", False),
            Column("po_id", "bigint", False),
            Column("conf_ts", "timestamp", False),
            Column("conf_dlv_dt", "date"),
            Column("chnl_cd", "varchar(4)", False),
        ],
        ["conf_id"],
    )
    appr = Table(
        "erp",
        "purchasing",
        "po_approval",
        [
            Column("appr_id", "bigint", False),
            Column("po_id", "bigint", False),
            Column("appr_lvl", "smallint", False),
            Column("appr_ts", "timestamp", False),
            Column("appr_usr", "varchar(8)", False),
        ],
        ["appr_id"],
    )
    delivery = Table(
        "erp",
        "logistics",
        "inbound_delivery",
        [
            Column("delivery_id", "bigint", False),
            Column("po_id", "bigint", False),
            Column("plant_id", "varchar(4)", False),
            Column("status", "char(2)", False),
            Column("anncd_ts", "timestamp", False),
            Column("shipped_ts", "timestamp"),
            Column("received_date", "date"),
            Column("quantity", "numeric(13,3)", False),
        ],
        ["delivery_id"],
    )
    receipt = Table(
        "erp",
        "logistics",
        "goods_receipt",
        [
            Column("gr_id", "bigint", False),
            Column("delivery_id", "bigint", False),
            Column("po_ref", "varchar(10)", False),
            Column("plant_id", "varchar(4)", False),
            Column("mvt_type", "char(3)", False),
            Column("gr_ts", "timestamp", False),
            Column("qty", "numeric(13,3)", False),
        ],
        ["gr_id"],
    )

    events = []
    conf_rows, appr_rows, del_rows = [], [], []
    for o in orders:
        state = o.state_at(CUT)
        ev = [e for e in o.events() if e[0] <= CUT]
        last_change = ev[-1][0]
        header.rows.append(
            (
                o.po_id,
                o.vendor_id,
                o.plant,
                o.pgrp,
                o.buyer,
                to_datetime(o.created),
                state,
                o.promised,
                "EUR",
                o.value,
                to_datetime(last_change),
            )
        )
        for n, (mat_id, qty, price) in enumerate(o.lines, start=1):
            item.rows.append(
                (
                    o.po_id,
                    n * 10,
                    mat_id,
                    Decimal(qty).quantize(Decimal("0.001")),
                    price,
                    (Decimal(qty) * price).quantize(Decimal("0.01")),
                )
            )
        previous = None
        for t, st in ev:
            user = {"CF": "EDI" if o.conf is not None else "SYSTEM", "RC": "WMS", "CL": "FIN"}.get(st, o.buyer)
            events.append((t, o.po_id, previous, st, user))
            previous = st
        if o.conf is not None and o.conf <= CUT:
            conf_rows.append((o.conf, o.po_id, o.conf_date))
        if o.approved is not None and o.approved <= CUT:
            appr_rows.append((o.approved, o.po_id, 1, o.buyer))
        if o.appr2 is not None and o.appr2 <= CUT:
            appr_rows.append((o.appr2, o.po_id, 2, "U10" + o.pgrp[1:]))
        for d in o.deliveries:
            s = d.state_at(CUT)
            if s is None:
                continue
            del_rows.append(
                (
                    d.delivery_id,
                    o.po_id,
                    o.plant,
                    s,
                    to_datetime(d.ann),
                    to_datetime(d.ship) if d.ship <= CUT else None,
                    to_date(d.recv) if d.recv <= CUT else None,
                    Decimal(d.qty).quantize(Decimal("0.001")),
                    d.recv,
                )
            )
    events.sort(key=lambda e: (e[0], e[1]))
    hist.rows = [(i + 1, po, old, new, to_datetime(t), usr) for i, (t, po, old, new, usr) in enumerate(events)]
    conf_rows.sort(key=lambda r: (r[0], r[1]))
    conf.rows = [(i + 1, po, to_datetime(t), d, "EDI" if po % 5 else "MAIL") for i, (t, po, d) in enumerate(conf_rows)]
    appr_rows.sort(key=lambda r: (r[0], r[1], r[2]))
    appr.rows = [(i + 1, po, lvl, to_datetime(t), usr) for i, (t, po, lvl, usr) in enumerate(appr_rows)]
    del_rows.sort(key=lambda r: r[0])
    delivery.rows = [r[:8] for r in del_rows]
    arrived = sorted((r for r in del_rows if r[3] == "AR"), key=lambda r: (r[8], r[0]))
    missing = len(arrived) - config.N_GOODS_RECEIPTS
    posted = sorted(arrived[: len(arrived) - missing], key=lambda r: r[0])
    receipt.rows = [
        (5000000001 + i, r[0], str(r[1]), r[2], "101", to_datetime(r[8] + 1800), r[7]) for i, r in enumerate(posted)
    ]
    return [header, item, hist, conf, appr, delivery, receipt]
