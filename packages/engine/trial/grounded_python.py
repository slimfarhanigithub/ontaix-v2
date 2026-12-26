"""In-memory reference calculations for the fabric, maintenance and instrument questions."""

from collections import Counter, defaultdict, namedtuple
from datetime import date

_Treatment = namedtuple("_Treatment", "id batch day code metres cost note house hold")
_Order = namedtuple("_Order", "id day authorised region")
_Operation = namedtuple("_Operation", "id order day code minutes charge note workshop undocumented")
_Check = namedtuple("_Check", "id station day code readings adjustment note network exact_hold")


def _groups(records, key):
    groups = defaultdict(list)
    for record in records:
        groups[key(record)].append(record)
    return groups


def _sum_leaders(candidates):
    """Sum contributions from everyone tied for the highest score in each group."""
    leaders = {}
    for group, score, contribution in candidates:
        if group not in leaders or score > leaders[group][0]:
            leaders[group] = (score, contribution)
        elif score == leaders[group][0]:
            leaders[group] = (score, leaders[group][1] + contribution)
    return sum(total for _, total in leaders.values())


def _fabric(i, treatments):
    records = (_Treatment(*row) for row in treatments)
    if i == 0:
        return sum(
            t.cost
            for t in records
            if t.code == "T" and t.house in ("Amber", "Lichen") and t.metres >= 120 and not t.hold
        )

    if i == 1:
        count = 0
        for batch in _groups(records, lambda t: t.batch).values():
            scoured = [t.metres for t in batch if t.code == "S"]
            bleached = [t.metres for t in batch if t.code == "B"]
            if scoured and bleached and sum(bleached) > sum(scoured):
                count += 1
        return count

    if i == 2:
        count = 0
        for batch in _groups(records, lambda t: t.batch).values():
            last_fixed = max((t.day for t in batch if t.code == "X"), default=None)
            if last_fixed is not None and any(t.code == "R" and t.day > last_fixed for t in batch):
                count += 1
        return count

    candidates = []
    groups = _groups(records, lambda t: (t.house, t.day[:7], t.batch))
    for (house, month, _), batch in groups.items():
        tinted = [t for t in batch if t.code == "T"]
        if tinted:
            metres = sum(t.metres for t in tinted)
            last_tint = max(t.day for t in tinted)
            cost = sum(t.cost for t in batch if t.code == "X" and t.day > last_tint)
            candidates.append(((house, month), metres, cost))
    return _sum_leaders(candidates)


def _maintenance(i, orders, operations):
    parents = (_Order(*row) for row in orders)
    details = (_Operation(*row) for row in operations)
    if i == 0:
        selected = {o.id for o in parents if o.region in ("Iron Valley", "Orchard")}
        return sum(
            op.minutes
            for op in details
            if op.order in selected
            and op.undocumented
            and op.code == "C"
            and op.workshop == "Piston"
            and op.charge > 0
        )

    by_order = _groups(details, lambda op: op.order)
    if i == 1:
        count = 0
        for order in parents:
            if order.region == "Basin":
                ops = by_order[order.id]
                paused = sum(op.minutes for op in ops if op.code == "P" and op.workshop == "Pulley")
                completed = sum(op.minutes for op in ops if op.code == "C" and op.workshop == "Spindle")
                if paused > completed:
                    count += 1
        return count

    if i == 2:
        count = 0
        for order in parents:
            if order.region != "Heath":
                continue
            ops = by_order[order.id]
            cancelled = min((op.day for op in ops if op.code == "K"), default=None)
            completed = min((op.day for op in ops if op.code == "C"), default=None)
            if cancelled is not None and completed is not None:
                if any(op.code == "A" and cancelled < op.day < completed for op in ops):
                    count += 1
        return count

    candidates = []
    for order in parents:
        ops = by_order[order.id]
        completed_ops = [op for op in ops if op.code == "C"]
        if len({op.workshop for op in completed_ops}) < 2:
            continue
        excess = sum(op.charge for op in ops) - order.authorised
        if excess > 0:
            candidates.append((order.region, excess, sum(op.minutes for op in completed_ops)))
    return _sum_leaders(candidates)


def _instruments(i, checks):
    records = (_Check(*row) for row in checks)
    if i == 0:
        return sum(
            c.adjustment
            for c in records
            if c.network in ("Marsh", "Estuary") and c.code == "W" and c.readings >= 10 and c.exact_hold
        )

    if i == 1:
        count = 0
        for station in _groups(records, lambda c: c.station).values():
            diagnoses = Counter(c.code for c in station)
            if diagnoses["L"] > diagnoses["D"] > 0:
                count += 1
        return count

    if i == 2:
        count = 0
        for station in _groups(records, lambda c: c.station).values():
            first = min((c.day for c in station if c.code == "E"), default=None)
            if first is None:
                continue
            fault = date.fromisoformat(first)
            if any(c.code == "V" and 1 <= (date.fromisoformat(c.day) - fault).days <= 7 for c in station):
                count += 1
        return count

    candidates = []
    groups = _groups(records, lambda c: (c.network, c.station))
    for (network, _), station in groups.items():
        days = {c.day for c in station}
        if len(days) >= 2:
            readings = sum(c.readings for c in station)
            last_day = max(days)
            net = sum(c.adjustment for c in station if c.day == last_day)
            candidates.append((network, readings, net))
    return _sum_leaders(candidates)


def answer(d: int, i: int, rows: tuple[list[tuple], ...]) -> int:
    """Return one signed integer. ISO dates sort in calendar order."""
    if d not in (51, 52, 53) or i not in (0, 1, 2, 3):
        raise ValueError(f"Unsupported domain or question index: {d}, {i}")
    if d == 51:
        return _fabric(i, *rows)
    if d == 52:
        return _maintenance(i, *rows)
    return _instruments(i, *rows)
