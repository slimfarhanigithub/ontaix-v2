"""Reference answers for the numeric questions of businesses 51, 52 and 53, computed in plain Python.

A detail row is ``(id, entity_id, day, code, quantity, cents, note, place, condition)``.
A parent row of business 52 is ``(work_order_id, request_day, authorised_cents, service_region)``.
Every function reads only its rows and returns an ``int`` that does not depend on row order.
"""

from __future__ import annotations

from datetime import date
from itertools import pairwise

DYE_HOUSES = ("Amber", "Madder", "Lichen", "Flax")
SERVICE_REGIONS = ("Basin", "Heath", "Iron Valley", "Orchard")

ENTITY = 1
DAY = 2
CODE = 3
QUANTITY = 4
CENTS = 5
PLACE = 7
CONDITION = 8

PARENT_ID = 0
PARENT_DAY = 1
PARENT_CENTS = 2
PARENT_REGION = 3


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    """Return the answer of one question of one business on the given visible rows."""
    handlers = _HANDLERS.get(domain)
    if handlers is None:
        raise ValueError(f"unknown domain: {domain!r}")
    if type(index) is not int or not 0 <= index < len(handlers):
        raise ValueError(f"unknown index for domain {domain}: {index!r}")
    return int(handlers[index](visible))


def _day(text: str) -> date:
    """Parse an ISO day."""
    return date.fromisoformat(text)


def _in_range(text: str, first: date, last: date) -> bool:
    """Tell whether a day lies between two days, both included."""
    return first <= _day(text) <= last


def _d51_q0(visible: tuple[list[tuple], ...]) -> int:
    """Count distinct batches with a Fixed Flax treatment in spring 2026 over 120 metres."""
    (details,) = visible
    first, last = date(2026, 3, 1), date(2026, 5, 31)
    batches = {
        row[ENTITY]
        for row in details
        if row[CODE] == "X"
        and row[PLACE] == "Flax"
        and row[QUANTITY] > 120
        and _in_range(row[DAY], first, last)
    }
    return len(batches)


def _d51_q1(visible: tuple[list[tuple], ...]) -> int:
    """Return the largest per-house change of Tinted metres from 2025 to 2026."""
    (details,) = visible
    change = {house: 0 for house in DYE_HOUSES}
    for row in details:
        if row[CODE] != "T" or row[PLACE] not in change:
            continue
        year = _day(row[DAY]).year
        if year == 2026:
            change[row[PLACE]] += row[QUANTITY]
        elif year == 2025:
            change[row[PLACE]] -= row[QUANTITY]
    return max(change.values())


def _d51_q2(visible: tuple[list[tuple], ...]) -> int:
    """Return the longest gap in days between consecutive Madder treatment days of 2025."""
    (details,) = visible
    first, last = date(2025, 1, 1), date(2025, 12, 31)
    days = sorted(
        {_day(row[DAY]) for row in details if row[PLACE] == "Madder" and _in_range(row[DAY], first, last)}
    )
    gaps = [(later - earlier).days for earlier, later in pairwise(days)]
    return max(gaps, default=0)


def _d51_q3(visible: tuple[list[tuple], ...]) -> int:
    """Sum the hold-instruction dye cost of the batch with the most Scoured metres."""
    (details,) = visible
    scoured: dict[int, int] = {}
    for row in details:
        if row[CODE] == "S":
            scoured[row[ENTITY]] = scoured.get(row[ENTITY], 0) + row[QUANTITY]
    if not scoured:
        return 0
    batch = min(scoured, key=lambda key: (-scoured[key], key))
    return sum(row[CENTS] for row in details if row[ENTITY] == batch and row[CONDITION] is True)


def _d52_q0(visible: tuple[list[tuple], ...]) -> int:
    """Return the most labour minutes of a paused Piston operation in late 2026 charged at most 15,000."""
    _parents, details = visible
    first, last = date(2026, 7, 1), date(2026, 12, 31)
    minutes = [
        row[QUANTITY]
        for row in details
        if row[PLACE] == "Piston"
        and row[CODE] == "P"
        and row[CENTS] <= 15000
        and _in_range(row[DAY], first, last)
    ]
    return max(minutes, default=0)


