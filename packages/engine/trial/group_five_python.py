"""Integer answers for the authorized Group Five rows in release column order."""

from collections import Counter, defaultdict


def _first_later_totals(anchors, events):
    """Sum events per entity on its first event day after its earliest anchor."""
    first = {}
    for entity, day in anchors:
        first[entity] = min(first.get(entity, day), day)

    selected = {}
    totals = {}
    for entity, day, value in events:
        if entity not in first or day <= first[entity]:
            continue
        if entity not in selected or day < selected[entity]:
            selected[entity] = day
            totals[entity] = value
        elif day == selected[entity]:
            totals[entity] += value
    return totals


def _kilns(i, steps):
    if i == 0:
        return sum(
            tiles
            for _, _, _, stage, tiles, variance, _, kiln, blank in steps
            if stage in ("F", "G") and kiln == "Indigo" and blank and variance < 0
        )
    if i == 1:
        glazed = defaultdict(set)
        for _, lot, day, stage, _, _, _, kiln, _ in steps:
            if stage == "G":
                glazed[lot, day].add(kiln)
        return len({lot for (lot, _), kilns in glazed.items() if len(kilns) >= 2})
    if i == 2:
        excess = Counter()
        for _, _, day, stage, tiles, _, _, kiln, _ in steps:
            if stage == "F":
                excess[kiln, day] += tiles
            elif stage == "D":
                excess[kiln, day] -= tiles
        return sum(value > 0 for value in excess.values())

    rejected = ((lot, day) for _, lot, day, stage, *_ in steps if stage == "R")
    reworked = ((lot, day, variance) for _, lot, day, stage, _, variance, *_ in steps if stage == "W")
    return sum(_first_later_totals(rejected, reworked).values())


def _consignments(i, parents, entries):
    if i == 0:
        booked = {cid: day for cid, day, _, _ in parents}
        return sum(
            toll
            for _, cid, day, action, _, toll, _, quay, hold in entries
            if action == "L" and quay in ("Sable", "Thistle") and not hold and day == booked[cid]
        )
    if i == 1:
        inspected = defaultdict(Counter)
        for _, cid, _, action, crates, _, _, quay, _ in entries:
            if action == "I":
                inspected[cid][quay] += crates
        return sum(
            counts["Spruce"] > counts["Sable"]
            for counts in inspected.values()
            if "Spruce" in counts and "Sable" in counts
        )
    if i == 2:
        actions = defaultdict(set)
        for _, _, day, action, _, _, _, quay, _ in entries:
            actions[day, quay].add(action)
        qualified = Counter(day for (day, _), codes in actions.items() if {"A", "R"} <= codes)
        return sum(count >= 2 for count in qualified.values())

    held = ((cid, day) for _, cid, day, *_, hold in entries if hold)
    released = ((cid, day, crates) for _, cid, day, action, crates, *_ in entries if action == "R")
    totals = _first_later_totals(held, released)
    return sum(
        retainer
        for cid, _, retainer, district in parents
        if district in ("Delta", "North Shore") and totals.get(cid, 0) >= 10
    )


def _rentals(i, sessions):
    if i == 0:
        return sum(
            minutes
            for _, _, _, code, minutes, balance, _, station, hold in sessions
            if code == "H" and station in ("Old Mill", "Park") and minutes >= 20 and balance > 0 and not hold
        )
    if i == 1:
        hired = {(bike, day) for _, bike, day, code, *_ in sessions if code == "H"}
        serviced = {(bike, day) for _, bike, day, code, *_ in sessions if code == "S"}
        return len({bike for bike, _ in hired & serviced})
    if i == 2:
        net = Counter()
        positive_hires = set()
        for _, _, day, code, _, balance, _, station, _ in sessions:
            net[station, day] += balance
            if code == "H" and balance > 0:
                positive_hires.add((station, day))
        return sum(net[key] < 0 for key in positive_hires)

    minutes_by_bike = defaultdict(Counter)
    hired_at = defaultdict(set)
    relocated = set()
    for _, bike, day, code, minutes, _, _, station, _ in sessions:
        if code == "H":
            minutes_by_bike[bike][station] += minutes
            hired_at[bike, day].add(station)
        elif code == "R":
            relocated.add((bike, day, station))
    leaders = {}
    for bike, minutes in minutes_by_bike.items():
        top = minutes.most_common(2)
        if len(top) == 1 or top[0][1] > top[1][1]:
            leaders[bike] = top[0][0]
    return len(
        {
            bike
            for bike, day, station in relocated
            if leaders.get(bike) == station and hired_at[bike, day] - {station}
        }
    )


def answer(d: int, i: int, visible: tuple) -> int:
    """Use only the supplied rows. Domain 39 receives parents before entries."""
    if type(d) is not int or type(i) is not int or d not in (38, 39, 40) or i not in range(4):
        raise ValueError(f"Unsupported domain or question index: {d!r}, {i!r}")
    return {38: _kilns, 39: _consignments, 40: _rentals}[d](i, *visible)
