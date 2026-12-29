"""Additional raw populations for boundary and scope checks."""

from datetime import date, timedelta
from random import Random


def _verified(d: int, note: str | None) -> bool:
    if d == 38:
        return note is None or not note.strip(" \t")
    if d == 39:
        return note is not None and "HOLD" in note.split("\n")
    return note == "HOLD"


def population(d: int) -> tuple[list, list]:
    """Return fresh, shuffled parent and detail rows before applying scope."""
    parents = []
    if d == 38:
        # Indigo nets zero on day 0. Snow nets negative on days 1 and 2,
        # but only day 1 has a positive step. Lot 4 has exactly zero variance.
        entries = [
            (1, 0, "D", 9, 8, None, "Indigo"),
            (1, 0, "W", 5, -8, "redo", "Indigo"),
            (2, 1, "R", 12, 4, "crack", "Snow"),
            (2, 2, "R", 12, 1, "", "Alto"),
            (3, 1, "W", 7, -10, "\t ", "Snow"),
            (3, -1, "R", 6, 4, "fault", "Alto"),
            (4, 2, "W", 13, 0, "0", "Snow"),
            (5, 0, "R", 10, -7, None, "Violet"),
            (6, 1, "D", 22, 6, " ", "Alto"),
            (6, 2, "F", 13, -4, "done", "Snow"),
            (7, -1, "G", 19, 1, "", "Indigo"),
            (7, 0, "G", 9, -1, "check", "Violet"),
            (5, 1, "W", 2, -200, "redo", "Cobalt"),
        ]
    elif d == 39:
        # Parents 1 and 2 both qualify at 40 cents. Their tolls are 40 and 41.
        # Parent 4 has no entries, 6 has only a denied entry, and 7 only an
        # earlier entry. Parent 910 is denied and parent 990 is absent.
        parents = [
            (1, 0, 40, "Delta"),
            (2, 1, 40, "Canal"),
            (3, 0, -12, "Delta"),
            (4, 0, -7, "Upland"),
            (5, 1, 14, "North Shore"),
            (6, -1, 15, "Delta"),
            (7, 2, 7, "Delta"),
            (8, 0, 12, "Canal"),
            (910, -1, 316, "Western"),
        ]
        entries = [
            (1, 0, "I", 11, 30, "ok\nHOLD", "Sable"),
            (1, 0, "A", 3, 20, None, "Thistle"),
            (1, 2, "L", 8, -10, "ok", "Sable"),
            (2, 0, "I", 3, 14, "HOLD", "Spruce"),
            (2, 1, "A", 1, 17, None, "Sable"),
            (2, 2, "R", 7, 10, "", "Thistle"),
            (3, 1, "I", 5, -7, "HOLD", "Thistle"),
            (3, 1, "I", 7, -8, "HOLD\nend", "Sable"),
            (3, 2, "I", 8, 2, " HOLD", "Sable"),
            (5, 3, "A", 9, -17, None, "Sable"),
            (5, 3, "I", 9, 1, "x", "Spruce"),
            (7, 1, "I", 4, 19, "HOLD", "Thistle"),
            (8, 0, "L", 1, 1, "", "Thistle"),
            (6, 0, "I", 701, 555, "HOLD", "Calder"),
            (910, 1, "I", 702, 666, "HOLD", "Spruce"),
            (990, 1, "A", 703, -777, None, "Sable"),
        ]
    elif d == 40:
        # Bike 1 has three same-day sessions and a later pair in reverse ID
        # order. Bike 4 relocates twice in a row before a later service.
        entries = [
            (1, 0, "R", 8, 3, None, "Forum"),
            (1, 0, "T", 15, 35, "HOLD", "Atrium"),
            (1, 0, "T", 14, 81, "HOLD", "Market"),
            (1, 2, "T", 16, -12, "HOLD ", "Market"),
            (1, 1, "R", 10, -5, "ok", "Atrium"),
            (2, 0, "T", 16, 8, "HOLD", "Park"),
            (2, 0, "H", 7, 23, None, "Forum"),
            (2, 1, "H", 8, 15, "HOLD ", "Forum"),
            (2, 1, "H", 5, -4, "HOLD", "Park"),
            (3, 0, "H", 7, -11, "", "Park"),
            (3, 2, "H", 3, 1, "ok", "Forum"),
            (4, 0, "R", 12, -7, "ok", "Old Mill"),
            (4, 0, "R", 5, -8, None, "Market"),
            (4, 1, "S", 11, 9, "ok", "Forum"),
            (5, -1, "R", 11, -5, "HOLD", "Museum"),
            (5, 0, "S", 8, 90, None, "Atrium"),
            (6, 3, "H", 8, 60, "ok", "Park"),
        ]
    else:
        raise ValueError("Expected domain 38, 39 or 40")

    def day(offset: int) -> str:
        return (date(2024, 2, 29) + timedelta(days=offset)).isoformat()

    raw_parents = [(entity, day(offset), cents, zone) for entity, offset, cents, zone in parents]
    details = [
        (100 + 3 * n, entity, day(offset), code, units, cents, note, area, _verified(d, note))
        for n, (entity, offset, code, units, cents, note, area) in enumerate(entries)
    ]
    rng = Random(31_081 * d + 5_129 * 10)
    rng.shuffle(raw_parents)
    rng.shuffle(details)
    return raw_parents, details
