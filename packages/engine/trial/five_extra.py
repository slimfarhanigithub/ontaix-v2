"""Supplementary raw populations for boundary checks outside the six scored seeds."""

from datetime import date, timedelta
from random import Random


def _day(offset: int) -> str:
    return (date(2024, 2, 28) + timedelta(days=offset)).isoformat()


def _flag(d: int, note: str | None) -> bool:
    if d == 38:
        return note is None or all(char in " \t" for char in note)
    if d == 39:
        return note is not None and "HOLD" in note.split("\n")
    return note == "HOLD"


def _kilns(seed: int) -> list[tuple]:
    # Multiple qualifying steps on the last in-scope day, even within one kiln.
    if seed == 6:
        return [
            (1, 0, "R", 42, 3, "early", "Alto"),
            (1, 1, "W", 7, -4, None, "Alto"),
            (1, 1, "R", 11, 5, "crack", "Indigo"),
            (1, 1, "R", 11, 8, "", "Indigo"),
            (1, 2, "F", 13, -31, " \t ", "Snow"),
            (2, 0, "W", 43, 19, None, "Indigo"),
            (2, 2, "D", 21, 17, "done", "Alto"),
            (3, 0, "G", 29, 6, None, "Violet"),
            (3, 3, "F", 17, 7, "\t0 ", "Violet"),
            (4, 1, "W", 3, 5, "redo", "Alto"),
            (4, 4, "F", 821, 7900, "\t", "Cobalt"),
        ]
    return [
        (1, 2, "W", 2, 11, "", "Indigo"),
        (1, 2, "W", 5, -12, "redo", "Indigo"),
        (1, 2, "F", 61, 37, " ", "Alto"),
        (2, 1, "R", 13, 3, "crack", "Alto"),
        (2, 1, "W", 17, -8, "\t", "Indigo"),
        (2, 1, "R", 67, -9, "crack", "Violet"),
        (3, 0, "R", 19, 21, None, "Alto"),
        (3, 1, "G", 23, -15, "", "Alto"),
        (4, 0, "F", 7, -4, "", "Violet"),
        (5, 0, "G", 11, 5, "\t \t", "Snow"),
        (5, 1, "G", 31, 5, " \n ", "Snow"),
        (5, 2, "D", 41, -43, None, "Snow"),
        (5, 3, "D", 788, -6200, None, "Cobalt"),
    ]


def _consignments(seed: int) -> tuple[list[tuple], list[tuple]]:
    # Parents 1 and 2 qualify separately despite equal retainers. Parent 5
    # has only a denied entry, parent 6 has none, and parent 7 has a zero row.
    equal = 47 if seed == 6 else -59
    parents = [
        (1, 0, equal, "Canal"),
        (2, 1, equal, "North Shore"),
        (3, 1, -29, "Delta"),
        (4, 0, 89, "Upland"),
        (5, 0, 131, "Canal"),
        (6, 0, 173, "North Shore"),
        (7, 0, 211, "Delta"),
        (910, 0, 505, "Western"),
        (911, 0, -606, "Western"),
    ]
    if seed == 6:
        entries = [
            (1, 1, "L", 5, 9, "seal\nHOLD", "Spruce"),
            (1, 2, "L", 5, 9, "HOLD\nHOLD", "Spruce"),
            (1, 3, "R", 9, -15, None, "Sable"),
            (2, 1, "L", 8, -31, "HOLD", "Spruce"),
            (2, 2, "I", 0, 17, "HOLD ", "Thistle"),
            (3, 2, "L", 7, 88, "\nHOLD\n", "Spruce"),
            (4, 1, "L", 6, 23, "hold", "Thistle"),
            (4, 2, "R", 6, 71, " HOLD", "Sable"),
        ]
    else:
        entries = [
            (1, 0, "L", 4, -13, "HOLD", "Sable"),
            (1, 1, "L", 6, 12, "HOLDING", "Spruce"),
            (2, 0, "R", 4, 11, "HOLD", "Spruce"),
            (2, 2, "L", 7, 5, "HOLD\nclear", "Thistle"),
            (2, 3, "I", 2, 11, "a\nHOLD\nb", "Spruce"),
            (3, 3, "R", 9, 66, None, "Spruce"),
            (4, 1, "L", 1, 14, "ON HOLD", "Sable"),
            (4, 2, "L", 1, 14, None, "Sable"),
            (4, 3, "R", 5, 51, "", "Thistle"),
            (3, 3, "A", 0, -7, "HOLD", "Spruce"),
        ]
        # A second entirely empty parent in a different district.
        parents.append((8, 1, -191, "Upland"))
    entries.extend(
        [
            (7, 0, "I", 0, 0, None, "Sable"),
            (5, 2, "L", 777, 1300, "HOLD", "Calder"),
            (1, 3, "R", 555, 2400, "HOLD", "Calder"),
            (910, 3, "L", 444, -3700, "HOLD", "Spruce"),
            (990, 4, "A", 333, 4800, "HOLD", "Spruce"),
        ]
    )
    return parents, entries


