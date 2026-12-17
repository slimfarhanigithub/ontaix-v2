"""Purchase orders and inbound deliveries as timelines, and the steps that plant their exact figures.

Times are integer seconds since BASE. An order is a chain of events (Created, Approved, Sent, rework,
Confirmed, Received, Closed) and its deliveries (announced, shipped, received). Its state at a moment
is the last event at or before that moment. The planting steps move whole orders or single delivery
events across the cut-off so that the counts of the first-day screens hold exactly; every figure of
the truth file is then computed from the written rows, never taken from these steps.
"""

from __future__ import annotations

import math
import random
from datetime import date, datetime, timedelta

from refdata import config

BASE = datetime(2025, 1, 1)
DAY = 86400
RANK = {s: i for i, s in enumerate(config.PO_STATES)}


def to_seconds(moment: datetime) -> int:
    return int((moment - BASE).total_seconds())


def to_datetime(seconds: int) -> datetime:
    return BASE + timedelta(seconds=seconds)


def to_date(seconds: int) -> date:
    return to_datetime(seconds).date()


def day_start(day: date) -> int:
    return to_seconds(datetime(day.year, day.month, day.day))


CUT = to_seconds(config.CUTOFF)


class Delivery:
    __slots__ = ("delivery_id", "ann", "ship", "recv", "qty")

    def __init__(self, ann: int, ship: int, recv: int, qty: int) -> None:
        self.delivery_id = 0
        self.ann = ann
        self.ship = ship
        self.recv = recv
        self.qty = qty

    def state_at(self, t: int) -> str | None:
        if self.ann > t:
            return None
        if self.ship > t:
            return "AN"
        if self.recv > t:
            return "SH"
        return "AR"

    def shift(self, delta: int) -> None:
        self.ann += delta
        self.ship += delta
        self.recv += delta


class Order:
    __slots__ = (
        "po_id",
        "vendor_id",
        "plant",
        "pgrp",
        "buyer",
        "created",
        "approved",
        "sent",
        "rework",
        "conf",
        "conf_date",
        "cf",
        "deliveries",
        "rc_off",
        "cl_off",
        "promised",
        "lines",
        "value",
        "appr2",
        "lead_days",
    )

    def __init__(self) -> None:
        self.rework: list[tuple[int, int]] = []
        self.deliveries: list[Delivery] = []
        self.approved: int | None = None
        self.conf: int | None = None
        self.conf_date: date | None = None
        self.appr2: int | None = None
        self.promised: date | None = None

    @property
    def rc(self) -> int:
        return max(d.recv for d in self.deliveries) + self.rc_off

    @property
    def cl(self) -> int:
        return self.rc + self.cl_off

    @property
    def last_sent(self) -> int:
        return self.rework[-1][1] if self.rework else self.sent

    def events(self) -> list[tuple[int, str]]:
        ev = [(self.created, "CR")]
        if self.approved is not None:
            ev.append((self.approved, "AP"))
        ev.append((self.sent, "SE"))
        for back, resend in self.rework:
            ev.append((back, "AP"))
            ev.append((resend, "SE"))
        ev.append((self.cf, "CF"))
        ev.append((self.rc, "RC"))
        ev.append((self.cl, "CL"))
        ev.sort()
        return ev

    def state_at(self, t: int) -> str:
        state = "CR"
        for when, st in self.events():
            if when > t:
                break
            state = st
        return state

    def shift(self, delta: int) -> None:
        days = round(delta / DAY)
        self.created += delta
        if self.approved is not None:
            self.approved += delta
        self.sent += delta
        self.rework = [(b + delta, r + delta) for b, r in self.rework]
        if self.conf is not None:
            self.conf += delta
        if self.conf_date is not None:
            self.conf_date += timedelta(days=days)
        if self.promised is not None:
            self.promised += timedelta(days=days)
        if self.appr2 is not None:
            self.appr2 += delta
        self.cf += delta
        for d in self.deliveries:
            d.shift(delta)


