"""Plain Python reference answers for the eighth multistage study, computed over the visible tuples."""

from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date
from itertools import pairwise

_ID, _ENTITY, _DAY, _CODE, _QTY, _CENTS, _NOTE, _PLACE, _COND = range(9)

_CELLARS_66 = ("Hopfield", "Maltby", "Barrow", "Kilnsey")
_WARDS_67 = ("Elmfield", "Fernside", "Glenrock", "Holloway")
_ZONES_68 = ("Highmoor", "Lowfell", "Ridgeway", "Saltgate", "Wolds")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the integer answer of one question of one business on the given visible rows."""
    handlers = {
        (66, 0): _q66_0,
        (66, 1): _q66_1,
        (66, 2): _q66_2,
        (66, 3): _q66_3,
        (67, 0): _q67_0,
        (67, 1): _q67_1,
        (67, 2): _q67_2,
        (67, 3): _q67_3,
        (68, 0): _q68_0,
        (68, 1): _q68_1,
        (68, 2): _q68_2,
        (68, 3): _q68_3,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    return int(handler(visible))


def _q66_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    start = date(2025, 1, 1)
    duties = [
        r[_CENTS]
        for r in details
        if r[_PLACE] == "Barrow" and r[_CODE] == "P" and not r[_COND] and date.fromisoformat(r[_DAY]) >= start
    ]
    if len(duties) < 3:
        return 0
    return sum(duties) - max(duties) - min(duties)


def _q66_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    diff = dict.fromkeys(_CELLARS_66, 0)
    for r in details:
        if r[_PLACE] not in diff:
            continue
        if r[_CODE] == "P":
            diff[r[_PLACE]] += r[_QTY]
        elif r[_CODE] == "F":
            diff[r[_PLACE]] -= r[_QTY]
    return sum(d for d in diff.values() if d > 0)


def _q66_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    first, last = date(2025, 1, 1), date(2025, 12, 31)
    active: set[date] = set()
    kilnsey: set[date] = set()
    for r in details:
        day = date.fromisoformat(r[_DAY])
        if not first <= day <= last:
            continue
        if r[_PLACE] in ("Hopfield", "Maltby", "Barrow"):
            active.add(day)
        elif r[_PLACE] == "Kilnsey":
            kilnsey.add(day)
    return len(active - kilnsey)


def _q66_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    by_day: dict[date, int] = defaultdict(int)
    for r in details:
        if r[_PLACE] == "Hopfield":
            by_day[date.fromisoformat(r[_DAY])] += r[_QTY]
    total = sum(by_day.values())
    if not by_day or total <= 0:
        return 0
    running = 0
    threshold_day = None
    for day in sorted(by_day):
        running += by_day[day]
        if 2 * running >= total:
            threshold_day = day
            break
    return sum(
        1
        for r in details
        if r[_PLACE] in ("Maltby", "Barrow", "Kilnsey") and date.fromisoformat(r[_DAY]) < threshold_day
    )


def _q67_0(visible: tuple[list[tuple], ...]) -> int:
    _, details = visible
    return len(
        {r[_CENTS] for r in details if r[_CODE] in ("F", "A") and r[_PLACE] == "Crag" and 2 <= r[_QTY] <= 6}
    )


def _q67_1(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    fees = dict.fromkeys(_WARDS_67, 0)
    charges = dict.fromkeys(_WARDS_67, 0)
    ward_of: dict[int, str] = {}
    for member_id, _join_day, fee, ward in parents:
        if ward in fees:
            fees[ward] += fee
            ward_of[member_id] = ward
    for r in details:
        ward = ward_of.get(r[_ENTITY])
        if ward is not None and r[_CODE] != "A":
            charges[ward] += r[_CENTS]
    return sum(abs(charges[w] - fees[w]) for w in _WARDS_67)


def _q67_2(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    join_of = {p[0]: date.fromisoformat(p[1]) for p in parents}
    total = 0
    for r in details:
        if r[_CODE] not in ("B", "L"):
            continue
        join = join_of.get(r[_ENTITY])
        if join is None:
            continue
        day = date.fromisoformat(r[_DAY])
        if day < join:
            continue
        total += _whole_months(join, day)
    return total


def _q67_3(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    sessions: dict[int, list[tuple[date, int, int]]] = defaultdict(list)
    for r in details:
        sessions[r[_ENTITY]].append((date.fromisoformat(r[_DAY]), r[_ID], r[_CENTS]))
    total = 0
    for member_id, _join_day, fee, _ward in parents:
        if fee <= 0:
            continue
        ordered = sorted(sessions.get(member_id, []))
        running = 0
        for position, (_day, _climb_id, cents) in enumerate(ordered, start=1):
            running += cents
            if running >= fee:
                total += len(ordered) - position
                break
    return total


def _q68_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    costs = [r[_CENTS] for r in details if r[_CODE] == "S" and r[_PLACE] == "Saltgate" and 2 <= r[_QTY] <= 8]
    if not costs:
        return 0
    return _round_half_away(sum(costs), len(costs))


def _q68_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    diff = dict.fromkeys(_ZONES_68, 0)
    for r in details:
        if r[_PLACE] not in diff:
            continue
        if r[_CODE] == "S":
            diff[r[_PLACE]] += r[_QTY]
        elif r[_CODE] == "W":
            diff[r[_PLACE]] -= r[_QTY]
    return max(abs(d) for d in diff.values())


def _q68_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    days = {date.fromisoformat(r[_DAY]) for r in details if r[_PLACE] == "Highmoor" and r[_CODE] == "S"}
    if not days:
        return 0
    return (max(days) - min(days)).days + 1 - len(days)


def _q68_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    runs: dict[int, list[tuple[date, int, int]]] = defaultdict(list)
    for r in details:
        if r[_CODE] == "S":
            runs[r[_ENTITY]].append((date.fromisoformat(r[_DAY]), r[_ID], r[_QTY]))
    total = 0
    for gritter_runs in runs.values():
        ordered = sorted(gritter_runs)
        for previous, current in pairwise(ordered):
            increase = current[2] - previous[2]
            if increase > 0:
                total += increase
    return total


def _add_months(start: date, months: int) -> date:
    """Return the date `months` months after `start`, the day clamped to the end of the target month."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def _whole_months(start: date, end: date) -> int:
    """Return the largest n >= 0 with _add_months(start, n) <= end, for end on or after start."""
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if _add_months(start, months) > end:
        months -= 1
    return months


def _round_half_away(numerator: int, denominator: int) -> int:
    """Return numerator / denominator rounded to the nearest integer, halves away from zero."""
    magnitude = (2 * abs(numerator) + denominator) // (2 * denominator)
    return -magnitude if numerator < 0 else magnitude
