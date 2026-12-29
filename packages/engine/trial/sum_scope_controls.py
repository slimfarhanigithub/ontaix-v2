"""Synthetic raw inputs for the five published sum questions. No answer keys."""

from datetime import date, timedelta
from random import Random

_LIMIT = 2**63 - 1
_AREAS = {
    34: ("River Gate", "Oriole", "Hazel", "Beacon"),
    35: ("Iris", "Jade", "Silver Hall"),
    36: ("Heather", "Moss", "Flint"),
    37: ("Elm", "Coral", "Fir", "Granite"),
}
_ZONES = {35: ("City", "Lake", "Forest", "Old Town"), 37: ("Main", "Rural", "Industrial")}
_NOTES = (
    None,
    "",
    " ",
    " \t ",
    "\n",
    "HOLD",
    " HOLD",
    "hold",
    "HOLD\r\n",
    "HOLD\n",
    "review\nHOLD\ncleared",
    "check seal",
    "HOLDING",
    "\u00a0",
)
_EXCLUDED, _ORPHAN, _EMPTY = 901, 902, 903

# Whole-row values near consecutive-integer precision and signed-width limits.
# Each cancellation sequence has large same-sign prefixes in event ID order.
_PROBES = {
    154: (2**53 - 1, 2),
    155: (_LIMIT - 2, 2),
    156: (_LIMIT, 1),
    157: (_LIMIT, _LIMIT, -_LIMIT, -_LIMIT, 17),
    158: (-_LIMIT, -_LIMIT, _LIMIT, _LIMIT, -19),
    159: (-_LIMIT, -1, -31),
    160: (_LIMIT, _LIMIT, _LIMIT, -11),
}


def _flag(d, note):
    if d == 34:
        return note is not None and "HOLD" in note.split("\n")
    if d == 35:
        return note is None or not note.strip(" \t")
    if d == 36:
        return note == "HOLD"
    return note is None


# Records below use entity, day offset, status, quantity, cents, area, note.
# An excluded detail can predate visible activity or interrupt an open cycle.
def _hidden(d):
    if d == 34:
        yield 1, -10, "I", 18, 9017, "Summit", "HOLD\ncheck"
    elif d == 35:
        yield 1, -10, "P", 85, 49300, "Willow", " \t"
        for p in (_EXCLUDED, _ORPHAN):
            for i, venue in enumerate(("Jade", "Jade", "Jade", "Iris")):
                yield p, i, "PMEB"[i], 41 + i, 12600 + p, venue, None
    elif d == 36:
        yield 1, 1, "R", 25, -610, "Slate", "HOLD"
    else:
        yield 1, 1, "W", 77, 8600, "Sand", ""
        for p in (_EXCLUDED, _ORPHAN):
            yield p, -2, "C", 46, 300, "Coral", None
            yield p, 2, "R", 12, -83, "Elm", "overnight"


def _sparse(d):
    if d == 34:
        yield 1, 0, "R", 3, 10, "Beacon", "HOLD "
        yield 1, 0, "I", 0, -11, "Hazel", "held\nHOLD"
        yield 2, 1, "L", 5, -12, "River Gate", None
    elif d == 35:
        yield 1, -1, "P", 13, -110, "Jade", ""
        yield 1, 0, "M", 0, 0, "Jade", "\n"
        yield 1, 0, "E", 49, 17150, "Iris", None
        yield 2, 2, "B", 14, 6400, "Silver Hall", "comp"
    elif d == 36:
        yield 1, -1, "S", 9, 0, "Heather", "HOLD"
        yield 1, 0, "A", 18, -420, "Flint", ""
        yield 2, 0, "R", 6, 1050, "Moss", None
    else:
        yield 1, 0, "C", 4, 380, "Elm", None
        yield 1, 1, "W", 4, -380, "Elm", ""
        yield 2, 1, "E", 5, 0, "Fir", "spares"