def working_days(first: date, last: date) -> list[date]:
    days, d = [], first
    while d <= last:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def daily_counts(days: list[date], total: int) -> list[int]:
    """Orders per working day, growing over time, summing exactly to total (largest remainder)."""
    weights = [1.0 + 0.6 * i / (len(days) - 1) for i in range(len(days))]
    scale = total / sum(weights)
    raw = [w * scale for w in weights]
    counts = [math.floor(x) for x in raw]
    rest = total - sum(counts)
    order = sorted(range(len(days)), key=lambda i: (-(raw[i] - counts[i]), i))
    for i in order[:rest]:
        counts[i] += 1
    return counts


def lognormal_days(rng: random.Random, median: float, sigma: float, low: float, high: float) -> int:
    value = rng.lognormvariate(math.log(median), sigma)
    return int(min(max(value, low), high) * DAY)


def build_timeline(rng: random.Random, order: Order, confirmed: bool, skip: bool, rework: bool) -> None:
    """Fill every event of an order from its creation time, forward."""
    c = order.created
    if not skip:
        order.approved = c + lognormal_days(rng, 0.6, 0.6, 0.02, 4.0)
    start = order.approved if order.approved is not None else c
    order.sent = start + lognormal_days(rng, 1.2, 0.45, 0.05, 6.0)
    if rework:
        back = order.sent + int(rng.uniform(0.2, 1.5) * DAY)
        order.rework = [(back, back + int(rng.uniform(0.1, 1.0) * DAY))]
    eff_sent = order.last_sent
    promised = to_date(c) + timedelta(days=order.lead_days)
    min_promised = to_date(eff_sent) + timedelta(days=4)
    if promised < min_promised:
        promised = min_promised + timedelta(days=rng.randint(0, 4))
    order.promised = promised
    if confirmed:
        order.conf = eff_sent + lognormal_days(rng, 0.9, 0.5, 0.05, 4.0)
        order.conf_date = promised if rng.random() < 0.85 else promised + timedelta(days=rng.randint(1, 6))
    lower = (order.conf if confirmed else eff_sent) + int(0.2 * DAY)
    late = rng.random() < (0.035 if confirmed else 0.33)
    shift_days = rng.randint(1, 9) if late else -rng.randint(0, 5)
    last_recv = day_start(promised + timedelta(days=shift_days)) + int(rng.uniform(7, 16.5) * 3600)
    if last_recv < lower + 2 * DAY:
        last_recv = lower + 2 * DAY + int(rng.uniform(0, 2) * DAY)
    k = rng.choices([1, 2, 3], weights=[0.745, 0.225, 0.03])[0]
    total_qty = sum(q for _, q, _ in order.lines)
    recvs = [last_recv]
    for _ in range(k - 1):
        recvs.append(max(lower + int(1.5 * DAY), recvs[-1] - int(rng.uniform(2, 8) * DAY)))
    recvs.sort()
    qtys = split_quantity(rng, total_qty, k)
    for recv, qty in zip(recvs, qtys, strict=True):
        ann = max(lower, recv - int(rng.uniform(2, 6) * DAY))
        ship = max(ann + 3600, recv - int(rng.uniform(0.3, 2.5) * DAY))
        if ship >= recv - 60:
            ship = (ann + recv) // 2
        order.deliveries.append(Delivery(ann, ship, recv, qty))
    order.cf = order.conf if confirmed else min(d.ann for d in order.deliveries)
    order.rc_off = int(rng.uniform(0.05, 1.0) * DAY)
    order.cl_off = int(rng.uniform(1.0, 8.0) * DAY)


def split_quantity(rng: random.Random, total: int, parts: int) -> list[int]:
    if parts == 1:
        return [total]
    cuts = sorted(rng.sample(range(1, total), parts - 1))
    edges = [0, *cuts, total]
    return [edges[i + 1] - edges[i] for i in range(parts)]


