"""Compute the numerical answers from visible rows using only Python."""

from collections import defaultdict, namedtuple
from datetime import date
from operator import attrgetter

_Treatment = namedtuple("_Treatment", "id batch day process metres cents note house hold")
_Order = namedtuple("_Order", "id request authorised region")
_Operation = namedtuple("_Operation", "id order day outcome minutes cents note shop undocumented")
_Check = namedtuple("_Check", "id station day diagnosis readings cents note network exact_hold")


def _group(rows, field):
    key = attrgetter(field)
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def _unique_max(scores):
    if not scores:
        return None
    best = max(scores.values())
    leaders = [key for key, score in scores.items() if score == best]
    return leaders[0] if len(leaders) == 1 else None


def _days(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _dye(i, treatments):
    if i == 0:
        return sum(
            t.cents
            for t in treatments
            if t.process in ("T", "X") and t.house in ("Amber", "Flax") and t.metres >= 40 and not t.hold
        )

    total = 0
    for batch in _group(treatments, "batch").values():
        if i == 1:
            rinsed = {t.house for t in batch if t.process == "R"}
            bleached = {t.house for t in batch if t.process == "B"}
            total += len(rinsed) > len(bleached)
            continue

        tints = [t for t in batch if t.process == "T"]
        if not tints:
            continue
        if i == 2:
            start = min(t.day for t in tints)
            # A rinse blocking the earliest later fix also blocks every later fix.
            fix = min((t.day for t in batch if t.process == "X" and t.day > start), default=None)
            if fix is not None and _days(start, fix) <= 7:
                total += not any(t.process == "R" and start < t.day < fix for t in batch)
        else:
            by_house = _group(tints, "house")
            winner = _unique_max({house: sum(t.metres for t in rows) for house, rows in by_house.items()})
            if winner is not None:
                start = min(t.day for t in by_house[winner])
                total += sum(t.cents for t in batch if t.house == winner and 0 <= _days(start, t.day) < 7)
    return total


def _work(i, orders, operations):
    by_order = _group(operations, "order")
    total = 0
    for order in orders:
        history = by_order.get(order.id, ())
        if i == 1:
            if order.region in ("Iron Valley", "Orchard"):
                completed = {op.shop for op in history if op.outcome == "C"}
                cancelled = {op.shop for op in history if op.outcome == "K"}
                total += len(completed) > len(cancelled)
            continue

        active = [op for op in history if op.day >= order.request]
        if not active:
            continue
        if i == 0:
            if order.region in ("Basin", "Heath") and order.authorised > 0:
                total += sum(
                    op.minutes
                    for op in active
                    if op.shop in ("Spindle", "Pulley") and op.outcome == "C" and op.cents > 0
                )
        elif i == 2:
            first = min((op.day for op in active if op.outcome == "C"), default=None)
            if first is not None:
                total += any(op.outcome in ("A", "P") and op.day < first for op in active)
        else:
            shops = _group(active, "shop")
            lead = min(
                shops,
                key=lambda shop: (
                    -sum(op.minutes for op in shops[shop]),
                    -sum(op.outcome == "C" for op in shops[shop]),
                    shop,
                ),
            )
            if any(op.undocumented for op in shops[lead]):
                total += sum(op.cents for op in active if op.shop != lead)
    return total


def _monitoring(i, checks):
    if i == 0:
        return sum(
            c.readings
            for c in checks
            if c.network in ("Marsh", "Estuary")
            and c.diagnosis in ("D", "L")
            and c.cents < 0
            and not c.exact_hold
        )

    total = 0
    if i == 3:
        for network in _group(checks, "network").values():
            scores = {}
            previous = {}
            for station, rows in _group(network, "station").items():
                by_day = _group(rows, "day")
                if len(by_day) >= 2:
                    prior, latest = sorted(by_day)[-2:]
                    scores[station] = abs(sum(c.cents for c in by_day[latest]))
                    previous[station] = by_day[prior]
            winner = _unique_max(scores)
            if winner is not None:
                total += sum(c.readings for c in previous[winner])
        return total

    for station in _group(checks, "station").values():
        if i == 1:
            drift = {c.day for c in station if c.diagnosis == "D"}
            power = {c.day for c in station if c.diagnosis == "E"}
            total += len(drift) > len(power) > 0
        else:
            by_day = _group(station, "day")
            days = sorted(by_day)
            for day, following in zip(days[:-1], days[1:], strict=True):
                if _days(day, following) <= 7 and all(c.diagnosis == "V" for c in by_day[following]):
                    total += sum(c.diagnosis == "W" for c in by_day[day])
    return total


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Answer indices 0 through 3 in domains 51 through 53."""
    if type(d) is not int or type(i) is not int or d not in (51, 52, 53) or not 0 <= i <= 3:
        raise ValueError(f"Unsupported question ({d}, {i})")
    if d == 52:
        parents, details = visible
        return _work(i, map(_Order._make, parents), map(_Operation._make, details))
    (details,) = visible
    if d == 51:
        return _dye(i, map(_Treatment._make, details))
    return _monitoring(i, map(_Check._make, details))
