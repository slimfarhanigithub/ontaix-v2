"""Plain Python reference answers of the fifteen questions of the pipeline-fifteen study.

Each function reads the visible rows of one business, already limited to the listed places, and
returns the exact whole-number answer of one question. Question 4 of each business has no number.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from itertools import combinations

YEARS = range(2019, 2027)
LOCKS = ("Anchor", "Beacon", "Capstan", "Davit")
KILNS = ("Ember", "Flint", "Slate")
REACHES = ("Millrace", "Weirside", "Fordham", "Brookend", "Holloway")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the answer of question `index` of business `domain` on the rows of `visible`."""
    handlers = _HANDLERS.get(domain) if type(domain) is int else None
    if handlers is None or type(index) is not int or index not in handlers:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    return int(handlers[index](visible))


def _day(text: str) -> date:
    return date.fromisoformat(text)


def _q75_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    minimum: dict[int, int] = {}
    for row in details:
        if row[3] != "C":
            continue
        boat, boaters = row[1], row[4]
        minimum[boat] = boaters if boat not in minimum else min(minimum[boat], boaters)
    return sum(1 for value in minimum.values() if value >= 2)


def _q75_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    boats: dict[str, set[int]] = {lock: set() for lock in LOCKS}
    for row in details:
        if row[7] in boats:
            boats[row[7]].add(row[1])
    return max(len(boats[a] & boats[b]) for a, b in combinations(LOCKS, 2))


def _q75_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    earliest: dict[int, date] = {}
    for row in details:
        if row[3] != "C":
            continue
        day = _day(row[2])
        if day.year in YEARS and (day.year not in earliest or day < earliest[day.year]):
            earliest[day.year] = day
    return sum(day.timetuple().tm_yday for day in earliest.values())


def _q75_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    years: dict[int, set[int]] = defaultdict(set)
    for row in details:
        years[row[1]].add(_day(row[2]).year)
    return sum(1 for seen in years.values() if min(seen) + 1 in seen)


def _q76_0(visible: tuple[list[tuple], ...]) -> int:
    _parents, details = visible
    firings: dict[int, list[tuple[str, int, int]]] = defaultdict(list)
    for row in details:
        firings[row[1]].append((row[2], row[0], row[5]))
    total = 0
    for rows in firings.values():
        rows.sort()
        total += sum(cents for _day_text, _firing, cents in rows[5:])
    return total


def _q76_1(visible: tuple[list[tuple], ...]) -> int:
    _parents, details = visible
    pieces: dict[tuple[int, str], int] = defaultdict(int)
    for row in details:
        if row[3] == "F" and row[7] in KILNS:
            pieces[(_day(row[2]).year, row[7])] += row[4]
    leaders: dict[int, str] = {}
    for year in YEARS:
        best = KILNS[0]
        for kiln in KILNS[1:]:
            if pieces[(year, kiln)] > pieces[(year, best)]:
                best = kiln
        leaders[year] = best
    return sum(1 for year in YEARS if year > YEARS[0] and leaders[year] != leaders[year - 1])


def _q76_2(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    lease_days = {row[0]: _day(row[1]) for row in parents}
    total = 0
    for row in details:
        if row[3] != "G" or row[7] != "Flint" or row[1] not in lease_days:
            continue
        count = _aprils_up_to(_day(row[2])) - _aprils_up_to(lease_days[row[1]])
        total += max(count, 0)
    return total


def _aprils_up_to(day: date) -> int:
    """Count the 1 April dates on or before `day`, from an arbitrary fixed origin."""
    return day.year if (day.month, day.day) >= (4, 1) else day.year - 1


def _q76_3(visible: tuple[list[tuple], ...]) -> int:
    _parents, details = visible
    largest: dict[str, int] = {}
    for row in details:
        if row[3] == "L" and row[7] in KILNS:
            kiln = row[7]
            largest[kiln] = row[4] if kiln not in largest else max(largest[kiln], row[4])
    return sum(1 for row in details if row[3] == "U" and row[7] in largest and 2 * row[4] >= largest[row[7]])


def _q77_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    first, last = date(2021, 3, 1), date(2024, 6, 30)
    return sum(
        abs(row[5] - 100000)
        for row in details
        if row[3] in ("H", "S") and row[7] in ("Weirside", "Holloway") and first <= _day(row[2]) <= last
    )


def _q77_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    totals: dict[tuple[str, int], int] = defaultdict(int)
    for row in details:
        totals[(row[7], _day(row[2]).year)] += row[5]
    count = 0
    for first in REACHES:
        for second in REACHES:
            if first == second:
                continue
            wins = sum(1 for year in YEARS if totals[(first, year)] > totals[(second, year)])
            if wins >= 5:
                count += 1
    return count


def _q77_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    closed: set[tuple[int, int]] = set()
    patched: set[tuple[int, int]] = set()
    for row in details:
        day = _day(row[2])
        month = (day.year, day.month)
        if row[3] == "C":
            closed.add(month)
        elif row[3] == "H":
            patched.add(month)
    return sum(1 for month in closed - patched if month[0] in YEARS)


def _q77_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    patched: dict[int, int] = defaultdict(int)
    surveyed: dict[int, int] = defaultdict(int)
    for row in details:
        if row[3] == "H":
            patched[row[1]] += row[5]
        elif row[3] == "S":
            surveyed[row[1]] += row[5]
    selected = {bridge for bridge in patched.keys() | surveyed.keys() if patched[bridge] > surveyed[bridge]}
    return sum(row[4] for row in details if row[1] in selected and row[3] in ("C", "V"))


_HANDLERS = {
    75: {0: _q75_0, 1: _q75_1, 2: _q75_2, 3: _q75_3},
    76: {0: _q76_0, 1: _q76_1, 2: _q76_2, 3: _q76_3},
    77: {0: _q77_0, 1: _q77_1, 2: _q77_2, 3: _q77_3},
}
