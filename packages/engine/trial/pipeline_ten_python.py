"""Reference answers of the sixth multistage study, computed in plain Python over the visible rows."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from itertools import combinations

ID = 0
ENTITY = 1
DAY = 2
CODE = 3
QUANTITY = 4
CENTS = 5
NOTE = 6
PLACE = 7
CONDITION = 8

STAY_ID = 0
STAY_PREPAID = 2
STAY_SUBURB = 3

SUBURBS = ("Ashgrove", "Kingsmead", "Redhill", "Thornbury")
KENNELS = ("Birch", "Hazel", "Rowan")
DISTRICTS = ("Tannery", "Chapel", "Market", "Foundry", "Mill")


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the whole-number answer of one question of one business on the visible rows."""
    handlers = {
        (60, 0): _oven_underbaked_euros,
        (60, 1): _oven_millet_above_spelt,
        (60, 2): _oven_discarded_after_scorched,
        (60, 3): _oven_underbaked_on_barley_scorched_days,
        (61, 0): _kennel_quarter_of_prepaid,
        (61, 1): _kennel_suburb_maxima,
        (61, 2): _kennel_three_months,
        (61, 3): _kennel_first_in_rowan,
        (62, 0): _cleaning_capped_panes,
        (62, 1): _cleaning_district_pairs,
        (62, 2): _cleaning_make_up_rounds,
        (62, 3): _cleaning_after_busiest_rain_day,
    }
    handler = handlers.get((domain, index))
    if handler is None:
        raise ValueError(f"unknown question: domain {domain}, index {index}")
    return int(handler(visible))


def _day(text: str) -> date:
    return date.fromisoformat(text)


def _oven_underbaked_euros(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    return sum(
        row[CENTS] // 100
        for row in details
        if row[CODE] == "U" and row[PLACE] in ("Barley", "Millet") and row[QUANTITY] >= 10
    )


def _oven_millet_above_spelt(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    millet_min: dict[int, int] = {}
    spelt_max: dict[int, int] = {}
    for row in details:
        oven, loaves = row[ENTITY], row[QUANTITY]
        if row[PLACE] == "Millet":
            millet_min[oven] = min(millet_min.get(oven, loaves), loaves)
        elif row[PLACE] == "Spelt":
            spelt_max[oven] = max(spelt_max.get(oven, loaves), loaves)
    return sum(1 for oven in millet_min.keys() & spelt_max.keys() if millet_min[oven] > spelt_max[oven])


def _oven_discarded_after_scorched(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    scorched: dict[int, set[date]] = defaultdict(set)
    for row in details:
        if row[CODE] == "S":
            scorched[row[ENTITY]].add(_day(row[DAY]))
    count = 0
    for row in details:
        if row[CODE] != "D":
            continue
        day = _day(row[DAY])
        days = scorched.get(row[ENTITY], set())
        if any((day - earlier).days in (1, 2, 3) for earlier in days):
            count += 1
    return count


def _oven_underbaked_on_barley_scorched_days(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    days = {row[DAY] for row in details if row[PLACE] == "Barley" and row[CODE] == "S"}
    return sum(
        row[QUANTITY]
        for row in details
        if row[CODE] == "U" and row[PLACE] in ("Spelt", "Millet", "Emmer") and row[DAY] in days
    )


def _kennel_quarter_of_prepaid(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    prepaid = {stay[STAY_ID]: stay[STAY_PREPAID] for stay in parents}
    return sum(
        row[CENTS]
        for row in details
        if row[CODE] in ("W", "G")
        and row[PLACE] in ("Birch", "Hazel")
        and row[ENTITY] in prepaid
        and 4 * row[CENTS] >= prepaid[row[ENTITY]]
    )


def _kennel_suburb_maxima(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    suburb_of = {stay[STAY_ID]: stay[STAY_SUBURB] for stay in parents}
    grid = {(suburb, kennel): 0 for suburb in SUBURBS for kennel in KENNELS}
    for row in details:
        suburb = suburb_of.get(row[ENTITY])
        if row[CODE] == "W" and (suburb, row[PLACE]) in grid:
            grid[(suburb, row[PLACE])] += row[QUANTITY]
    return sum(max(grid[(suburb, kennel)] for kennel in KENNELS) for suburb in SUBURBS)


def _kennel_three_months(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    stays = {stay[STAY_ID] for stay in parents}
    months: dict[int, set[tuple[int, int]]] = defaultdict(set)
    for row in details:
        if row[ENTITY] in stays:
            day = _day(row[DAY])
            months[row[ENTITY]].add((day.year, day.month))
    return sum(1 for seen in months.values() if len(seen) >= 3)


def _kennel_first_in_rowan(visible: tuple[list[tuple], ...]) -> int:
    parents, details = visible
    stays = {stay[STAY_ID] for stay in parents}
    visits: dict[int, list[tuple]] = defaultdict(list)
    for row in details:
        if row[ENTITY] in stays:
            visits[row[ENTITY]].append(row)
    count = 0
    for rows in visits.values():
        first = min(rows, key=lambda row: (_day(row[DAY]), row[ID]))
        if first[PLACE] != "Rowan":
            continue
        if any(row[ID] != first[ID] and row[PLACE] != "Rowan" for row in rows):
            count += 1
    return count


def _cleaning_capped_panes(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    return sum(
        min(row[QUANTITY], 60)
        for row in details
        if row[CODE] == "C" and row[PLACE] in ("Tannery", "Chapel") and not row[CONDITION]
    )


def _cleaning_district_pairs(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    rounds = dict.fromkeys(DISTRICTS, 0)
    cents = dict.fromkeys(DISTRICTS, 0)
    for row in details:
        if row[CODE] == "C" and row[PLACE] in rounds:
            rounds[row[PLACE]] += 1
            cents[row[PLACE]] += row[CENTS]
    count = 0
    for first, second in combinations(DISTRICTS, 2):
        if rounds[first] == rounds[second] or cents[first] == cents[second]:
            continue
        if (rounds[first] > rounds[second]) == (cents[first] > cents[second]):
            count += 1
    return count


def _cleaning_make_up_rounds(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    rained: dict[int, set[date]] = defaultdict(set)
    for row in details:
        if row[CODE] == "R":
            rained[row[ENTITY]].add(_day(row[DAY]))
    count = 0
    for row in details:
        if row[CODE] != "C":
            continue
        day = _day(row[DAY])
        if any(1 <= (day - earlier).days <= 7 for earlier in rained.get(row[ENTITY], set())):
            count += 1
    return count


def _cleaning_after_busiest_rain_day(visible: tuple[list[tuple], ...]) -> int:
    (details,) = visible
    per_day: dict[date, int] = defaultdict(int)
    for row in details:
        if row[CODE] == "R":
            per_day[_day(row[DAY])] += 1
    if not per_day:
        return 0
    busiest = min(per_day, key=lambda day: (-per_day[day], day))
    buildings = {row[ENTITY] for row in details if row[CODE] == "R" and _day(row[DAY]) == busiest}
    return sum(
        row[QUANTITY]
        for row in details
        if row[CODE] == "C" and row[ENTITY] in buildings and _day(row[DAY]) > busiest
    )
