"""Integer answers from the raw rows, independent of derived note flags."""

from collections import defaultdict
from datetime import date
from typing import NamedTuple


class Treatment(NamedTuple):
    id: int
    batch: int
    day: str
    process: str
    metres: int
    cost: int
    note: str | None
    house: str

    def held(self):
        return "HOLD" in (self.note or "").split("\n")


class Operation(NamedTuple):
    id: int
    order: int
    day: str
    outcome: str
    minutes: int
    charge: int
    note: str | None
    workshop: str


class Check(NamedTuple):
    id: int
    station: int
    day: str
    diagnosis: str
    readings: int
    adjustment: int
    note: str | None
    network: str


def _days(start, end):
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _fabric(i, events):
    treatments = (Treatment(*row[:8]) for row in events)
    if i == 0:
        return sum(
            t.metres
            for t in treatments
            if t.process == "B" and t.house in ("Amber", "Lichen") and t.held() and t.cost > 0
        )
    if i == 1:
        balance = defaultdict(int)
        for t in treatments:
            if t.process == "R":
                balance[t.batch] += (t.house == "Lichen") - (t.house == "Flax")
        return sum(n > 0 for n in balance.values())

    houses = ("Amber",) if i == 2 else ("Madder", "Flax")
    batches = defaultdict(list)
    for t in treatments:
        if t.house in houses:
            batches[t.batch].append(t)

    total = 0
    for batch in batches.values():
        if i == 2:
            start = min((t.day for t in batch if t.process == "S"), default=None)
            if start is not None:
                end = min((t.day for t in batch if t.process == "T" and t.day > start), default=None)
                if end is not None:
                    total += _days(start, end)
            continue

        # One interval per batch across both houses. Keep all endpoint ties.
        start = max((t.day for t in batch if t.process == "T" and t.held()), default=None)
        if start is None:
            continue
        end = min((t.day for t in batch if t.process == "X" and t.day > start), default=None)
        if end is None:
            continue
        interval = [t for t in batch if start <= t.day <= end]
        cost = sum(t.cost for t in interval)
        rinsed = {t.house for t in interval if t.process == "R"}
        if cost > 0 and len(rinsed) == 2:
            total += cost
    return total


def _maintenance(i, parents, events):
    by_order = defaultdict(list)
    for row in events:
        op = Operation(*row[:8])
        by_order[op.order].append(op)

    total = 0
    for order, request, authorised, region in parents:
        ops = by_order.get(order, ())
        if i == 0 and region in ("Basin", "Heath"):
            total += sum(
                op.charge
                for op in ops
                if op.workshop == "Pulley"
                and op.outcome == "C"
                and op.minutes >= 45
                and not (op.note or "").strip(" \t")
            )
        elif i == 1 and region == "Iron Valley":
            completed = {op.workshop for op in ops if op.outcome == "C"}
            cancelled = {op.workshop for op in ops if op.outcome == "K"}
            total += len(completed) > len(cancelled)
        elif i == 2 and region == "Orchard":
            first = min((op.day for op in ops if op.workshop == "Spindle"), default=None)
            if first is not None:
                total += _days(request, first)
        elif i == 3 and region in ("Basin", "Orchard"):
            # One authorisation per order, all charges on its last eligible day.
            days = defaultdict(list)
            for op in ops:
                if op.workshop in ("Pulley", "Piston"):
                    days[op.day].append(op)
            if len(days) < 2:
                continue
            latest = days[max(days)]
            outcomes = {op.outcome for op in latest}
            if "C" in outcomes and outcomes.isdisjoint({"P", "K"}):
                total += authorised - sum(op.charge for op in latest)
    return total


def _instruments(i, events):
    checks = (Check(*row[:8]) for row in events)
    if i == 0:
        return sum(
            c.readings
            for c in checks
            if c.network in ("Dune", "Estuary")
            and c.diagnosis in ("D", "L")
            and c.readings >= 12
            and c.adjustment < 0
        )
    if i == 1:
        passed, faults = set(), set()
        for c in checks:
            if c.network == "Marsh":
                if c.diagnosis == "V":
                    passed.add((c.station, c.day))
                elif c.diagnosis == "E":
                    faults.add((c.station, c.day))
        return len({station for station, day in passed & faults})
    if i == 2:
        dates = {c.day for c in checks if c.network == "Ridge" and c.diagnosis == "W"}
        return _days(min(dates), max(dates)) if len(dates) >= 2 else 0

    stations = defaultdict(list)
    for c in checks:
        if c.network in ("Prairie", "Dune"):
            stations[c.station].append(c)
    total = 0
    for station in stations.values():
        hold = min((c.day for c in station if c.note == "HOLD"), default=None)
        if hold is None:
            continue
        day = min((c.day for c in station if c.diagnosis == "V" and c.day > hold), default=None)
        if day is not None:
            # Apply the sign test once per station after pooling the whole day.
            amount = sum(c.adjustment for c in station if c.day == day)
            if amount < 0:
                total += amount
    return total


def answer(d: int, i: int, rows: tuple) -> int:
    if type(i) is not int or i not in range(4) or type(d) is not int:
        raise ValueError((d, i))
    if d == 51:
        return _fabric(i, *rows)
    if d == 52:
        return _maintenance(i, *rows)
    if d == 53:
        return _instruments(i, *rows)
    raise ValueError((d, i))
