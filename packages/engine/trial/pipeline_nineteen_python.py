"""Plain Python reference answers of the twelve numeric questions of businesses 87, 88 and 89.

Each answer reads only the rows of ``visible`` and returns a Python ``int``. No answer depends on the
order of the rows.
"""

import calendar
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations

SQUARES_87 = frozenset({"Cornhill", "Haymarket", "Shambles", "Butterwalk"})
SITES_88 = frozenset({"Thurso", "Berwick", "Tours"})
FEDERATIONS_88 = ("Pennine", "Solway", "Severn", "Wessex")
CATCHMENTS_89 = ("Ure", "Swale", "Nidd", "Wharfe", "Aire")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question ``index`` of business ``domain`` over ``visible``."""
    handlers = _HANDLERS.get(domain)
    if handlers is None or isinstance(index, bool) or index not in handlers:
        raise ValueError(f"unknown domain or index: {domain!r}, {index!r}")
    return int(handlers[index](visible))


def _day(text: str) -> date:
    return date.fromisoformat(text)


def _truncated_quotient(numerator: int, denominator: int) -> int:
    quotient = abs(numerator) // abs(denominator)
    return -quotient if (numerator < 0) != (denominator < 0) else quotient


def _rows_87(visible: tuple[list[tuple], ...]) -> list[tuple]:
    (details,) = visible
    return [row for row in details if row[7] in SQUARES_87]


def _q87_0(visible: tuple[list[tuple], ...]) -> int:
    low, high = date(2020, 4, 1), date(2025, 10, 31)
    total = 0
    for row in _rows_87(visible):
        if row[3] in ("L", "V") and low <= _day(row[2]) <= high and row[4] != 0:
            total += _truncated_quotient(row[5], row[4])
    return total


def _q87_1(visible: tuple[list[tuple], ...]) -> int:
    totals: dict[int, int] = defaultdict(int)
    for row in _rows_87(visible):
        if row[3] == "L":
            totals[row[4]] += row[5]
    if not totals:
        return 0
    best = max(totals.values())
    return min(count for count, fee in totals.items() if fee == best)


def _q87_2(visible: tuple[list[tuple], ...]) -> int:
    count = 0
    for row in _rows_87(visible):
        day = _day(row[2])
        monday = day - timedelta(days=day.weekday())
        sunday = monday + timedelta(days=6)
        if (monday.year, monday.month) != (sunday.year, sunday.month):
            count += 1
    return count


def _q87_3(visible: tuple[list[tuple], ...]) -> int:
    rows = _rows_87(visible)
    n_all: dict[int, int] = defaultdict(int)
    n_df: dict[int, int] = defaultdict(int)
    for row in rows:
        n_all[row[1]] += 1
        if row[3] in ("D", "F"):
            n_df[row[1]] += 1
    kept = {trader for trader, count in n_all.items() if 3 * n_df[trader] >= count}
    return sum(row[5] for row in rows if row[3] == "L" and row[1] in kept)


def _tables_88(visible: tuple[list[tuple], ...]) -> tuple[list[tuple], list[tuple]]:
    parents, details = visible
    lofts = [loft for loft in parents if loft[3] in FEDERATIONS_88]
    loft_ids = {loft[0] for loft in lofts}
    races = [race for race in details if race[7] in SITES_88 and race[1] in loft_ids]
    return lofts, races


def _q88_0(visible: tuple[list[tuple], ...]) -> int:
    lofts, races = _tables_88(visible)
    days_by_federation: dict[str, list[date]] = defaultdict(list)
    for loft in lofts:
        days_by_federation[loft[3]].append(_day(loft[1]))
    periods: dict[int, tuple[date, date | None]] = {}
    for loft in lofts:
        start = _day(loft[1])
        later = [day for day in days_by_federation[loft[3]] if day > start]
        periods[loft[0]] = (start, min(later) if later else None)
    count = 0
    for race in races:
        start, end = periods[race[1]]
        day = _day(race[2])
        if day >= start and (end is None or day < end):
            count += 1
    return count


def _q88_1(visible: tuple[list[tuple], ...]) -> int:
    lofts, races = _tables_88(visible)
    birds: dict[int, int] = defaultdict(int)
    for race in races:
        if race[3] == "I":
            birds[race[1]] += race[4]
    total = 0
    for federation in FEDERATIONS_88:
        values = sorted((birds[loft[0]] for loft in lofts if loft[3] == federation), reverse=True)
        if len(values) >= 2:
            total += values[1]
    return total


def _q88_2(visible: tuple[list[tuple], ...]) -> int:
    # Only the anniversary in the race's own calendar year is compared, as the question says, even when the
    # anniversary of the year before or after lies closer to the race day.
    lofts, races = _tables_88(visible)
    registered = {loft[0]: _day(loft[1]) for loft in lofts}
    total = 0
    for race in races:
        if race[3] == "X":
            continue
        day = _day(race[2])
        loft_day = registered[race[1]]
        month, month_day = loft_day.month, loft_day.day
        if month == 2 and month_day == 29 and not calendar.isleap(day.year):
            month_day = 28
        anniversary = date(day.year, month, month_day)
        if abs((day - anniversary).days) <= 30:
            total += race[4]
    return total


def _q88_3(visible: tuple[list[tuple], ...]) -> int:
    lofts, races = _tables_88(visible)
    subscription = {loft[0]: loft[2] for loft in lofts}
    race_count: dict[int, int] = defaultdict(int)
    for race in races:
        race_count[race[1]] += 1
    low, high = date(2023, 1, 1), date(2026, 12, 31)
    count = 0
    for race in races:
        if low <= _day(race[2]) <= high and race[5] * race_count[race[1]] > subscription[race[1]]:
            count += 1
    return count


def _rows_89(visible: tuple[list[tuple], ...]) -> list[tuple]:
    (details,) = visible
    return [row for row in details if row[7] in CATCHMENTS_89]


def _q89_0(visible: tuple[list[tuple], ...]) -> int:
    # A note made only of spaces or tabs is not empty, so it counts its lines like any other note.
    total = 0
    for row in _rows_89(visible):
        note = row[6]
        if row[4] >= 2 and row[3] in ("G", "F", "V") and note:
            total += note.count("\n") + 1
    return total


def _q89_1(visible: tuple[list[tuple], ...]) -> int:
    totals = dict.fromkeys(CATCHMENTS_89, 0)
    for row in _rows_89(visible):
        if row[3] in ("G", "V"):
            totals[row[7]] += row[5]
    return min(abs(totals[a] - totals[b]) for a, b in combinations(CATCHMENTS_89, 2))


def _q89_2(visible: tuple[list[tuple], ...]) -> int:
    total = 0
    for row in _rows_89(visible):
        if row[3] in ("F", "R"):
            day = _day(row[2])
            total += calendar.monthrange(day.year, day.month)[1]
    return total


def _q89_3(visible: tuple[list[tuple], ...]) -> int:
    rows = _rows_89(visible)
    catchments: dict[int, set[str]] = defaultdict(set)
    for row in rows:
        catchments[row[1]].add(row[7])
    return sum(row[5] for row in rows if row[3] in ("F", "R") and row[4] > len(catchments[row[1]]))


_HANDLERS = {
    87: {0: _q87_0, 1: _q87_1, 2: _q87_2, 3: _q87_3},
    88: {0: _q88_0, 1: _q88_1, 2: _q88_2, 3: _q88_3},
    89: {0: _q89_0, 1: _q89_1, 2: _q89_2, 3: _q89_3},
}