def plant_order_states(rng: random.Random, orders: list[Order]) -> None:
    """Move whole orders across the cut-off until each state holds its exact count (screen E01)."""
    ranks = config.PO_STATES
    for r in range(len(ranks) - 1, 0, -1):
        upper = ranks[r]
        lower_state = ranks[r - 1]
        target = sum(config.PO_STATE_TARGETS[s] for s in ranks[r:])
        for _attempt in range(20):
            states = {o.po_id: o.state_at(CUT) for o in orders}
            have = sum(1 for o in orders if RANK[states[o.po_id]] >= r)
            gap = have - target
            if gap == 0:
                break
            if gap > 0:
                candidates = []
                for o in orders:
                    if states[o.po_id] != upper:
                        continue
                    ev = [e for e in o.events() if e[0] <= CUT]
                    if len(ev) >= 2 and ev[-2][1] == lower_state and ev[-1][0] - ev[-2][0] > 120:
                        candidates.append((ev[-1][0], o, ev[-1][0] - ev[-2][0]))
                candidates.sort(key=lambda x: (-x[0], x[1].po_id))
                for t_s, o, room in candidates[:gap]:
                    eps = min(int(rng.uniform(60, 6 * 3600)), room // 2)
                    o.shift(CUT - t_s + eps)
            else:
                candidates = []
                for o in orders:
                    if states[o.po_id] != lower_state:
                        continue
                    ev = o.events()
                    later = [e for e in ev if e[0] > CUT]
                    if not later or later[0][1] != upper:
                        continue
                    room = later[1][0] - later[0][0] if len(later) > 1 else DAY
                    if room > 120:
                        candidates.append((later[0][0], o, room))
                candidates.sort(key=lambda x: (x[0], x[1].po_id))
                for t_n, o, room in candidates[:-gap]:
                    eps = min(int(rng.uniform(60, 6 * 3600)), room // 2)
                    o.shift(-(t_n - CUT + eps))
        else:
            raise RuntimeError(f"could not plant the count of state {upper}")


def state_counts(orders: list[Order], t: int = CUT) -> dict[str, int]:
    counts = dict.fromkeys(config.PO_STATES, 0)
    for o in orders:
        counts[o.state_at(t)] += 1
    return counts


def plant_rework_and_skips(rng: random.Random, orders: list[Order]) -> None:
    """Exactly NOV_REWORK orders go back from Sent to Approved, and NOV_SKIPPED orders are sent
    without approval, in 1-25 Nov 2026; the state of no order at the cut-off changes."""
    lo, hi = day_start(config.NOV_FROM), CUT

    def rework_in(o: Order) -> bool:
        return any(lo <= b < hi for b, _ in o.rework)

    def skip_in(o: Order) -> bool:
        return o.approved is None and lo <= o.sent < hi

    rework_now = sorted((o for o in orders if rework_in(o)), key=lambda o: o.po_id)
    gap = len(rework_now) - config.NOV_REWORK
    if gap > 0:
        removable = [o for o in rework_now if o.state_at(CUT) != "AP" and o.rework[-1][1] <= CUT]
        for o in rng.sample(removable, gap):
            o.rework = []
    elif gap < 0:
        pool = [o for o in orders if not o.rework and lo <= o.sent < hi and o.cf <= CUT and o.cf - o.sent > DAY // 2]
        pool.sort(key=lambda o: o.po_id)
        for o in rng.sample(pool, -gap):
            span = o.cf - o.sent
            back = o.sent + int(span * rng.uniform(0.2, 0.4))
            o.rework = [(back, o.sent + int(span * rng.uniform(0.5, 0.8)))]

    skip_now = sorted((o for o in orders if skip_in(o)), key=lambda o: o.po_id)
    gap = len(skip_now) - config.NOV_SKIPPED
    if gap > 0:
        for o in rng.sample(skip_now, gap):
            o.approved = o.created + int((o.sent - o.created) * rng.uniform(0.3, 0.7))
    elif gap < 0:
        pool = [
            o
            for o in orders
            if o.approved is not None and lo <= o.sent < hi and o.state_at(CUT) != "AP" and not o.rework
        ]
        pool.sort(key=lambda o: o.po_id)
        for o in rng.sample(pool, -gap):
            o.approved = None
            o.appr2 = None


def plant_delivery_states(rng: random.Random, orders: list[Order]) -> None:
    """Announced and Shipped deliveries (all of Confirmed orders) hold their exact counts."""
    cf_orders = sorted((o for o in orders if o.state_at(CUT) == "CF"), key=lambda o: o.po_id)
    deliveries = [(o, d) for o in cf_orders for d in o.deliveries]

    def count(state: str | None) -> int:
        return sum(1 for _, d in deliveries if d.state_at(CUT) == state)

    natural = {s: count(s) for s in ("AN", "SH", "AR", None)}
    open_target = config.DELIVERY_STATE_TARGETS["AN"] + config.DELIVERY_STATE_TARGETS["SH"]
    if natural["AN"] + natural["SH"] + natural[None] < open_target:
        raise RuntimeError(f"too few open deliveries of confirmed orders to plant: {natural}")

    # First the open deliveries that exist (Announced or Shipped), then the split between the two.
    gap = natural["AN"] + natural["SH"] - open_target
    if gap > 0:
        pool = [(o, d) for o, d in deliveries if d.state_at(CUT) in ("AN", "SH")]
        for _, d in rng.sample(pool, gap):
            d.ann = CUT + max(60, int((d.recv - CUT) * rng.uniform(0.1, 0.3)))
            d.ship = max(d.ship, d.ann + max(60, int((d.recv - d.ann) * rng.uniform(0.2, 0.6))))
    elif gap < 0:
        pool = [(o, d) for o, d in deliveries if d.state_at(CUT) is None and CUT - o.cf > 240]
        for o, d in rng.sample(pool, -gap):
            d.ann = CUT - max(60, int((CUT - o.cf) * rng.uniform(0.1, 0.5)))

    gap = count("SH") - config.DELIVERY_STATE_TARGETS["SH"]
    if gap > 0:
        pool = [(o, d) for o, d in deliveries if d.state_at(CUT) == "SH"]
        for _, d in rng.sample(pool, gap):
            d.ship = CUT + max(60, int((d.recv - CUT) * rng.uniform(0.2, 0.6)))
    elif gap < 0:
        pool = [(o, d) for o, d in deliveries if d.state_at(CUT) == "AN" and CUT - d.ann > 240]
        for _, d in rng.sample(pool, -gap):
            d.ship = CUT - max(60, int((CUT - d.ann) * rng.uniform(0.2, 0.6)))


def plant_arrived_total(rng: random.Random, orders: list[Order]) -> None:
    """Arrived deliveries hold their exact count: deliveries of old closed orders are split or merged."""
    limit = day_start(date(2026, 6, 1))
    arrived = sum(1 for o in orders for d in o.deliveries if d.state_at(CUT) == "AR")
    gap = arrived - config.DELIVERY_STATE_TARGETS["AR"]
    old = sorted((o for o in orders if o.cl < limit), key=lambda o: o.po_id)
    if gap > 0:
        pool = [o for o in old if len(o.deliveries) == 2]
        for o in rng.sample(pool, gap):
            first, last = o.deliveries
            last.qty += first.qty
            o.deliveries = [last]
            if o.conf is None:
                o.cf = min(o.cf, last.ann)
    elif gap < 0:
        pool = [o for o in old if len(o.deliveries) == 1 and o.deliveries[0].qty >= 2]
        for o in rng.sample(pool, -gap):
            only = o.deliveries[0]
            back = int(rng.uniform(2, 6) * DAY)
            lower = o.cf + 3600
            recv = max(lower + 2 * 3600, only.recv - back)
            ann = max(lower, recv - int(rng.uniform(2, 5) * DAY))
            ship = (ann + recv) // 2
            part = only.qty // 2
            only.qty -= part
            o.deliveries = [Delivery(ann, ship, recv, part), only]


def plant_confirmations(rng: random.Random, orders: list[Order]) -> None:
    """Supplier confirmations hold their exact count: flags of old closed orders are flipped."""
    limit = day_start(date(2026, 6, 1))
    have = sum(1 for o in orders if o.conf is not None and o.conf <= CUT)
    gap = have - config.N_CONFIRMATIONS
    old = sorted((o for o in orders if o.cl < limit), key=lambda o: o.po_id)
    if gap > 0:
        for o in rng.sample([o for o in old if o.conf is not None], gap):
            o.conf = None
            o.conf_date = None
    elif gap < 0:
        for o in rng.sample([o for o in old if o.conf is None], -gap):
            o.conf = o.cf
            o.conf_date = o.promised


def arrived_in(orders: list[Order], lo: date, hi: date) -> list[tuple[Order, Delivery]]:
    a, b = day_start(lo), day_start(hi)
    return [(o, d) for o in orders for d in o.deliveries if d.recv <= CUT and a <= d.recv < b]


def plant_november_volume(rng: random.Random, orders: list[Order]) -> None:
    """Exactly NOV_DELIVERIES deliveries arrive in 1-25 Nov 2026: deliveries on 31 Oct and 1 Nov
    move by one day across the boundary."""
    nov = arrived_in(orders, config.NOV_FROM, config.NOV_TO)
    gap = len(nov) - config.NOV_DELIVERIES
    if gap == 0:
        return
    first_nov = day_start(config.NOV_FROM)
    if gap > 0:
        pool = [(o, d) for o, d in nov if first_nov <= d.recv < first_nov + DAY and d.ann - DAY > o.cf + 60]
        for _, d in rng.sample(pool, gap):
            d.shift(-DAY)
    else:
        pool = [(o, d) for o, d in arrived_in(orders, date(2026, 10, 31), config.NOV_FROM)]
        if len(pool) < -gap:
            raise RuntimeError(f"November holds {len(nov)} deliveries, {-gap} short; 31 Oct holds {len(pool)}")
        for _, d in rng.sample(pool, -gap):
            d.shift(DAY)


def plant_missing_promised(rng: random.Random, orders: list[Order]) -> None:
    """3.0% of orders have no promised date; NOV_NOT_EVALUATED of them in the November window."""
    total = round(config.N_ORDERS * config.MISSING_PROMISED_SHARE)
    nov = arrived_in(orders, config.NOV_FROM, config.NOV_TO)
    single = sorted({o.po_id: o for o, _ in nov if len(o.deliveries) == 1}.values(), key=lambda o: o.po_id)
    chosen = rng.sample(single, config.NOV_NOT_EVALUATED)
    windows = {o.po_id for o, _ in arrived_in(orders, config.OCT_FROM, config.NOV_TO)}
    rest = [o for o in orders if o.po_id not in windows]
    chosen += rng.sample(rest, total - config.NOV_NOT_EVALUATED)
    for o in chosen:
        o.promised = None
        o.conf_date = None


def is_late(o: Order, d: Delivery) -> bool:
    return o.promised is not None and to_date(d.recv) > o.promised


def plant_lateness(rng: random.Random, orders: list[Order], lo: date, hi: date, late_target: int) -> None:
    """Exactly late_target evaluated deliveries of the window are late: the promised date of
    single-delivery orders moves to the other side of the receipt date."""
    window = [(o, d) for o, d in arrived_in(orders, lo, hi) if o.promised is not None]
    late = [(o, d) for o, d in window if is_late(o, d)]
    gap = len(late) - late_target
    if gap > 0:
        pool = [(o, d) for o, d in late if len(o.deliveries) == 1]
        pool.sort(key=lambda x: (x[0].conf is None, x[0].po_id))
        for o, d in pool[:gap]:
            o.promised = to_date(d.recv) + timedelta(days=rng.randint(0, 3))
            if o.conf_date is not None:
                o.conf_date = o.promised
    elif gap < 0:
        pool = [(o, d) for o, d in window if not is_late(o, d) and len(o.deliveries) == 1]
        pool.sort(key=lambda x: (x[0].conf is not None, x[0].po_id))
        moved = 0
        for o, d in pool:
            new = to_date(d.recv) - timedelta(days=rng.randint(1, 5))
            if new < to_date(o.last_sent) + timedelta(days=1):
                continue
            o.promised = new
            if o.conf_date is not None and o.conf_date > new:
                o.conf_date = new
            moved += 1
            if moved == -gap:
                break
        if moved != -gap:
            raise RuntimeError("not enough on-time deliveries to plant the late count")


def october_late_target(orders: list[Order]) -> int:
    evaluated = [(o, d) for o, d in arrived_in(orders, config.OCT_FROM, config.OCT_TO) if o.promised is not None]
    n = len(evaluated)
    best = None
    for late in range(n + 1):
        fits = round(100 * (n - late) / n, 1) == config.OCT_ON_TIME_RATE
        if fits and (best is None or abs(late - n * 0.061) < abs(best - n * 0.061)):
            best = late
    if best is None:
        raise RuntimeError("no late count gives the October rate")
    return best
