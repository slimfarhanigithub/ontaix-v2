"""Pure Python group comparisons on already scoped synthetic populations."""

from collections import Counter, defaultdict


def _kilns(steps):
    rejected = set()
    reworked = set()
    flagged = Counter()
    variances = defaultdict(list)
    tiles = Counter()
    for _, lot, day, stage, quantity, cents, _, kiln, flag in steps:
        if stage == "R":
            rejected.add(lot)
        if stage == "W":
            reworked.add(lot)
        if flag:
            flagged[lot] += 1
        variances[kiln, day].append(cents)
        tiles[kiln, day, stage] += quantity

    return (
        len(rejected - reworked),
        sum(sum(group) < 0 and max(group) > 0 for group in variances.values()),
        len({kiln for kiln, day in variances if tiles[kiln, day, "F"] > tiles[kiln, day, "D"]}),
        sum(n >= 2 for n in flagged.values()),
    )


def _consignments(parents, entries):
    quays = defaultdict(set)
    tolls = Counter()
    crates = Counter()
    for _, key, _, action, quantity, cents, _, quay, _ in entries:
        quays[key].add(quay)
        tolls[key] += cents
        crates[key, action] += quantity

    both_total = above_count = loaded_total = empty_count = 0
    for key, _, retainer, _ in parents:
        if {"Sable", "Thistle"} <= quays[key]:
            both_total += retainer
        if tolls[key] > retainer:
            above_count += 1
        if crates[key, "L"] > crates[key, "R"]:
            loaded_total += retainer
        if not quays[key]:
            empty_count += 1
    return both_total, above_count, loaded_total, empty_count


def _rentals(sessions):
    markers = defaultdict(set)
    minutes = Counter()
    categories = defaultdict(set)
    relocations = Counter()
    for _, bike, day, category, duration, _, _, station, flag in sessions:
        markers[bike, station].add(flag)
        categories[bike, day].add(category)
        if category == "H":
            minutes[day, station] += duration
        if category == "R":
            relocations[station, day] += 1

    days = {day for _, day in categories}
    return (
        len({bike for (bike, _), flags in markers.items() if flags == {True, False}}),
        sum(minutes[day, "Forum"] > minutes[day, "Park"] for day in days),
        len({bike for (bike, _), codes in categories.items() if {"S", "T"} <= codes}),
        sum(n > 1 for n in relocations.values()),
    )


def answer(d: int, i: int, visible: tuple) -> int:
    """Return one of four comparisons for release 38, 39 or 40."""
    domains = {38: _kilns, 39: _consignments, 40: _rentals}
    if d not in domains or i not in range(4):
        raise ValueError(f"Unknown comparison ({d}, {i})")
    return domains[d](*visible)[i]