def _ties(d):
    if d == 34:
        # A nonnegative load comes before a return. A later inspection
        # must not reset the search. Several hubs share the endpoint days.
        yield 1, 4, "R", 15, -39, "Hazel", None
        yield 1, 0, "I", 3, 20, "Oriole", "HOLD"
        yield 1, 0, "L", 9, 0, "Beacon", None
        yield 1, 4, "I", 0, 20, "River Gate", ""
        yield 2, -1, "L", 4, -21, "Hazel", "rush"
        yield 2, -1, "I", 0, 31, "Beacon", None
        yield 2, -1, "C", 4, -10, "River Gate", None
        yield 2, -1, "I", 1, 0, "Oriole", "HOLD\r\n"
        yield 2, -1, "R", 7, 11, "Hazel", "in\nHOLD"
        yield 2, 2, "L", 6, -80, "Hazel", None
        yield 2, 3, "C", 1, 11, "Beacon", None
        yield 3, 0, "I", 0, -8, "Beacon", None
        yield 3, 1, "L", 8, -9, "River Gate", None
    elif d == 35:
        yield 1, 2, "E", 54, 7000, "Silver Hall", "late"
        yield 1, 0, "P", 17, -200, "Iris", None
        yield 1, 0, "M", 30, 2800, "Iris", " "
        yield 1, 0, "E", 80, 9300, "Jade", "\t"
        yield 1, 0, "B", 40, -7001, "Silver Hall", "\n"
        yield 1, 2, "M", 56, 12000, "Jade", "extras"
        for i, venue in enumerate(("Jade", "Iris", "Silver Hall", "Iris")):
            yield 2, 4, "PMEB"[i], 30, i * 1200, venue, None
    elif d == 36:
        yield 1, 2, "R", 19, 800, "Flint", None
        yield 1, 0, "S", 6, 0, "Moss", None
        yield 1, 0, "A", 9, -80, "Moss", None
        yield 1, 0, "S", 5, 10, "Heather", "HOLD"
        yield 1, 0, "A", 7, 610, "Flint", "HOLD"
        yield 1, 0, "A", 3, 110, "Heather", "HOLD\n"
        yield 1, 1, "A", 6, -36, "Moss", None
        for i, code in enumerate("RARSARSA"):
            yield 2, 3, code, 10, -63 + i, "Moss", " HOLD"
    else:
        for area in ("Elm", "Coral"):
            yield 1, 0, "C", 14, 900, area, None
            yield 1, 0, "W", 6, 510, area, ""
        yield 1, 0, "R", 5, -210, "Fir", None
        yield 1, 1, "W", 5, 180, "Granite", "scrapped"
        yield 1, 0, "E", 49, 20, "Elm", "swap"
        yield 2, 0, "R", 3, -300, "Elm", None
        yield 2, 0, "W", 1, 100, "Coral", ""


