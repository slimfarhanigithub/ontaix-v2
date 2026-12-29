"""Reference calculations over permission-filtered tuples with ISO calendar dates."""

from calendar import monthrange
from collections import Counter, defaultdict
from datetime import date
from heapq import nlargest, nsmallest


def _first_days(rows, status):
    first = {}
    for _, entity, day, code, _, _, _, _, _ in rows:
        if code == status and (entity not in first or day < first[entity]):
            first[entity] = day
    return {entity: date.fromisoformat(day) for entity, day in first.items()}


def _hold_shares(rows):
    metres, counts = Counter(), Counter()
    held_metres, held_counts = Counter(), Counter()
    for _, _, _, _, length, _, _, house, hold in rows:
        if length > 0:
            metres[house] += length
            counts[house] += 1
            if hold:
                held_metres[house] += length
                held_counts[house] += 1
    return sum(held_metres[house] * counts[house] > held_counts[house] * metres[house] for house in counts)


def _tint_day_costs(rows):
    metres = defaultdict(Counter)
    costs = Counter()
    for _, _, day, process, length, cents, _, house, _ in rows:
        costs[house, day] += cents
        if process == "T":
            metres[house][day] += length

    total = 0
    for house, days in metres.items():
        levels = nlargest(2, set(days.values()))
        total += sum(costs[house, day] for day, length in days.items() if length in levels)
    return total


def _more_interrupted_minutes(rows):
    interrupted, completed = Counter(), Counter()
    for _, order, _, code, minutes, _, _, _, _ in rows:
        if code in ("P", "K"):
            interrupted[order] += minutes
        elif code == "C":
            completed[order] += minutes
    return sum(interrupted[k] > completed[k] for k in interrupted.keys() & completed.keys())


def _completed_next_month(orders, rows):
    first = _first_days(rows, "C")
    total = 0
    for order, request, _, _ in orders:
        if order in first:
            start = date.fromisoformat(request)
            end = first[order]
            if (end.year - start.year) * 12 + end.month - start.month == 1:
                total += 1
    return total


def _regional_overspend(orders, rows):
    minutes, charges = Counter(), Counter()
    for _, order, _, _, duration, cents, _, _, _ in rows:
        minutes[order] += duration
        charges[order] += cents

    regions = defaultdict(list)
    for order, _, authorised, region in orders:
        regions[region].append((-minutes[order], order, charges[order] - authorised))
    return sum(
        max(0, difference) for candidates in regions.values() for _, _, difference in nsmallest(3, candidates)
    )


def _leaks_and_power_faults(rows):
    counts, readings = Counter(), Counter()
    for _, station, _, diagnosis, quantity, _, _, _, _ in rows:
        if diagnosis in ("W", "E"):
            counts[station, diagnosis] += 1
            readings[station, diagnosis] += quantity
    return sum(
        counts[station, "W"] < counts[station, "E"] and readings[station, "W"] > readings[station, "E"]
        for station, diagnosis in counts
        if diagnosis == "W"
    )


def _prairie_months(rows):
    # Each month's balance is its last-week total minus its first-week total.
    balance = Counter()
    for _, _, day, _, readings, _, _, network, _ in rows:
        if network != "Prairie":
            continue
        current = date.fromisoformat(day)
        period = current.year, current.month
        if current.day <= 7:
            balance[period] -= readings
        elif current.day > monthrange(*period)[1] - 7:
            balance[period] += readings
    return sum(delta > 0 for delta in balance.values())


def _failed_adjustments(rows):
    readings = defaultdict(Counter)
    adjustments = Counter()
    for _, station, _, diagnosis, quantity, cents, _, network, _ in rows:
        if diagnosis != "V":
            readings[network][station] += quantity
            adjustments[network, station] += cents

    total = 0
    for network, stations in readings.items():
        # Equal totals occupy separate places before the cutoff is applied.
        cutoff = nlargest(3, stations.values())[-1]
        total += sum(
            adjustments[network, station] for station, quantity in stations.items() if quantity >= cutoff
        )
    return total


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Return one numerical answer for domain d, question i."""
    match d, i:
        case 51, 0:
            return sum(
                metres
                for _, _, _, process, metres, cents, _, house, _ in visible[0]
                if process == "S"
                and house in ("Flax", "Madder")
                and metres > 0
                and 2 * metres <= cents < 5 * metres
            )
        case 51, 1:
            return _hold_shares(visible[0])
        case 51, 2:
            tinted = _first_days(visible[0], "T")
            fixed = _first_days(visible[0], "X")
            return sum(1 <= (fixed[k] - tinted[k]).days <= 3 for k in fixed.keys() & tinted.keys())
        case 51, 3:
            return _tint_day_costs(visible[0])
        case 52, 0:
            return sum(
                cents
                for _, _, _, _, minutes, cents, _, shop, undocumented in visible[1]
                if undocumented and shop in ("Spindle", "Pulley") and 30 <= minutes < 120
            )
        case 52, 1:
            return _more_interrupted_minutes(visible[1])
        case 52, 2:
            return _completed_next_month(*visible)
        case 52, 3:
            return _regional_overspend(*visible)
        case 53, 0:
            return sum(
                1
                for _, _, _, diagnosis, _, cents, _, network, _ in visible[0]
                if diagnosis == "V" and network == "Ridge" and 100 <= cents < 500
            )
        case 53, 1:
            return _leaks_and_power_faults(visible[0])
        case 53, 2:
            return _prairie_months(visible[0])
        case 53, 3:
            return _failed_adjustments(visible[0])
        case _:
            raise ValueError(f"Unknown numerical task ({d}, {i})")
