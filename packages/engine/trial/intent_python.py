"""Independent integer answers for T-001 from already scoped, visible tables."""

from collections import Counter, defaultdict
from datetime import date


def answer(d: int, i: int, visible: tuple[list[tuple], ...]) -> int:
    """Evaluate the original question index. Index four needs unavailable facts."""
    if type(d) is not int or type(i) is not int or i not in range(4):
        raise ValueError("Unknown numerical question")
    if d == 51:
        return _dye(i, visible[-1])
    if d == 52:
        return _maintenance(i, visible[0], visible[-1])
    if d == 53:
        return _weather(i, visible[-1])
    raise ValueError("Unknown numerical question")


def _dye(i: int, rows: list[tuple]) -> int:
    if i == 0:
        return sum(
            cents
            for _, _, _, code, metres, cents, _, house, hold in rows
            if house == "Amber" and code == "T" and 1 <= abs(metres) <= 50 and not hold
        )

    if i == 1:
        madder: dict[int, int] = defaultdict(int)
        lichen: dict[int, int] = defaultdict(int)
        for _, batch, _, code, _, cents, _, house, _ in rows:
            if code == "X" and house == "Madder":
                madder[batch] += cents
            if code == "X" and house == "Lichen":
                lichen[batch] += cents
        return sum(madder[b] > lichen[b] for b in madder.keys() & lichen.keys())

    if i == 2:
        tints: set[tuple[int, int]] = set()
        before_rinses: set[tuple[int, int]] = set()
        for _, batch, day, code, _, _, _, house, _ in rows:
            if house != "Flax":
                continue
            when = date.fromisoformat(day)
            if code == "T":
                tints.add((batch, when.toordinal()))
            if code == "R" and when.day == 1:
                before_rinses.add((batch, when.toordinal() - 1))
        return len({batch for batch, _ in tints & before_rinses})

    # ISO days sort chronologically. Both endpoints apply across all houses.
    held: dict[int, str] = {}
    fixed: dict[int, str] = {}
    for _, batch, day, _, _, _, _, _, hold in rows:
        if hold:
            held[batch] = min(day, held[batch]) if batch in held else day
    for _, batch, day, code, *_ in rows:
        if code == "X" and batch in held and day > held[batch]:
            fixed[batch] = min(day, fixed[batch]) if batch in fixed else day
    balances: dict[tuple[int, str], int] = defaultdict(int)
    for _, batch, day, _, _, cents, _, house, _ in rows:
        if batch in fixed and held[batch] < day <= fixed[batch]:
            balances[batch, house] += cents
    return sum(value for value in balances.values() if value > 0)


def _maintenance(i: int, orders: list[tuple], rows: list[tuple]) -> int:
    if i == 0:
        eligible = {
            order
            for order, _, authorised, region in orders
            if region == "Iron Valley" and authorised >= 25_000
        }
        return sum(
            cents
            for _, order, _, code, _, cents, _, shop, blank in rows
            if order in eligible and code == "C" and shop == "Spindle" and blank
        )

    if i == 1:
        totals: dict[int, dict[str, tuple[int, int]]] = defaultdict(dict)
        for _, order, _, code, minutes, cents, _, shop, _ in rows:
            if code == "C":
                time, charge = totals[order].get(shop, (0, 0))
                totals[order][shop] = time + minutes, charge + cents
        count = 0
        for shops in totals.values():
            if "Spindle" in shops and "Pulley" in shops:
                sm, sc = shops["Spindle"]
                pm, pc = shops["Pulley"]
                if sm > pm and sc < pc:
                    count += 1
        return count

    if i == 2:
        if not orders:
            return 0
        opened = {order: date.fromisoformat(day).toordinal() for order, day, _, _ in orders}
        end = min(opened.values()) + 14
        started: dict[int, int] = {}
        for _, order, day, code, *_ in rows:
            if code == "A":
                start = date.fromisoformat(day).toordinal()
                started[order] = min(start, started.get(order, start))
        return sum(started.get(order) == day + 1 for order, day in opened.items() if day < end)

    charges: dict[int, int] = defaultdict(int)
    for _, order, _, code, _, cents, *_ in rows:
        if code == "C":
            charges[order] += cents
    regional: dict[str, int] = defaultdict(int)
    for order, _, authorised, region in orders:
        regional[region] += charges[order] - authorised
    return sum(value for value in regional.values() if value > 0)


def _weather(i: int, rows: list[tuple]) -> int:
    if i == 0:
        return sum(
            abs(cents)
            for _, _, _, code, _, cents, _, network, _ in rows
            if code == "V" and network in ("Dune", "Prairie") and abs(cents) >= 50
        )

    if i == 1:
        counts: dict[int, Counter[str]] = defaultdict(Counter)
        for _, station, day, *_ in rows:
            counts[station][day] += 1
        checks = 0
        for daily in counts.values():
            # Compare against total / active days by cross multiplication.
            total = daily.total()
            checks += sum(n for n in daily.values() if n * len(daily) > total)
        return checks

    if i == 2:
        day_types: dict[tuple[int, int], set[bool]] = defaultdict(set)
        for _, _, day, code, _, _, _, network, _ in rows:
            if code == "E" and network == "Dune":
                when = date.fromisoformat(day)
                day_types[when.year, when.month].add(when.weekday() < 5)
        return sum(len(kinds) == 2 for kinds in day_types.values())

    net: dict[tuple[int, str], int] = defaultdict(int)
    for _, station, day, _, _, cents, *_ in rows:
        net[station, day] += cents
    peaks: dict[int, int] = {}
    for (station, _), amount in net.items():
        peaks[station] = max(peaks.get(station, 100), amount)
    return sum(peak - 100 for peak in peaks.values())
