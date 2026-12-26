"""Exact integer references for 34-00, 34-11, 35-17, 36-00 and 37-08."""

from collections import Counter, defaultdict
from itertools import groupby
from operator import itemgetter


def _histories(details):
    """Group by entity, ordering each history by ISO date and numeric row ID."""
    ordered = sorted(details, key=itemgetter(1, 2, 0))
    for _, rows in groupby(ordered, key=itemgetter(1)):
        yield list(rows)


def _parcels(details):
    pieces = declines = 0
    for events in _histories(details):
        daily = Counter()
        inspected = selected = False
        for _, _, day, kind, quantity, adjustment, _, _, _ in events:
            daily[day] += adjustment
            if kind == "I":
                inspected = True
            elif inspected and not selected and kind in ("L", "R"):
                # Even a nonnegative load consumes the first qualifying position.
                selected = True
                if kind == "R" or adjustment < 0:
                    pieces += quantity
        if len(daily) >= 2:
            declines += max(0, daily[events[0][2]] - daily[events[-1][2]])
    return {0: pieces, 11: declines}


def _productions(details):
    receipts = 0
    for performances in _histories(details):
        first_venues = {row[7] for row in performances[:3]}
        receipts += sum(row[5] for row in performances[3:] if row[7] not in first_venues)
    return {17: receipts}


def _meters(details):
    charges = 0
    for jobs in _histories(details):
        pending = None
        for _, _, _, work, _, charge, _, _, hold_marker in jobs:
            if work == "S":
                pending = 0  # A newer survey replaces the earlier interval.
            elif work == "R":
                if pending is not None:
                    charges += pending
                pending = None
            elif work == "A" and not hold_marker and pending is not None:
                pending += charge
    return {0: charges}


def _agreements(details):
    balances = defaultdict(Counter)
    for _, agreement, _, code, tools, _, _, branch, _ in details:
        if code == "C":
            balances[agreement][branch] += tools
        elif code in ("R", "W"):
            balances[agreement][branch] -= tools
    differences = 0
    for branches in balances.values():
        # Inactive branches at zero cannot affect a range spanning both signs.
        lowest = min(branches.values())
        highest = max(branches.values())
        if lowest < 0 < highest:
            differences += highest - lowest
    return {8: differences}


def answers(d: int, parents: list[tuple], details: list[tuple]) -> dict[int, int]:
    """Use visible release-order tuples with verified flags and orphans removed.

    All five sums depend only on details. A parent without details adds zero.
    """
    if d == 34:
        return _parcels(details)
    if d == 35:
        return _productions(details)
    if d == 36:
        return _meters(details)
    if d == 37:
        return _agreements(details)
    raise ValueError(f"Unknown domain {d}")
