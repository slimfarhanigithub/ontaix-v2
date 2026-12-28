"""Supplementary entity populations with tied events and scoped parent histories."""

from datetime import date, timedelta
from random import Random

_CODES = {38: "DFGRW", 39: "AILR", 40: "HSRT"}
_AREAS = {
    38: ("Alto", "Indigo", "Violet", "Snow"),
    39: ("Sable", "Spruce", "Thistle"),
    40: ("Atrium", "Forum", "Market", "Old Mill", "Park"),
}
_DISTRICTS = ("Canal", "Delta", "North Shore", "Upland")


def _verified(d: int, note: str | None) -> bool:
    if d == 38:
        return note is None or not note.strip(" \t")
    if d == 39:
        return note is not None and "HOLD" in note.split("\n")
    return note == "HOLD"


def _zero_ties(d: int, seed: int) -> list[tuple]:
    # Each state has an entity whose only two events tie at zero units. Their
    # signed amounts and verified conditions distinguish the two ID choices.
    notes = {38: ("\t ", "0"), 39: ("HOLD\nok", " HOLD"), 40: ("HOLD", "HOLD ")}
    areas = _AREAS[d]
    rows = []
    for k, code in enumerate(_CODES[d]):
        first = (k + seed) % 2
        area = areas[(k + seed) % len(areas)]
        for j in (first, 1 - first):
            cents = (31 + 7 * k) if j else -(43 + 11 * k)
            rows.append((31 + k, 1, code, 0, cents, notes[d][j], area))
    return rows


def _steps(seed: int) -> list[tuple]:
    if seed == 8:
        return [
            (1, 2, "F", 22, 105, "done", "Violet"),
            (1, 0, "F", 22, -67, "\t", "Alto"),
            (1, 0, "F", 22, 89, " ", "Alto"),
            (1, -1, "D", 21, -32, None, "Snow"),
            (1, 3, "W", 9, 60, "redo", "Indigo"),
            (1, 3, "R", 4, 33, "crack", "Alto"),
            (2, 0, "G", 17, -16, "\t ", "Snow"),
            (2, 0, "G", 17, 81, "", "Violet"),
            (2, -2, "R", 41, 5, "crack", "Indigo"),
            (2, 1, "D", 7, 1, "0", "Indigo"),
            (3, 0, "F", 12, 31, None, "Violet"),
            (3, 0, "R", 12, -75, "check", "Violet"),
            (4, 1, "W", 8, 77, "late", "Alto"),
            (4, -1, "W", 8, -8, "early", "Alto"),
            (4, 2, "F", 999, 8400, "", "Cobalt"),
        ]
    return [
        (1, -1, "D", 8, -48, "done", "Indigo"),
        (1, 1, "D", 8, 71, "\t", "Indigo"),
        (1, 1, "D", 8, -11, None, "Indigo"),
        (1, 1, "G", 5, -81, " \n ", "Snow"),
        (2, 1, "R", 19, -64, "fault", "Alto"),
        (2, 1, "R", 19, 17, "crack", "Alto"),
        (2, -1, "W", 19, 22, "redo", "Indigo"),
        (2, 1, "W", 13, 61, None, "Indigo"),
        (2, 3, "F", 16, -25, "", "Snow"),
        (3, 0, "F", 29, 94, "\t ", "Violet"),
        (3, 0, "F", 29, -85, None, "Snow"),
        (3, -1, "F", 28, -65, " 0", "Snow"),
        (4, -1, "G", 6, 51, "\t", "Violet"),
        (4, 0, "G", 0, -49, "", "Violet"),
        (3, -3, "F", 870, -9100, "\t", "Cobalt"),
        (31, 2, "D", 855, 7500, None, "Cobalt"),
    ]


