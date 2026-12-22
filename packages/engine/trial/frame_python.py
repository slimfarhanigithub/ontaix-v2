"""Independent integer answers over the visible T-001 frame tables."""

from collections import defaultdict
from datetime import date, timedelta
from typing import NamedTuple


class _Detail(NamedTuple):
    row_id: int
    entity: int
    day: str
    code: str
    units: int
    cents: int
    note: str | None
    area: str
    flag: bool


def _dye(i: int, rows: list[_Detail]) -> int:
    if i == 0:
        return sum(
            r.units
            for r in rows
            if (r.code == "T" and r.area == "Madder" and r.flag)
            or (r.code == "X" and r.area == "Lichen" and not r.flag)
        )
    if i == 2:
        scoured = {date.fromisoformat(r.day) for r in rows if r.code == "S" and r.area == "Amber"}
        rinsed = {date.fromisoformat(r.day) for r in rows if r.code == "R" and r.area == "Flax"}
        return sum(day + timedelta(days=1) in rinsed for day in scoured)

    batches: dict[int, list[_Detail]] = defaultdict(list)
    for row in rows:
        batches[row.entity].append(row)

    total = 0
    for batch in batches.values():
        if i == 1:
            tinted = [r.cents for r in batch if r.code == "T"]
            fixed = [r.cents for r in batch if r.code == "X"]
            if tinted and fixed and sum(tinted) > sum(fixed):
                total += 1
            continue

        hold = min((r.day for r in batch if r.flag), default=None)
        if hold is None:
            continue
        end = min((r.day for r in batch if r.code == "X" and r.day > hold), default=None)
        if end is not None:
            total += sum(r.cents for r in batch if r.code == "R" and hold < r.day < end)
    return total


def _maintenance(i: int, orders: list[tuple], rows: list[_Detail]) -> int:
    if i == 0:
        matching = {
            r.entity
            for r in rows
            if (r.code == "P" and r.area == "Spindle" and r.flag)
            or (r.code == "C" and r.area == "Piston" and not r.flag)
        }
        return len(matching)
    if i == 1:
        started: dict[str, set[int]] = defaultdict(set)
        cancelled: dict[str, set[int]] = defaultdict(set)
        for row in rows:
            if row.code == "A":
                started[row.area].add(row.entity)
            elif row.code == "K":
                cancelled[row.area].add(row.entity)
        return sum(len(keys) > len(cancelled[area]) for area, keys in started.items())

    operations: dict[int, list[_Detail]] = defaultdict(list)
    for row in rows:
        operations[row.entity].append(row)

    if i == 2:
        count = 0
        for key, opened, _, _ in orders:
            first = min((r.day for r in operations[key] if r.code == "C"), default=None)
            if first is not None and 0 <= (date.fromisoformat(first) - date.fromisoformat(opened)).days <= 6:
                count += 1
        return count

    overruns: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key, _, authorised, region in orders:
        excess = sum(r.cents for r in operations[key]) - authorised
        if excess > 0:
            minutes = sum(r.units for r in operations[key])
            overruns[region].append((excess, minutes))

    total = 0
    for entries in overruns.values():
        largest = max(amount for amount, _ in entries)
        total += sum(minutes for amount, minutes in entries if amount == largest)
    return total


def _weather(i: int, rows: list[_Detail]) -> int:
    if i == 0:
        return sum(
            (r.code == "D" and r.area == "Ridge" and r.flag)
            or (r.code == "L" and r.area == "Marsh" and not r.flag)
            for r in rows
        )
    if i == 1:
        totals = {"Dune": 0, "Marsh": 0, "Ridge": 0, "Prairie": 0, "Estuary": 0}
        for row in rows:
            totals[row.area] += row.units
        return max(totals.values()) - min(totals.values())
    if i == 2:
        leaks: dict[date, set[int]] = defaultdict(set)
        for row in rows:
            if row.code == "W":
                day = date.fromisoformat(row.day)
                monday = day - timedelta(days=day.weekday())
                leaks[monday].add(row.entity)
        return max((len(stations) for stations in leaks.values()), default=0)

    days: dict[tuple[int, str], list[_Detail]] = defaultdict(list)
    for row in rows:
        days[row.entity, row.day].append(row)
    eligible: dict[int, list[int]] = defaultdict(list)
    for (station, _), checks in days.items():
        if all(r.code == "V" and not r.flag for r in checks):
            eligible[station].append(sum(r.units for r in checks))
    return sum(min(values) for values in eligible.values() if len(values) >= 2)


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate one supported question using its original, zero-based index."""
    if type(d) is not int or d not in (51, 52, 53) or type(i) is not int or i not in range(4):
        raise ValueError(f"Unknown frame question ({d}, {i})")
    rows = [_Detail(*row) for row in visible[-1]]
    if d == 51:
        return _dye(i, rows)
    if d == 52:
        return _maintenance(i, visible[0], rows)
    return _weather(i, rows)
