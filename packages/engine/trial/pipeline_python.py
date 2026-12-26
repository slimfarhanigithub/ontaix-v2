"""Pure Python answers for the twelve measurable questions on scoped histories."""

from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date
from typing import NamedTuple


class _Event(NamedTuple):
    entity: int
    day: int
    code: str
    units: int
    cents: int
    note: str | None
    area: str
    flag: bool


def _ordinal(day: str) -> int:
    return date.fromisoformat(day).toordinal()


def _by_entity(events: list[_Event]) -> dict[int, list[_Event]]:
    histories: dict[int, list[_Event]] = defaultdict(list)
    for event in events:
        histories[event.entity].append(event)
    return histories


def _sole_leader(events: Iterable[_Event]) -> str | None:
    """Return the one area with the most distinct active days, if there is one."""
    days: dict[str, set[int]] = defaultdict(set)
    for event in events:
        days[event.area].add(event.day)
    most = max(map(len, days.values()), default=0)
    leaders = [area for area, active in days.items() if len(active) == most]
    return leaders[0] if len(leaders) == 1 else None


def _textiles(i: int, events: list[_Event]) -> int:
    if i == 0:
        return sum(e.units // 25 for e in events if e.code == "X" and e.units > 0)
    if i == 1:
        return sum(_sole_leader(batch) == "Lichen" for batch in _by_entity(events).values())
    if i == 2:
        tints = {(e.entity, e.area, e.day) for e in events if e.code == "T"}
        return len({e.entity for e in events if e.code == "R" and (e.entity, e.area, e.day - 1) in tints})

    metres = 0
    for batch in _by_entity(events).values():
        hold = min((e.day for e in batch if e.flag), default=None)
        if hold is None:
            continue
        fixes = [e for e in batch if e.code == "X" and e.day > hold]
        if fixes:
            first = min(e.day for e in fixes)
            metres += sum(e.units for e in fixes if e.day == first)
    return metres


def _maintenance(i: int, parents: list[tuple], events: list[_Event]) -> int:
    if i == 0:
        return sum((e.cents < 0) != (e.units < 0) for e in events)

    orders = _by_entity(events)
    if i == 1:
        idle = dict.fromkeys(("Iron Valley", "Basin", "Orchard", "Heath"), 0)
        for key, _, _, region in parents:
            if key not in orders:
                idle[region] += 1
        return max(idle.values()) - min(idle.values())
    if i == 2:
        count = 0
        for key, request, _, _ in parents:
            start = _ordinal(request)
            completions = (e.day for e in orders.get(key, []) if e.code == "C" and e.day >= start)
            first = min(completions, default=None)
            if first is not None and first - start >= 7:
                count += 1
        return count

    count = 0
    for history in orders.values():
        leader = _sole_leader(e for e in history if e.code == "A")
        if leader is not None and any(e.code == "C" and e.area != leader for e in history):
            count += 1
    return count


def _weather(i: int, events: list[_Event]) -> int:
    if i == 0:
        return sum(max(0, e.cents - 500) for e in events if e.note == "HOLD")
    if i == 1:
        diagnoses = Counter(frozenset(e.code for e in station) for station in _by_entity(events).values())
        return sum(n * (n - 1) // 2 for n in diagnoses.values())
    if i == 2:
        leaks = {(e.entity, e.day) for e in events if e.code == "W"}
        return len({day for station, day in leaks if (station, day - 1) in leaks})

    totals: dict[str, Counter[int]] = defaultdict(Counter)
    for event in events:
        totals[event.area][event.entity] += event.cents
    peaks = {area: max(net.values()) for area, net in totals.items()}
    return sum(e.code == "D" and totals[e.area][e.entity] == peaks[e.area] for e in events)


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate an answerable question using only the supplied visible rows."""
    if type(d) is not int or d not in (51, 52, 53) or type(i) is not int or i not in range(4):
        raise ValueError("Unknown pipeline question")
    events = [
        _Event(key, _ordinal(day), code, units, cents, note, area, flag)
        for _, key, day, code, units, cents, note, area, flag in visible[-1]
    ]
    if d == 51:
        return _textiles(i, events)
    if d == 52:
        return _maintenance(i, visible[0], events)
    return _weather(i, events)
