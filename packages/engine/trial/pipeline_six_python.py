"""Answers the twelve numeric questions of businesses 51, 52 and 53 in plain Python over the release rows."""

from collections import Counter
from datetime import date

ID = 0
ENTITY = 1
DAY = 2
CODE = 3
QUANTITY = 4
CENTS = 5
NOTE = 6
PLACE = 7
CONDITION = 8

PARENT_ID = 0
PARENT_DAY = 1
PARENT_CENTS = 2
PARENT_REGION = 3

DYE_HOUSES = ("Amber", "Madder", "Lichen", "Flax")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    if domain == 51:
        questions = (_q51_0, _q51_1, _q51_2, _q51_3)
    elif domain == 52:
        questions = (_q52_0, _q52_1, _q52_2, _q52_3)
    elif domain == 53:
        questions = (_q53_0, _q53_1, _q53_2, _q53_3)
    else:
        raise ValueError(f"unknown domain: {domain!r}")
    if type(index) is not int or index < 0 or index >= len(questions):
        raise ValueError(f"unknown index: {index!r}")
    return int(questions[index](visible))


def _q51_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    metres = [
        row[QUANTITY] for row in details if row[PLACE] == "Madder" and row[CODE] == "S" and row[CENTS] < 10000
    ]
    if not metres:
        return 0
    return max(metres)


def _q51_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    fixed: Counter[str] = Counter()
    for row in details:
        if row[CODE] == "X":
            fixed[row[PLACE]] += row[QUANTITY]
    totals = [fixed[house] for house in DYE_HOUSES]
    return max(totals) - min(totals)


def _q51_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    first = date(2026, 4, 1)
    last = date(2026, 6, 30)
    days = set()
    for row in details:
        if row[PLACE] != "Amber" or row[CODE] != "B":
            continue
        day = date.fromisoformat(row[DAY])
        if first <= day <= last and day.weekday() >= 5:
            days.add(day)
    return len(days)


def _q51_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    totals: Counter[int] = Counter()
    for row in details:
        totals[row[ENTITY]] += row[CENTS]
    if not totals:
        return 0
    batch = min(totals, key=lambda batch_id: (-totals[batch_id], batch_id))
    return sum(1 for row in details if row[ENTITY] == batch and row[CONDITION])


def _q52_0(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    first = date(2026, 7, 1)
    last = date(2026, 12, 31)
    cancelled = {row[ENTITY] for row in details if row[CODE] == "K"}
    return sum(
        1
        for parent in parents
        if parent[PARENT_REGION] == "Heath"
        and first <= date.fromisoformat(parent[PARENT_DAY]) <= last
        and parent[PARENT_CENTS] >= 100000
        and parent[PARENT_ID] in cancelled
    )


def _q52_1(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    region_of = {parent[PARENT_ID]: parent[PARENT_REGION] for parent in parents}
    counts = Counter(region_of.get(row[ENTITY]) for row in details if row[CONDITION])
    return counts["Basin"] - counts["Orchard"]


def _q52_2(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    requested = {parent[PARENT_ID]: date.fromisoformat(parent[PARENT_DAY]) for parent in parents}
    count = 0
    for row in details:
        if row[CODE] != "C" or row[ENTITY] not in requested:
            continue
        if (date.fromisoformat(row[DAY]) - requested[row[ENTITY]]).days > 30:
            count += 1
    return count


def _q52_3(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    totals: Counter[str] = Counter()
    for parent in parents:
        totals[parent[PARENT_REGION]] += parent[PARENT_CENTS]
    if not totals:
        return 0
    region = min(totals, key=lambda name: (-totals[name], name))
    orders = {parent[PARENT_ID] for parent in parents if parent[PARENT_REGION] == region}
    return sum(1 for row in details if row[ENTITY] in orders and row[CODE] == "A" and row[CONDITION])


def _q53_0(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    days = {
        date.fromisoformat(row[DAY])
        for row in details
        if row[PLACE] == "Ridge" and row[CODE] == "E" and row[QUANTITY] < 15
    }
    return len(days)


def _q53_1(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    station_days = {
        (row[ENTITY], date.fromisoformat(row[DAY]))
        for row in details
        if row[PLACE] == "Prairie" and row[CODE] != "V"
    }
    counts = Counter(station for station, _day in station_days)
    if not counts:
        return 0
    return max(counts.values())


def _q53_2(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    days = sorted(
        {date.fromisoformat(row[DAY]) for row in details if row[PLACE] == "Marsh" and row[CODE] == "W"}
    )
    longest = 0
    run = 0
    previous = None
    for day in days:
        if previous is not None and (day - previous).days == 1:
            run += 1
        else:
            run = 1
        longest = max(longest, run)
        previous = day
    return longest


def _q53_3(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    holds = Counter(
        date.fromisoformat(row[DAY]) for row in details if row[PLACE] == "Marsh" and row[CONDITION]
    )
    if not holds:
        return 0
    day = min(holds, key=lambda held: (-holds[held], held))
    return sum(row[CENTS] for row in details if date.fromisoformat(row[DAY]) == day and row[CODE] != "V")
