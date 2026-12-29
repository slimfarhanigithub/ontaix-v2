"""Independent Python calculations over already authorised operation-five rows."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import pairwise


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Return a numeric answer for domain d, question i."""
    if type(d) is not int or d not in (51, 52, 53):
        raise ValueError("Unknown operation-five domain")
    if type(i) is not int or i not in range(4):
        raise ValueError("No numeric answer for this question")
    if d == 51:
        return _textiles(i, visible[0])
    if d == 52:
        return _maintenance(i, visible[0], visible[1])
    return _weather(i, visible[0])


def _textiles(i: int, treatments: list[tuple]) -> int:
    if i == 0:
        return sum(
            metres
            for _, _, _, status, metres, cents, _, house, hold in treatments
            if house in ("Amber", "Flax") and status == "X" and cents >= 500 and not hold
        )

    if i == 1:
        madder: Counter[int] = Counter()
        lichen: Counter[int] = Counter()
        for _, batch, _, _, _, cents, _, house, _ in treatments:
            if house == "Madder":
                madder[batch] += cents
            elif house == "Lichen":
                lichen[batch] += cents
        return sum(lichen[b] > madder[b] for b in madder.keys() & lichen.keys())

    daily: dict[int, Counter[date]] = defaultdict(Counter)
    for _, batch, day, _, _, cents, *_ in treatments:
        daily[batch][date.fromisoformat(day)] += cents

    if i == 2:
        return sum(
            any(day.day == 1 and day - timedelta(days=1) in costs for day in costs)
            for costs in daily.values()
        )

    total = 0
    for costs in daily.values():
        biggest = 0
        for earlier, later in pairwise(sorted(costs)):
            biggest = max(biggest, costs[later] - costs[earlier])
        total += biggest
    return total


def _maintenance(i: int, orders: list[tuple], operations: list[tuple]) -> int:
    if i == 0:
        return sum(
            cents
            for _, _, _, code, minutes, cents, _, shop, undocumented in operations
            if shop == "Pulley" and code in ("A", "P") and undocumented and 30 <= minutes < 90
        )

    if i == 1:
        completed = {order for _, order, _, code, *_ in operations if code == "C"}
        totals = dict.fromkeys(("Iron Valley", "Basin", "Orchard", "Heath"), 0)
        for order, _, authorised, region in orders:
            if order in completed:
                totals[region] += authorised
        return max(totals.values()) - min(totals.values())

    if i == 2:
        weekend_excess: Counter[tuple[int, int]] = Counter()
        for _, _, day, _, minutes, _, _, shop, _ in operations:
            if shop == "Spindle":
                year, week, weekday = date.fromisoformat(day).isocalendar()
                weekend_excess[year, week] += minutes if weekday >= 6 else -minutes
        return sum(difference > 0 for difference in weekend_excess.values())

    piston: set[int] = set()
    charges: Counter[int] = Counter()
    for _, order, _, code, _, cents, _, shop, _ in operations:
        if code == "C":
            charges[order] += cents
            if shop == "Piston":
                piston.add(order)
    return sum(max(0, charges[order] - authorised) for order, _, authorised, _ in orders if order in piston)


def _weather(i: int, checks: list[tuple]) -> int:
    if i == 0:
        return sum(
            1
            for _, _, _, _, _, cents, _, network, hold in checks
            if network in ("Dune", "Estuary") and cents <= -100 and not hold
        )

    if i == 1:
        balance: Counter[int] = Counter()
        for _, station, _, diagnosis, *_ in checks:
            if diagnosis in ("L", "E"):
                balance[station] += 1
            elif diagnosis == "V":
                balance[station] -= 1
        return sum(value > 0 for value in balance.values())

    if i == 2:
        return len(
            {
                (station, day)
                for _, station, day, diagnosis, *_ in checks
                if diagnosis in ("D", "W") and date.fromisoformat(day).weekday() >= 5
            }
        )

    monthly: Counter[tuple[int, str]] = Counter()
    for _, station, day, _, _, cents, _, _, hold in checks:
        if not hold:
            monthly[station, day[:7]] += cents
    return sum(max(0, -net - 500) for net in monthly.values())