def _probe(d, s):
    terms = _PROBES[s]
    groups = range(1, len(terms) + 1) if s == 160 else (1,)
    if d == 34:
        for i, value in enumerate(terms, 1):
            yield i, 0, "I", 0, 0, "Hazel", None
            yield i, 0, "L" if i % 2 else "R", abs(value), -1, "Beacon", ""
        # Isolate single-day totals, differences, and accumulation across parcels.
        if s == 159:
            yield 51, -2, "C", 2, _LIMIT, "Oriole", None
            yield 51, 2, "C", 1, -_LIMIT, "Hazel", ""
        elif s == 160:
            for p, value in zip(groups, terms, strict=True):
                yield 50 + p, -2, "C", 2, value, "Hazel", None
                yield 50 + p, 2, "C", 1, 0, "Beacon", ""
        else:
            day = 2 if terms[0] < 0 else -2
            yield 51, 0, "C", 0, 0, "Hazel", None
            for i, value in enumerate(terms):
                yield 51, day, "C", 3, value, _AREAS[d][i % 4], "HOLD"
            if s in (157, 158):
                # Both endpoint dates carry the same very large base.
                for endpoint in (0, day):
                    for hub in ("Oriole", "Beacon"):
                        yield 51, endpoint, "C", 1, terms[0], hub, ""
    elif d == 35:
        for p in groups:
            for code in "PME":
                yield p, -1, code, 92, 25000, "Jade", " \t"
        for i, value in enumerate(terms):
            p = i + 1 if s == 160 else 1
            yield p, 0, "B", 41, value, ("Iris", "Silver Hall")[i % 2], None
    elif d == 36:
        for p in groups:
            yield p, 0, "S", 12, 150, "Flint", None
            yield p, 0, "A", 17, _LIMIT, "Moss", "HOLD"
        for i, value in enumerate(terms):
            p = i + 1 if s == 160 else 1
            yield p, 2, "A", 5, value, "Heather", _NOTES[i]
            if s == 160 or i == len(terms) - 1:
                yield p, 3, "R", 21, 350, "Flint", None
    else:
        for i, value in enumerate(terms):
            p = i + 1 if s == 160 else 1
            if i == 0 or s == 160:
                yield p, -1, "R" if value > 0 else "C", 1, 0, "Coral", None
                value += -1 if value > 0 else 1
            code = "C" if value > 0 else ("W" if i % 2 else "R")
            yield p, i, code, abs(value), -84 + i, "Elm", ""
        yield 1, 3, "E", _LIMIT, _LIMIT, "Elm", "HOLD"


def _dense(d, s, rng):
    # Uneven workloads on either side of a leap day or year boundary.
    codes = {34: "ICCLLR", 35: "PMEEB", 36: "SAAAR", 37: "CCCRREW"}[d]
    capacity = {34: 48, 35: 720, 36: 210, 37: 32}[d]
    for i in range(337 if s == 153 else 394):
        entity = 1 + (i % 8 if i % 3 == 0 else rng.randrange(8, 53))
        day = rng.choice((-4, -1, 0, 0, 1, 5, 6, 12)) if s == 153 else rng.randrange(-51, 64)
        qty = rng.randint(0, capacity)
        amount = rng.randint(-5600, 9200) if d != 35 else qty * rng.choice((-400, 0, 750, 1250))
        yield entity, day, rng.choice(codes), qty, amount, rng.choice(_AREAS[d]), rng.choice(_NOTES)


def population(d: int, s: int) -> tuple[list[tuple], list[tuple]]:
    """Return fresh, unsorted raw parent and detail rows in release column order."""
    if d not in _AREAS or s not in range(150, 162):
        raise ValueError((d, s))
    rng = Random(1000 * d + s)
    anchor = date(2024, 2, 29) if s % 2 else date(2025, 12, 31)

    def iso(day):
        return (anchor + timedelta(days=day)).isoformat()

    records: list[tuple] = list(_hidden(d))
    if s == 151:
        records.extend(_sparse(d))
    elif s == 152:
        records.extend(_ties(d))
    elif s in (153, 161):
        records.extend(_dense(d, s, rng))
    elif s in _PROBES:
        records.extend(_probe(d, s))
    details = [
        (11 * i, entity, iso(day), code, qty, cents, note, area, _flag(d, note))
        for i, (entity, day, code, qty, cents, area, note) in enumerate(records, 1)
    ]
    parents = []
    if d in _ZONES:
        ids = ({row[1] for row in details} | {_EMPTY}) - {_EXCLUDED, _ORPHAN}
        for p in sorted(ids):
            amount = rng.randint(-75000, 185000)
            parents.append((p, iso(rng.randint(-3, 3)), amount, rng.choice(_ZONES[d])))
        parents.append((_EXCLUDED, iso(-6), -31900, "Northern" if d == 35 else "Rail"))
        rng.shuffle(parents)
    rng.shuffle(details)
    return parents, details