def _d52_q1(visible: tuple[list[tuple], ...]) -> int:
    """Count regions whose completed charges exceed their authorised amounts."""
    parents, details = visible
    region_of = {row[PARENT_ID]: row[PARENT_REGION] for row in parents}
    authorised = {region: 0 for region in SERVICE_REGIONS}
    charged = {region: 0 for region in SERVICE_REGIONS}
    for row in parents:
        if row[PARENT_REGION] in authorised:
            authorised[row[PARENT_REGION]] += row[PARENT_CENTS]
    for row in details:
        region = region_of.get(row[ENTITY])
        if row[CODE] == "C" and region in charged:
            charged[region] += row[CENTS]
    return sum(1 for region in SERVICE_REGIONS if charged[region] > authorised[region])


def _d52_q2(visible: tuple[list[tuple], ...]) -> int:
    """Return the largest signed day count from opening to a completed operation on a Heath work order."""
    parents, details = visible
    opened = {row[PARENT_ID]: _day(row[PARENT_DAY]) for row in parents if row[PARENT_REGION] == "Heath"}
    spans = [
        (_day(row[DAY]) - opened[row[ENTITY]]).days
        for row in details
        if row[CODE] == "C" and row[ENTITY] in opened
    ]
    return max(spans, default=0)


def _d52_q3(visible: tuple[list[tuple], ...]) -> int:
    """Count queued or paused operations above the mean labour of the top 2026 authorised region."""
    parents, details = visible
    totals = {region: 0 for region in SERVICE_REGIONS}
    for row in parents:
        if row[PARENT_REGION] in totals and _day(row[PARENT_DAY]).year == 2026:
            totals[row[PARENT_REGION]] += row[PARENT_CENTS]
    region = min(SERVICE_REGIONS, key=lambda name: (-totals[name], name))
    orders = {row[PARENT_ID] for row in parents if row[PARENT_REGION] == region}
    operations = [row for row in details if row[ENTITY] in orders]
    if not operations:
        return 0
    count = len(operations)
    total = sum(row[QUANTITY] for row in operations)
    return sum(1 for row in operations if row[CODE] in ("Q", "P") and row[QUANTITY] * count > total)


def _d53_q0(visible: tuple[list[tuple], ...]) -> int:
    """Count distinct Estuary stations with a Passed check adjusted by -2,500 cents or lower."""
    (details,) = visible
    stations = {
        row[ENTITY] for row in details if row[PLACE] == "Estuary" and row[CODE] == "V" and row[CENTS] <= -2500
    }
    return len(stations)


def _d53_q1(visible: tuple[list[tuple], ...]) -> int:
    """Return the net Power fault adjustment of Marsh minus that of Dune."""
    (details,) = visible
    marsh = sum(row[CENTS] for row in details if row[CODE] == "E" and row[PLACE] == "Marsh")
    dune = sum(row[CENTS] for row in details if row[CODE] == "E" and row[PLACE] == "Dune")
    return marsh - dune


def _d53_q2(visible: tuple[list[tuple], ...]) -> int:
    """Count distinct weekdays of late 2025 with a Prairie Drift check."""
    (details,) = visible
    first, last = date(2025, 10, 1), date(2025, 12, 31)
    days = {
        _day(row[DAY])
        for row in details
        if row[PLACE] == "Prairie" and row[CODE] == "D" and _in_range(row[DAY], first, last)
    }
    return sum(1 for day in days if day.weekday() < 5)


def _d53_q3(visible: tuple[list[tuple], ...]) -> int:
    """Sum the unmarked readings of the station with the most exact hold markers."""
    (details,) = visible
    marked: dict[int, int] = {}
    for row in details:
        if row[CONDITION] is True:
            marked[row[ENTITY]] = marked.get(row[ENTITY], 0) + 1
    if not marked:
        return 0
    station = min(marked, key=lambda key: (-marked[key], key))
    return sum(row[QUANTITY] for row in details if row[ENTITY] == station and row[CONDITION] is not True)


_HANDLERS: dict[int, tuple] = {
    51: (_d51_q0, _d51_q1, _d51_q2, _d51_q3),
    52: (_d52_q0, _d52_q1, _d52_q2, _d52_q3),
    53: (_d53_q0, _d53_q1, _d53_q2, _d53_q3),
}
