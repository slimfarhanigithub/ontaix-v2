"""Hand-written witness populations of the three businesses of the twelve-question study.

Each population is small enough to compute by hand. It holds rows that separate the correct reading
of each question from plausible wrong readings: ties, boundary values, signed corrections, repeated
days, days at the edge of a window or a month, a leap day and rows outside the release.
"""

from __future__ import annotations

_CASK_FILLS = [
    (1, 101, "2024-12-31", "P", 10, 9000, None, "Barrow"),
    (2, 101, "2025-01-01", "P", 20, 500, None, "Barrow"),
    (3, 102, "2025-03-10", "P", -5, -200, "", "Barrow"),
    (4, 102, "2025-04-01", "P", 15, 800, "ok", "Barrow"),
    (5, 103, "2025-05-05", "P", 15, 800, None, "Barrow"),
    (6, 103, "2025-06-06", "P", 30, 300, "HOLD", "Barrow"),
    (7, 104, "2025-07-07", "P", 10, 400, "hold", "Barrow"),
    (8, 104, "2025-08-08", "P", 10, 700, "x\nHOLD", "Barrow"),
    (9, 105, "2025-02-02", "K", 40, 5000, " HOLD", "Barrow"),
    (10, 105, "2025-01-15", "F", 60, 1000, None, "Barrow"),
    (11, 201, "2025-01-10", "F", 60, 100, None, "Hopfield"),
    (12, 201, "2025-01-10", "C", -30, 100, None, "Hopfield"),
    (13, 202, "2025-02-20", "P", 20, 100, None, "Hopfield"),
    (14, 202, "2025-03-31", "P", 30, 100, None, "Hopfield"),
    (15, 203, "2025-04-01", "S", 20, 100, None, "Hopfield"),
    (16, 301, "2025-02-20", "F", 25, 250, None, "Maltby"),
    (17, 301, "2025-02-19", "P", 50, 250, "HOLD\n", "Maltby"),
    (18, 302, "2025-12-31", "P", -10, 250, None, "Maltby"),
    (19, 302, "2026-01-01", "F", 5, 250, None, "Maltby"),
    (20, 401, "2025-01-01", "F", 10, 100, None, "Kilnsey"),
    (21, 401, "2025-04-01", "P", 10, 100, None, "Kilnsey"),
    (22, 402, "2025-12-31", "C", 5, 100, None, "Kilnsey"),
    (23, 501, "2025-03-15", "P", 500, 10000, None, "Ashford"),
    (24, 501, "2025-01-05", "F", 5, 10, None, "Ashford"),
]

_MEMBERSHIPS = [
    (1, "2024-01-31", 1000, "Elmfield"),
    (2, "2024-02-29", 500, "Fernside"),
    (3, "2025-03-15", 0, "Glenrock"),
    (4, "2025-06-01", 300, "Holloway"),
    (5, "2025-01-01", 9999, "Westgate"),
    (6, "2023-08-31", -100, "Holloway"),
]

_CLIMB_SESSIONS = [
    (11, 1, "2024-02-29", "B", 3, 400, None, "Crag"),
    (12, 1, "2024-03-31", "F", 2, -300, "", "Crag"),
    (13, 1, "2024-03-31", "L", 4, 700, " ", "Ledge"),
    (14, 1, "2024-05-01", "T", 1, 200, "ok", "Summit"),
    (15, 1, "2025-01-30", "A", 5, 200, None, "Crag"),
    (16, 1, "2025-02-01", "F", 3, 200, "late", "Crag"),
    (41, 1, "2024-06-01", "B", 3, 900, None, "Cave"),
    (21, 2, "2024-03-29", "B", 2, 600, None, "Crag"),
    (22, 2, "2024-03-01", "A", 1, -200, None, "Crag"),
    (23, 2, "2025-02-28", "L", 6, 300, "", "Crag"),
    (24, 2, "2025-03-01", "F", 6, -500, None, "Crag"),
    (25, 2, "2025-03-01", "A", 7, 0, None, "Crag"),
    (26, 2, "2025-04-01", "A", 4, 300, None, "Crag"),
    (31, 3, "2025-03-15", "B", 1, 50, None, "Summit"),
    (32, 3, "2025-03-10", "L", 2, 100, None, "Ledge"),
    (33, 3, "2025-04-14", "F", 2, 500, None, "Crag"),
    (51, 6, "2023-10-30", "L", 3, 150, None, "Summit"),
    (52, 6, "2023-11-01", "T", 2, -50, None, "Ledge"),
]

_GRITTING_RUNS = [
    (1, 10, "2025-01-05", "S", 2, -1000, None, "Saltgate"),
    (2, 10, "2025-01-06", "S", 8, 970, "HOLD", "Saltgate"),
    (3, 11, "2025-01-07", "S", 5, 20, "", "Saltgate"),
    (4, 11, "2025-01-08", "S", 3, -40, "hold", "Saltgate"),
    (5, 12, "2025-01-09", "S", 9, 5000, None, "Saltgate"),
    (6, 12, "2025-01-10", "S", 1, 100, None, "Saltgate"),
    (7, 12, "2025-01-11", "P", 4, 777, None, "Saltgate"),
    (8, 13, "2025-01-12", "W", 10, 300, None, "Saltgate"),
    (9, 20, "2024-02-27", "S", 4, 100, None, "Highmoor"),
    (10, 20, "2024-02-28", "S", 6, 100, " HOLD", "Highmoor"),
    (11, 21, "2024-02-28", "S", 3, 100, None, "Highmoor"),
    (12, 20, "2024-03-02", "S", 6, 100, "HOLD\nx", "Highmoor"),
    (13, 21, "2024-02-29", "P", 5, 100, None, "Highmoor"),
    (14, 21, "2024-02-20", "W", 5, 100, None, "Highmoor"),
    (15, 30, "2024-03-01", "S", 5, 100, None, "Lowfell"),
    (16, 30, "2024-03-03", "W", 40, 100, None, "Lowfell"),
    (17, 31, "2024-03-04", "W", -5, 100, None, "Lowfell"),
    (18, 40, "2024-12-30", "S", 7, 100, None, "Wolds"),
    (19, 40, "2025-01-02", "S", -2, 100, None, "Wolds"),
    (20, 50, "2025-01-01", "W", 100, 100, None, "Eastholm"),
    (21, 10, "2025-01-05", "S", 50, 100, None, "Eastholm"),
    (22, 40, "2025-01-02", "S", 4, 100, None, "Wolds"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the raw parents and details of the witness population of one business."""
    if domain == 66:
        return [], [(*row, _flagged_fill(row[6])) for row in _CASK_FILLS]
    if domain == 67:
        return list(_MEMBERSHIPS), [(*row, row[6] is None) for row in _CLIMB_SESSIONS]
    if domain == 68:
        return [], [(*row, row[6] == "HOLD") for row in _GRITTING_RUNS]
    raise ValueError(f"unknown domain {domain}")


def _flagged_fill(note: str | None) -> bool:
    """Return whether one line of the note, lines split on a line feed, is exactly HOLD."""
    return note is not None and "HOLD" in note.split("\n")
