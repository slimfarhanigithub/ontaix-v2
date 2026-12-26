"""Exact integer answers for the nine available questions in each release."""

from collections import defaultdict
from datetime import date
from fractions import Fraction
from typing import NamedTuple


class _Detail(NamedTuple):
    id: int
    entity: int
    day: int
    code: str
    quantity: int
    cents: int
    area: str
    flagged: bool


class _Parent(NamedTuple):
    booking: int
    retainer: int
    district: str


def _flag(domain, note):
    if domain == 38:
        return not (note or "").strip(" \t")
    if domain == 39:
        return "HOLD" in (note or "").split("\n")
    return note == "HOLD"


def _groups(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return result


def _lower_median(values):
    ordered = sorted(values)
    return ordered[(len(ordered) - 1) // 2] if ordered else 0


def _rate(numerator, denominator):
    return Fraction(numerator, denominator) if denominator else Fraction(0)


def _rounded_bps(rate):
    magnitude = (abs(rate) * 10_000 + Fraction(1, 2)) // 1
    return -magnitude if rate < 0 else magnitude


def _weekly_change(rows, value):
    if not rows:
        return 0
    end = rows[-1].day
    return sum(value(row) if end - row.day < 7 else -value(row) for row in rows if end - row.day < 14)


def _kilns(steps):
    lots = _groups(steps, lambda s: s.entity)
    kilns = _groups(steps, lambda s: s.area)
    days = _groups(steps, lambda s: s.day)

    # 1. Apply the stage test only after selecting the last logged step.
    latest = {s.entity: s for s in steps if not s.flagged}
    tiles = sum(s.quantity for s in latest.values() if s.code not in ("R", "W"))

    # 2
    fired_glazed = [s for s in steps if s.code in ("F", "G")]
    blank_rate = _rate(
        sum(s.quantity for s in fired_glazed if s.flagged),
        sum(s.quantity for s in fired_glazed),
    )

    # 3
    change = _weekly_change(steps, lambda s: s.cents)

    # 4
    shares = {}
    for kiln, group in kilns.items():
        total = sum(s.quantity for s in group)
        if total:
            shares[kiln] = Fraction(sum(s.quantity for s in group if s.code == "R"), total)
    winner = min(shares, key=lambda k: (-shares[k], k), default=None)
    variance = sum(s.cents for s in kilns.get(winner, ()))

    # 5. A change occurs exactly when the lot visited at least two kilns.
    moved = sum(len({s.area for s in group}) > 1 for group in lots.values())

    # 6
    volumes = {day: sum(s.quantity for s in group) for day, group in days.items()}
    remaining = (sum(volumes.values()) + 1) // 2
    busiest_count = 0
    for day in sorted(volumes, key=lambda d: (-volumes[d], d)):
        if remaining <= 0:
            break
        busiest_count += 1
        remaining -= volumes[day]

    # 7
    shortfall = sum(max(0, -sum(s.cents for s in group)) for group in lots.values())

    # 8
    difference = 0
    for kiln, group in kilns.items():
        removed = min(group, key=lambda s: (-s.quantity, s.id))
        rest = sum(s.quantity for s in group if s.id != removed.id)
        difference += rest if kiln in ("Alto", "Violet") else -rest

    # 9
    excess = sum(
        max(0, sum(s.quantity if s.flagged else -s.quantity for s in group)) for group in days.values()
    )
    return [
        tiles,
        _rounded_bps(blank_rate),
        change,
        variance,
        moved,
        busiest_count,
        shortfall,
        difference,
        excess,
    ]


def _consignments(parents, entries):
    bookings = {
        cid: _Parent(date.fromisoformat(day).toordinal(), cents, district)
        for cid, day, cents, district in parents
    }
    manifests = _groups(entries, lambda e: e.entity)

    # 1. Entries are in day and ID order, so max keeps the earliest tie.
    tolls = 0
    for group in manifests.values():
        removed = max(group, key=lambda e: e.quantity)
        tolls += sum(e.cents for e in group if e.id != removed.id and e.code != "R")

    # 2
    first_week = after_booking = 0
    for e in entries:
        offset = e.day - bookings[e.entity].booking
        if offset >= 0:
            after_booking += e.quantity
            if offset < 7:
                first_week += e.quantity
    share = 10_000 * first_week // after_booking if after_booking else 0

    # 3
    balances: dict[str, int] = dict.fromkeys(("Canal", "Delta", "North Shore", "Upland"), 0)
    for parent in bookings.values():
        balances[parent.district] += parent.retainer
    for e in entries:
        balances[bookings[e.entity].district] -= e.cents
    spread = max(balances.values()) - min(balances.values())

    # 4
    winners = set()
    for group in _groups(entries, lambda e: e.area).values():
        totals = defaultdict(int)
        for e in group:
            totals[e.entity] += e.quantity
        highest = max(totals.values())
        winners.update(cid for cid, total in totals.items() if total == highest)
    retainers = sum(bookings[cid].retainer for cid in winners)

    # 5
    inspected = set()
    later_crates = 0
    for e in entries:
        if e.code == "I":
            inspected.add(e.entity)
        elif e.entity in inspected:
            later_crates += e.quantity

    # 6
    below = 0
    for group in _groups(bookings.values(), lambda p: p.district).values():
        if len(group) >= 2:
            total = sum(p.retainer for p in group)
            below += sum(p.retainer * (len(group) - 1) < total - p.retainer for p in group)

    # 7
    actions = _groups(entries, lambda e: e.code == "I")

    def hold_rate(group):
        return _rate(sum(e.flagged for e in group), len(group))

    gap = _rounded_bps(hold_rate(actions[True]) - hold_rate(actions[False]))

    # 8. The distinct days retain their chronological insertion order.
    days = list(_groups(entries, lambda e: e.day).values())
    busiest = max(range(len(days)), key=lambda i: len({e.entity for e in days[i]}), default=0)
    change = 0
    if busiest:
        change = sum(e.cents for e in days[busiest]) - sum(e.cents for e in days[busiest - 1])

    # 9
    median = _lower_median(group[-1].day - bookings[cid].booking for cid, group in manifests.items())
    return [tolls, share, spread, retainers, later_crates, below, gap, change, median]


def _rentals(sessions):
    stations = _groups(sessions, lambda s: s.area)

    # 1
    hire_difference = 0
    for group in stations.values():
        hires = [s for s in group if s.code == "H"]
        if len(hires) >= 2:
            hire_difference += hires[0].cents - hires[-1].cents

    # 2. Anchor the weeks on the last session of any category.
    change = _weekly_change(sessions, lambda s: s.quantity if s.code in ("S", "T") else 0)

    # 3
    bikes = 0
    for group in _groups(sessions, lambda s: s.entity).values():
        hired = sum(s.quantity for s in group if s.code == "H")
        serviced = sum(s.quantity for s in group if s.code == "S")
        if hired > serviced and sum(s.cents for s in group) > 0:
            bikes += 1

    # 4
    rates = {}
    for station, group in stations.items():
        hires = [s for s in group if s.code == "H" and not s.flagged]
        minutes = sum(s.quantity for s in hires)
        if minutes:
            rates[station] = Fraction(sum(s.cents for s in hires), minutes)
    winner = min(rates, key=lambda k: (-rates[k], k), default=None)
    relocations = [s for s in sessions if s.code == "R"]
    relocated_balance = sum(s.cents for s in relocations if s.area == winner)

    # 5
    spreads = 0
    for group in _groups(sessions, lambda s: s.day).values():
        totals = defaultdict(int)
        for s in group:
            totals[s.area] += s.cents
        if len(totals) >= 2:
            spreads += max(totals.values()) - min(totals.values())

    # 6
    below = total = 0
    for station in ("Forum", "Park"):
        group = stations.get(station, ())
        balance = sum(s.cents for s in group)
        below += sum(s.quantity for s in group if s.cents * len(group) < balance)
        total += sum(s.quantity for s in group)
    percentage = 100 * below // total if total else 0

    # 7
    review = 0
    for group in stations.values():
        selected = max(
            (s for s in group if s.flagged),
            key=lambda s: (abs(s.cents), s.quantity, -s.id),
            default=None,
        )
        if selected is not None:
            review += selected.cents

    # 8
    allowance = _lower_median(s.quantity for s in relocations)
    over = sum(max(0, s.quantity - allowance) for s in relocations)

    # 9
    running = peak = drop = 0
    for s in sessions:
        if s.code != "T":
            running += s.cents
            drop = max(drop, peak - running)
            peak = max(peak, running)
    return [hire_difference, change, bikes, relocated_balance, spreads, percentage, review, over, drop]


def answers(domain: int, parents: list[tuple], details: list[tuple]) -> list[int]:
    """Return answers in question order, deriving flags independently from notes."""
    rows = [
        _Detail(
            rid, entity, date.fromisoformat(day).toordinal(), code, quantity, cents, area, _flag(domain, note)
        )
        for rid, entity, day, code, quantity, cents, note, area, _ in details
    ]
    rows.sort(key=lambda r: (r.day, r.id))
    if domain == 38:
        return _kilns(rows)
    if domain == 39:
        return _consignments(parents, rows)
    if domain == 40:
        return _rentals(rows)
    raise ValueError(f"Unknown domain {domain}")