def _rentals(seed: int) -> list[tuple]:
    # The smallest ID among all longest hires occurs later. On the earliest
    # day, ID order and balance order agree for only one of the two seeds.
    if seed == 6:
        return [
            (1, 2, "H", 40, 73, "HOLD", "Old Mill"),
            (1, 1, "H", 40, -19, "HOLD ", "Old Mill"),
            (1, 1, "H", 40, 37, None, "Market"),
            (1, 0, "H", 39, 67, "ok", "Park"),
            (1, 1, "S", 9, -1, None, "Old Mill"),
            (1, 1, "T", 10, 4, None, "Forum"),
            (1, 2, "S", 5, 1, "", "Park"),
            (1, 2, "T", 7, 3, "", "Atrium"),
            (2, 0, "H", 0, 11, "HOLD", "Market"),
            (2, 1, "S", 17, 88, "HOLD", "Old Mill"),
            (2, 2, "T", 2, 17, None, "Old Mill"),
            (1, 4, "H", 888, -7600, None, "Museum"),
        ]
    return [
        (1, 1, "S", 3, 19, "", "Park"),
        (1, 1, "T", 5, 23, None, "Park"),
        (2, 2, "H", 25, -67, "HOLD\n", "Old Mill"),
        (2, 0, "H", 25, 53, "HOLD", "Old Mill"),
        (2, 0, "H", 25, -11, "HOLD\nHOLD", "Old Mill"),
        (2, 0, "S", 9, 11, "ok", "Old Mill"),
        (2, 0, "S", 7, 17, None, "Forum"),
        (2, 0, "T", 8, 21, "ok", "Market"),
        (2, 2, "T", 4, 25, None, "Forum"),
        (2, 2, "S", 3, 31, "ok", "Atrium"),
        (3, 1, "H", 12, 53, None, "Market"),
        (3, 1, "R", 51, 79, "HOLD", "Old Mill"),
        (3, 2, "T", 5, 41, "ok", "Market"),
        (3, 2, "S", 845, -7700, None, "Museum"),
    ]


def population(d: int, seed: int) -> tuple[list, list]:
    """Return fresh raw parent and detail rows for a supplementary population."""
    if d not in (38, 39, 40) or seed not in (6, 7):
        raise ValueError("Expected domain 38, 39 or 40 and supplementary seed 6 or 7")
    parents = []
    if d == 39:
        parents, entries = _consignments(seed)
    else:
        entries = _kilns(seed) if d == 38 else _rentals(seed)
    raw_parents = [(entity, _day(day), cents, zone) for entity, day, cents, zone in parents]
    details = [
        (100 + 3 * n, entity, _day(day), code, units, cents, note, area, _flag(d, note))
        for n, (entity, day, code, units, cents, note, area) in enumerate(entries)
    ]
    rng = Random(31_081 * d + 5_129 * seed)
    rng.shuffle(raw_parents)
    rng.shuffle(details)
    return raw_parents, details