def _manifest(seed: int) -> tuple[list[tuple], list[tuple]]:
    # Parent 5 has no entries, 6 has only a denied entry, and 7 has visible
    # entries without a hold. Parent 910 is denied and parent 990 is absent.
    amount = 67 if seed == 8 else -73
    parents = [
        (1, 0, amount, "Canal"),
        (2, 1, amount, "North Shore"),
        (3, -1, -47, "Upland"),
        (4, 0, 98, "Delta"),
        (5, 1, 123, "Canal"),
        (6, -2, 141, "Delta"),
        (7, 0, -29, "North Shore"),
        (910, -3, 330, "Western"),
        (911, 0, -440, "Western"),
    ]
    parents.extend((31 + k, 0, 17 + 3 * k, zone) for k, zone in enumerate(_DISTRICTS))
    if seed == 8:
        entries = [
            (1, 2, "L", 13, 91, "HOLD", "Spruce"),
            (1, -1, "L", 13, -71, "HOLD\nHOLD", "Sable"),
            (1, -1, "L", 13, 42, "ok\nHOLD", "Sable"),
            (1, 0, "L", 4, -18, "HOLD", "Thistle"),
            (1, 0, "L", 2, 19, "\nHOLD\n", "Spruce"),
            (1, 2, "L", 13, -37, "HOLD\nok", "Spruce"),
            (1, 3, "R", 24, 21, None, "Sable"),
            (2, 1, "A", 2, 41, "HOLD", "Spruce"),
            (2, 1, "L", 9, 31, "HOLD", "Thistle"),
            (2, 2, "I", 1, 21, "HOLD ", "Spruce"),
            (3, -2, "R", 1, -12, "HOLD", "Thistle"),
            (3, 2, "L", 1, 14, "ok", "Sable"),
            (4, 3, "I", 2, 13, "HOLD", "Spruce"),
            (4, 4, "A", 2, 16, "seal\nHOLD", "Sable"),
            (7, 1, "R", 3, 8, "hold", "Spruce"),
        ]
    else:
        parents.append((8, 0, 89, "Upland"))
        entries = [
            (2, 0, "R", 8, 11, "HOLD", "Thistle"),
            (2, -1, "R", 7, 49, "HOLD\nok", "Spruce"),
            (2, 1, "R", 6, 51, "HOLD", "Thistle"),
            (2, 1, "R", 6, -19, "ok\nHOLD", "Thistle"),
            (2, 2, "R", 8, -61, "HOLD", "Sable"),
            (2, 2, "R", 8, 37, "x\nHOLD\ny", "Sable"),
            (2, 3, "L", 56, -97, "HOLDING", "Spruce"),
            (1, 1, "L", 11, -56, "HOLD\nHOLD", "Sable"),
            (1, 1, "L", 11, 64, "\nHOLD", "Sable"),
            (1, 0, "I", 4, 23, " HOLD", "Spruce"),
            (3, -2, "A", 7, -13, "HOLD", "Spruce"),
            (3, -1, "I", 2, -20, "HOLD", "Sable"),
            (3, 2, "L", 6, 83, "ON HOLD", "Thistle"),
            (4, -1, "L", 3, 81, "HOLD", "Spruce"),
            (4, 0, "R", 7, -91, None, "Sable"),
            (7, -1, "I", 0, -49, "", "Spruce"),
        ]
    entries.extend(
        [
            (1, 5, "R", 800, -7200, "HOLD", "Calder"),
            (6, 2, "L", 701, 3700, "HOLD", "Calder"),
            (910, 1, "L", 702, 4700, "HOLD", "Spruce"),
            (990, 1, "A", 703, -6100, "HOLD", "Sable"),
        ]
    )
    return parents, entries


def _sessions(seed: int) -> list[tuple]:
    if seed == 8:
        return [
            (1, 1, "H", 48, 71, None, "Park"),
            (1, -1, "H", 48, -27, "", "Old Mill"),
            (1, -1, "H", 48, 39, "HOLD ", "Old Mill"),
            (1, -2, "H", 47, 86, "HOLD", "Old Mill"),
            (1, 0, "S", 9, -19, None, "Forum"),
            (1, 0, "T", 10, 4, "ok", "Atrium"),
            (1, 1, "T", 7, 5, "HOLD", "Market"),
            (1, 1, "S", 12, 2, "ok", "Park"),
            (2, 1, "H", 17, 55, "HOLD", "Market"),
            (2, 1, "H", 17, -32, "ok", "Forum"),
            (2, 3, "R", 61, -91, "HOLD", "Market"),
            (3, 0, "S", 13, 7, None, "Old Mill"),
            (3, 1, "T", 13, -9, "ok", "Old Mill"),
            (4, 0, "H", 6, -31, "HOLD\n", "Old Mill"),
            (3, 1, "S", 811, 8600, None, "Museum"),
            (1, -3, "H", 900, -7100, None, "Museum"),
        ]
    return [
        (1, 2, "S", 18, -57, "ok", "Market"),
        (1, 2, "T", 18, 30, None, "Market"),
        (1, 2, "S", 18, 13, "", "Market"),
        (1, 3, "T", 21, -13, None, "Atrium"),
        (1, 3, "S", 16, 11, "HOLD", "Forum"),
        (2, 1, "H", 33, 99, "HOLD", "Old Mill"),
        (2, 0, "H", 33, 63, "HOLD\nHOLD", "Old Mill"),
        (2, 0, "H", 33, -83, None, "Old Mill"),
        (2, 0, "H", 33, -17, "HOLD", "Forum"),
        (2, -1, "R", 73, 97, "ok", "Park"),
        (3, 1, "H", 5, 8, "HOLD", "Park"),
        (3, 0, "H", 0, 35, "", "Park"),
        (3, 1, "T", 4, 31, None, "Old Mill"),
        (3, 1, "S", 2, 39, "ok", "Park"),
        (4, -1, "H", 9, -10, "hold", "Market"),
        (31, 0, "H", 770, -9900, "HOLD", "Museum"),
    ]


def population(d: int, seed: int) -> tuple[list, list]:
    """Build fresh raw tables, assigning event IDs before permuting either table."""
    if d not in _CODES or seed not in (8, 9):
        raise ValueError("Expected domain 38, 39 or 40 and supplementary seed 8 or 9")
    origin = date(2024, 2, 29) if seed == 8 else date(2025, 1, 1)

    def day(offset: int) -> str:
        return (origin + timedelta(days=offset)).isoformat()

    parents = []
    if d == 39:
        parents, entries = _manifest(seed)
    else:
        entries = _steps(seed) if d == 38 else _sessions(seed)
    entries.extend(_zero_ties(d, seed))
    raw_parents = [(entity, day(offset), cents, zone) for entity, offset, cents, zone in parents]
    details = [
        (100 + 3 * n, entity, day(offset), code, units, cents, note, area, _verified(d, note))
        for n, (entity, offset, code, units, cents, note, area) in enumerate(entries)
    ]
    rng = Random(31_081 * d + 5_129 * seed)
    rng.shuffle(raw_parents)
    rng.shuffle(details)
    return raw_parents, details
