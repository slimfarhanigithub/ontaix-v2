"""Hand-written witness populations of businesses 57, 58 and 59.

Each population is small enough to compute by hand. It holds rows at the edge of each filter, ties,
signed corrections, repeated rows, days at the edge of a month and rows outside the listed places,
so that a wrong reading of a question gives a different number than the right one.
"""

_LAUNDRY_LOADS = [
    (1, 1, "2024-01-15", "W", 3, 5000, None, "Alder"),
    (2, 1, "2024-01-16", "P", 2, 4000, "", "Briar"),
    (3, 1, "2024-02-01", "D", 1, 4000, "  ", "Cobble"),
    (4, 1, "2024-02-01", "R", 1, 300, None, "Cobble"),
    (5, 1, "2024-02-02", "R", 2, 200, "redo", "Dunmore"),
    (6, 1, "2024-03-05", "D", 1, -100, None, "Alder"),
    (7, 1, "2024-03-06", "R", 1, 100, None, "Elmwood"),
    (8, 1, "2024-01-31", "R", 1, 150, None, "Alder"),
    (9, 2, "2024-02-29", "W", 4, 4000, None, "Alder"),
    (10, 3, "2024-12-31", "W", 2, 3000, "x", "Briar"),
    (11, 3, "2025-01-01", "P", 2, 3000, None, "Cobble"),
    (12, 3, "2024-12-01", "W", 1, 4001, "\t", "Elmwood"),
    (13, 4, "2024-03-10", "W", 5, 6000, None, "Briar"),
    (14, 4, "2024-03-12", "W", -1, 5000, "late", "Alder"),
    (15, 4, "2024-03-20", "D", 1, -2000, None, "Dunmore"),
    (16, 4, "2024-04-01", "R", 1, 0, None, "Cobble"),
    (17, 4, "2024-04-01", "R", 1, 0, None, "Cobble"),
    (18, 5, "2024-05-02", "R", 1, 100, " \n", "Alder"),
    (19, 5, "2024-05-03", "W", 2, 4500, None, "Cobble"),
    (20, 6, "2024-06-15", "P", 1, -50, None, "Dunmore"),
]

_REMOVAL_JOBS = [
    (1, "2024-01-05", 50000, "Eastgate"),
    (2, "2024-01-06", 30000, "Millbrook"),
    (3, "2024-01-07", 30000, "Southfield"),
    (4, "2024-01-08", -2000, "Westcliff"),
    (5, "2024-01-09", 20000, "Westcliff"),
    (6, "2024-01-10", 99999, "Northholm"),
    (7, "2024-02-01", 10000, "Eastgate"),
    (8, "2024-02-02", 9000, "Millbrook"),
    (9, "2024-02-03", 9000, "Southfield"),
    (10, "2024-02-04", 7000, "Eastgate"),
    (11, "2024-02-05", 5000, "Millbrook"),
    (12, "2024-02-06", 5000, "Southfield"),
    (13, "2024-02-07", 5000, "Westcliff"),
]

_REMOVAL_TRIPS = [
    (1, 1, "2024-01-10", "U", 10, -1005, None, "Quarry"),
    (2, 2, "2024-03-31", "U", 40, 200, "HOLD", "Quarry"),
    (3, 3, "2024-04-01", "U", 41, 9000, None, "Quarry"),
    (4, 1, "2024-04-15", "U", 0, 500, None, "Quarry"),
    (5, 2, "2024-05-02", "U", 5, -100, "Hold", "Moss"),
    (6, 7, "2024-06-01", "U", -2, -300, None, "Quarry"),
    (7, 8, "2024-08-01", "U", 3, 50, "HOLD", "Fenwick"),
    (8, 4, "2024-01-20", "U", 35, 700, "hold", "Larch"),
    (9, 1, "2024-02-10", "L", 30, 1200, "ok\nHOLD", "Larch"),
    (10, 10, "2024-02-11", "G", 12, 300, " HOLD", "Moss"),
    (11, 11, "2024-02-12", "T", 5, 100, "", "Moss"),
    (12, 13, "2024-02-13", "N", 10, -400, "HOLDING", "Larch"),
    (13, 6, "2024-02-14", "L", 100, 0, None, "Fenwick"),
]

_ALTERATIONS = [
    (1, 1, "2024-01-03", "W", 4, 3000, None, "Linnet"),
    (2, 1, "2024-01-04", "W", 2, 2000, "", "Wren"),
    (3, 1, "2024-01-05", "F", 1, 500, None, "Plover"),
    (4, 2, "2024-01-10", "W", 5, 21000, "x", "Siskin"),
    (5, 2, "2024-01-11", "W", -1, -1000, None, "Siskin"),
    (6, 2, "2024-01-31", "F", 1, 400, None, "Finch"),
    (7, 3, "2024-02-01", "W", 3, 25000, None, "Linnet"),
    (8, 3, "2024-02-02", "F", 1, 100, " ", "Linnet"),
    (9, 4, "2024-02-15", "F", 2, 300, None, "Wren"),
    (10, 4, "2024-02-16", "W", 2, 4999, None, "Plover"),
    (11, 4, "2024-02-29", "F", 1, 200, None, "Siskin"),
    (12, 4, "2024-02-20", "F", 1, 900, None, "Heron"),
    (13, 5, "2024-03-01", "F", 1, 600, None, "Linnet"),
    (14, 5, "2024-03-02", "F", 1, 700, "ok", "Wren"),
    (15, 5, "2024-03-31", "M", 1, 800, None, "Plover"),
    (16, 5, "2024-03-15", "C", 1, 900, None, "Siskin"),
    (17, 5, "2024-03-31", "J", 0, -500, None, "Finch"),
    (18, 6, "2025-02-10", "F", 1, 1000, None, "Finch"),
    (19, 6, "2025-02-11", "F", 1, 1000, None, "Finch"),
    (20, 6, "2025-02-12", "W", 2, 10000, None, "Heron"),
    (21, 7, "2024-04-01", "W", 1, 6000, None, "Finch"),
    (22, 7, "2024-04-02", "W", 1, -1500, None, "Finch"),
    (23, 7, "2024-04-03", "F", 1, 50, None, "Finch"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the raw parent rows and detail rows of the witness population of one business."""
    if domain == 57:
        return [], [row + (_unremarked(row[6]),) for row in _LAUNDRY_LOADS]
    if domain == 58:
        return list(_REMOVAL_JOBS), [row + (_held_trip(row[6]),) for row in _REMOVAL_TRIPS]
    if domain == 59:
        return [], [row + (row[6] is None,) for row in _ALTERATIONS]
    raise ValueError(f"unknown domain {domain}")


def _unremarked(note: str | None) -> bool:
    """True when the note is absent, empty, or made only of spaces and tabs."""
    return note is None or note.strip(" \t") == ""


def _held_trip(note: str | None) -> bool:
    """True when one line of the note, lines being separated by a line feed, is exactly HOLD."""
    return note is not None and "HOLD" in note.split("\n")
