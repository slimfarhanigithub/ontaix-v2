"""Independent reference calculations on already-visible rows for the contrast bank."""

from calendar import monthrange
from collections import defaultdict
from datetime import date
from typing import NamedTuple


class _Detail(NamedTuple):
    key: int
    entity: int
    day: str
    status: str
    quantity: int
    cents: int
    note: str | None
    area: str
    flag: bool


def _groups(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def _shares(rows):
    houses = _groups((row for row in rows if row.quantity > 0), lambda row: row.area)
    total = 0
    for treatments in houses.values():
        held = [row for row in treatments if row.flag]
        held_weighted = len(treatments) * sum(row.quantity for row in held)
        whole_weighted = len(held) * sum(row.quantity for row in treatments)
        total += held_weighted < whole_weighted
    return total


def _span(rows, latest, earliest, low, high, sign):
    total = 0
    for events in _groups(rows, lambda row: row.entity).values():
        end = max((row.day for row in events if row.status == latest), default=None)
        start = min((row.day for row in events if row.status == earliest), default=None)
        if end and start:
            gap = (date.fromisoformat(end) - date.fromisoformat(start)).days
            total += low <= sign * gap <= high
    return total


def _peak_bleach_cost(rows):
    cost = 0
    for treatments in _groups(rows, lambda row: row.area).values():
        days = _groups(treatments, lambda row: row.day)
        scores = {
            day: sum(row.quantity for row in events if row.status == "B")
            for day, events in days.items()
            if any(row.status == "B" for row in events)
        }
        if scores:
            best = max(scores.values())
            for day, score in scores.items():
                if score == best:
                    cost += sum(row.cents for row in days[day])
    return cost


def _compare(rows, first, second, *, opposite_counts):
    total = 0
    for events in _groups(rows, lambda row: row.entity).values():
        left = [row.quantity for row in events if row.status in first]
        right = [row.quantity for row in events if row.status in second]
        if not (left and right):
            continue
        if opposite_counts:
            total += len(left) < len(right) and sum(left) > sum(right)
        else:
            total += sum(left) < sum(right)
    return total


def _completed(parents, rows):
    by_order = _groups(rows, lambda row: row.entity)
    total = 0
    for key, request, _, _ in parents:
        last = max((row.day for row in by_order[key] if row.status == "C"), default=None)
        if last:
            total += last[:7] == request[:7]
    return total


def _overspend(parents, rows):
    by_order = _groups(rows, lambda row: row.entity)
    ranked = defaultdict(list)
    for key, _, authorised, region in parents:
        minutes = sum(row.quantity for row in by_order[key])
        charges = sum(row.cents for row in by_order[key])
        ranked[region].append((minutes, key, max(0, charges - authorised)))
    return sum(excess for orders in ranked.values() for _, _, excess in sorted(orders, reverse=True)[:2])


def _month_comparison(rows, place, size):
    by_month = _groups((row for row in rows if row.area == place), lambda row: row.day[:7])
    total = 0
    for month, events in by_month.items():
        year, number = map(int, month.split("-"))
        _, length = monthrange(year, number)
        opening = sum(row.quantity for row in events if int(row.day[-2:]) <= size)
        closing = sum(row.quantity for row in events if int(row.day[-2:]) > length - size)
        total += opening > closing
    return total


def _leak_adjustments(rows):
    total = 0
    networks = _groups((row for row in rows if row.status == "W"), lambda row: row.area)
    for events in networks.values():
        stations = _groups(events, lambda row: row.entity)
        scores = {key: sum(row.quantity for row in checks) for key, checks in stations.items()}
        # A station belongs to the top two with ties if fewer than two
        # stations have a strictly greater total, even if the top score is tied.
        for key, score in scores.items():
            if sum(other > score for other in scores.values()) < 2:
                total += sum(row.cents for row in stations[key])
    return total


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Return one integer per numerical question. Other questions have no figure."""
    if type(d) is not int or type(i) is not int or d not in (51, 52, 53) or not 0 <= i < 5:
        raise ValueError("A known numerical contrast question is required")
    if len(visible) != (2 if d == 52 else 1):
        raise ValueError("Unexpected table count")
    rows = [_Detail(*record) for record in visible[-1]]
    match d, i:
        case 51, 0:
            return sum(
                row.quantity
                for row in rows
                if row.status == "B"
                and row.area in ("Amber", "Lichen")
                and row.quantity > 0
                and row.quantity < row.cents <= 4 * row.quantity
            )
        case 51, 1:
            return _shares(rows)
        case 51, 2:
            return _span(rows, "R", "X", 2, 5, -1)
        case 51, 3:
            return _peak_bleach_cost(rows)
        case 51, 4:
            return _compare(rows, ("S",), ("R",), opposite_counts=True)
        case 52, 0:
            return sum(
                row.cents
                for row in rows
                if row.area in ("Piston", "Pulley") and row.flag and 15 < row.quantity <= 90
            )
        case 52, 1:
            return _compare(rows, ("Q", "A"), ("K",), opposite_counts=False)
        case 52, 2:
            return _completed(visible[0], rows)
        case 52, 3:
            return _overspend(visible[0], rows)
        case 52, 4:
            return _month_comparison(rows, "Spindle", 5)
        case 53, 0:
            return sum(row.status == "D" and row.area == "Dune" and 3 <= row.quantity < 40 for row in rows)
        case 53, 1:
            return _compare(rows, ("L",), ("D",), opposite_counts=True)
        case 53, 2:
            return _month_comparison(rows, "Marsh", 3)
        case 53, 3:
            return _leak_adjustments(rows)
        case 53, 4:
            return _span(rows, "V", "E", 1, 5, 1)
    raise ValueError("Unknown question")
