"""Integer answers from the already scoped rows of the three releases."""

from collections import Counter, defaultdict
from itertools import groupby, pairwise
from operator import itemgetter


def _histories(events):
    """Yield each entity's rows in ascending day and event ID order."""
    ordered = sorted(events, key=itemgetter(1, 2, 0))
    for _, history in groupby(ordered, key=itemgetter(1)):
        yield history


def answer(d: int, i: int, rows: tuple) -> int:
    """Answer one numerical question. Index 4 needs data outside each release."""
    if d == 38:
        (steps,) = rows
        if i == 0:
            return sum(
                tiles
                for _, _, _, stage, tiles, variance, _, kiln, _ in steps
                if kiln in {"Indigo", "Snow"} and stage == "W" and variance < 0
            )
        if i == 1:
            rejected = {lot for _, lot, _, stage, *_ in steps if stage == "R"}
            reworked = {lot for _, lot, _, stage, *_ in steps if stage == "W"}
            return len(rejected - reworked)
        if i == 2:
            net = Counter()
            positive = set()
            for _, _, day, _, _, variance, _, kiln, _ in steps:
                net[kiln, day] += variance
                if variance > 0:
                    positive.add((kiln, day))
            return sum(net[key] < 0 for key in positive)
        if i == 3:
            count = 0
            for history in _histories(steps):
                first = next(history)
                second = next(history, None)
                if second is not None and second[4] < first[4]:
                    count += 1
            return count

    elif d == 39:
        parents, entries = rows
        if i == 0:
            delta = {cid for cid, _, _, district in parents if district == "Delta"}
            return sum(
                crates
                for _, cid, _, action, crates, _, _, _, hold in entries
                if cid in delta and action == "I" and hold
            )
        if i == 1:
            quays = defaultdict(set)
            for _, cid, _, _, _, _, _, quay, _ in entries:
                quays[cid].add(quay)
            return sum(retainer for cid, _, retainer, _ in parents if {"Sable", "Thistle"} <= quays[cid])
        if i == 2:
            tolls = Counter()
            for _, cid, _, _, _, toll, *_ in entries:
                tolls[cid] += toll
            return sum(tolls[cid] > retainer for cid, _, retainer, _ in parents)
        if i == 3:
            booking = {cid: day for cid, day, _, _ in parents}
            daily = defaultdict(Counter)
            for _, cid, day, _, crates, *_ in entries:
                if cid in booking and day >= booking[cid]:
                    daily[cid][day] += crates
            return sum(totals[min(totals)] for totals in daily.values())

    elif d == 40:
        (sessions,) = rows
        if i == 0:
            return sum(
                balance
                for _, _, _, category, minutes, balance, _, station, _ in sessions
                if category == "T" and station in {"Atrium", "Market"} and minutes >= 15
            )
        if i == 1:
            markers = defaultdict(set)
            for _, bike, _, _, _, _, _, station, hold in sessions:
                markers[bike, station].add(hold)
            return len({bike for (bike, _), flags in markers.items() if flags == {True, False}})
        if i == 2:
            difference = Counter()
            for _, _, day, category, minutes, _, _, station, _ in sessions:
                if category == "H" and station == "Forum":
                    difference[day] += minutes
                elif category == "H" and station == "Park":
                    difference[day] -= minutes
            return sum(delta > 0 for delta in difference.values())
        if i == 3:
            return sum(
                current[4]
                for history in _histories(sessions)
                for previous, current in pairwise(history)
                if previous[3] == "R"
            )

    raise ValueError(f"No numerical answer for domain {d}, index {i}")
