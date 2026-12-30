"""Plain Python reference answers of the fifteen questions of the fourteenth pipeline study."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from fractions import Fraction

BENCHES_72 = ("Beryl", "Cobalt", "Garnet", "Jasper")
REGIONS_73 = ("Abbotsford", "Bramley", "Chesham", "Dorrington")
HALLS_73 = ("Grange", "Pavilion", "Lyceum")
ZONES_74 = ("Arden", "Belmont", "Cranford", "Dalton", "Eskdale")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the exact answer of question `index` of business `domain` on the rows of `visible`."""
    handlers = {
        (72, 0): _q72_0,
        (72, 1): _q72_1,
        (72, 2): _q72_2,
        (72, 3): _q72_3,
        (73, 0): _q73_0,
        (73, 1): _q73_1,
        (73, 2): _q73_2,
        (73, 3): _q73_3,
        (74, 0): _q74_0,
        (74, 1): _q74_1,
        (74, 2): _q74_2,
        (74, 3): _q74_3,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain!r}, index {index!r}")
    return int(handler(visible))


def _year(day: str) -> int:
    return int(day[0:4])


def _q72_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    total = 0
    for _id, _sample, _day, code, quantity, _cents, note, place, unattested in details:
        if code not in ("F", "R") or place not in ("Garnet", "Jasper"):
            continue
        if unattested or note is None:
            continue
        if len(note) <= 15:
            total += quantity
    return total


def _q72_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    failed: dict[str, int] = defaultdict(int)
    decided: dict[str, int] = defaultdict(int)
    for row in details:
        code, place = row[3], row[7]
        if code in ("S", "F"):
            decided[place] += 1
            if code == "F":
                failed[place] += 1
    if decided["Beryl"] == 0:
        return 0
    beryl = Fraction(failed["Beryl"], decided["Beryl"])
    count = 0
    for bench in ("Cobalt", "Garnet", "Jasper"):
        if decided[bench] == 0:
            continue
        if Fraction(failed[bench], decided[bench]) > beryl:
            count += 1
    return count


def _q72_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    dates_2024 = {row[2][5:10] for row in details if row[7] in BENCHES_72 and _year(row[2]) == 2024}
    return sum(
        1 for row in details if row[7] in BENCHES_72 and _year(row[2]) == 2025 and row[2][5:10] in dates_2024
    )


def _q72_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    codes: dict[int, set[str]] = defaultdict(set)
    cents: dict[int, int] = defaultdict(int)
    for row in details:
        codes[row[1]].add(row[3])
        cents[row[1]] += row[5]
    if not codes:
        return 0
    largest = max(len(found) for found in codes.values())
    return sum(cents[sample] for sample, found in codes.items() if len(found) == largest)


def _q73_0(visible: tuple[list[tuple], ...]) -> int:
    _parents, details = visible
    total = 0
    for _id, _pledge, day, code, tins, cents, _note, hall, _unlabelled in details:
        if code in ("C", "D") and hall in HALLS_73 and tins >= 2 and "2020-01-01" <= day <= "2025-12-31":
            total += abs(cents) % 100
    return total


def _q73_1(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    town_of = {row[0]: row[3] for row in parents}
    tins: dict[tuple[str, str], int] = defaultdict(int)
    for row in details:
        town = town_of.get(row[1])
        if row[3] == "D" and town is not None:
            tins[(town, row[7])] += row[4]
    result = 0
    for town in REGIONS_73:
        totals = sorted((tins[(town, hall)] for hall in HALLS_73), reverse=True)
        whole = sum(totals)
        if whole <= 0:
            continue
        running = 0
        for k, value in enumerate(totals, start=1):
            running += value
            if 2 * running >= whole:
                result += k
                break
    return result


def _q73_2(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    day_of = {row[0]: row[1] for row in parents}
    total = 0
    for row in details:
        if row[3] != "D" or row[7] != "Lyceum" or _year(row[2]) != 2025:
            continue
        pledge_day = day_of.get(row[1])
        if pledge_day is None:
            continue
        total += _working_days_after(date.fromisoformat(pledge_day), date.fromisoformat(row[2]))
    return total


def _working_days_after(start: date, end: date) -> int:
    """Count the Monday-to-Friday dates d with start < d <= end, 0 when end <= start."""
    return max(0, _weekdays_up_to(end) - _weekdays_up_to(start))


def _weekdays_up_to(day: date) -> int:
    """Count the Monday-to-Friday dates from a fixed Monday origin up to and including `day`."""
    ordinal = day.toordinal() - date(1, 1, 1).toordinal()
    weeks, rest = divmod(ordinal + 1, 7)
    return weeks * 5 + min(rest, 5)


def _q73_3(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    pledged = {row[0]: row[2] for row in parents}
    halls: dict[int, set[str]] = defaultdict(set)
    for row in details:
        halls[row[1]].add(row[7])
    total = 0
    for pledge, found in halls.items():
        amount = pledged.get(pledge)
        if amount is None:
            continue
        total += amount if len(found) == 1 else -amount
    return total


def _q74_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    visits: dict[tuple[int, int], int] = defaultdict(int)
    for row in details:
        visits[(row[1], _year(row[2]))] += 1
    return sum(row[5] for row in details if row[3] in ("W", "P") and visits[(row[1], _year(row[2]))] <= 2)


def _q74_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    visited: dict[str, set[int]] = defaultdict(set)
    replaced: dict[str, set[int]] = defaultdict(set)
    for row in details:
        if _year(row[2]) not in (2023, 2024):
            continue
        visited[row[7]].add(row[1])
        if row[3] == "P":
            replaced[row[7]].add(row[1])
    count = 0
    for zone in ZONES_74:
        lamps = len(visited[zone])
        if lamps > 0 and 4 * len(replaced[zone]) >= lamps:
            count += 1
    return count


def _q74_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    last: dict[str, str] = {}
    for row in details:
        if row[3] == "P" and _year(row[2]) == 2025:
            zone = row[7]
            if zone not in last or row[2] > last[zone]:
                last[zone] = row[2]
    if len(last) < 2:
        return 0
    days = [date.fromisoformat(value) for value in last.values()]
    return (max(days) - min(days)).days


def _q74_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    held = sum(1 for row in details if row[7] == "Dalton" and row[8] and _year(row[2]) == 2023)
    if held == 0:
        return 0
    replaced = sorted(
        (row for row in details if row[7] == "Dalton" and row[3] == "P" and _year(row[2]) == 2024),
        key=lambda row: (row[2], row[0]),
    )
    return sum(row[5] for row in replaced[:held])
