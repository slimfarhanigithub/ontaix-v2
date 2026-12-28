"""Hand-written witness populations of businesses 54, 55 and 56.

Each population is small enough to compute by hand. Rows outside the listed places are included and the
release leaves them out.
"""

from __future__ import annotations

_HIVES = [
    (1, 1, "2024-02-28", "Q", 6, 3000, None, "Clover"),
    (2, 1, "2024-03-01", "H", 4, 200, "", "Heather"),
    (3, 1, "2024-02-29", "Q", 8, -300, "  ", "Linden"),
    (4, 2, "2024-03-10", "Q", 5, 9000, None, "Clover"),
    (5, 2, "2024-03-12", "Q", 10, 2500, "treated", "Linden"),
    (6, 2, "2024-03-15", "Q", 9, 12000, None, "Heather"),
    (7, 3, "2024-04-02", "S", 7, 20000, None, "Clover"),
    (8, 3, "2024-04-20", "Q", 12, -800, None, "Acacia"),
    (9, 4, "2024-12-30", "H", 2, 0, None, "Clover"),
    (10, 4, "2025-01-02", "H", 6, 150, "calm", "Clover"),
    (11, 4, "2025-01-02", "R", 4, 400, None, "Heather"),
    (12, 5, "2024-05-01", "D", 7, 1200, None, "Clover"),
    (13, 5, "2024-05-01", "D", -3, -1200, "correction", "Clover"),
    (14, 5, "2024-05-01", "H", 3, 0, None, "Heather"),
    (15, 6, "2024-06-01", "D", 9, 50000, None, "Clover"),
    (16, 6, "2024-06-03", "H", 7, 100, "", "Heather"),
    (17, 6, "2024-06-30", "H", 10, 0, None, "Sage"),
    (18, 7, "2024-07-01", "H", 4, 0, None, "Sage"),
    (19, 7, "2024-07-01", "S", -2, 700, None, "Sage"),
    (20, 7, "2024-07-31", "H", 1, 0, "None", "Sage"),
    (21, 7, "2024-08-01", "Q", 5, 900, None, "Sage"),
    (22, 8, "2024-09-01", "H", 20, 0, None, "Acacia"),
]

_BOOKINGS = [
    (1, "2026-03-03", 5000, "Harbour"),
    (2, "2026-03-31", -1000, "Old Town"),
    (3, "2026-01-15", 3000, "Riverside"),
    (4, "2025-12-20", 2400, "North Bank"),
    (5, "2026-02-10", 4000, "Harbour"),
    (6, "2026-02-01", 9000, "Uplands"),
    (7, "2026-04-05", 1000, "Old Town"),
]

_SERVICES = [
    (101, 1, "2026-03-28", "S", 60, 10000, None, "Saffron"),
    (102, 1, "2026-04-02", "S", 40, 8000, "HOLD", "Juniper"),
    (103, 2, "2026-04-01", "S", 120, 6000, "hold", "Saffron"),
    (104, 2, "2026-04-03", "S", -30, -2000, "correction", "Fennel"),
    (105, 3, "2026-01-20", "P", 150, 1000, "", "Saffron"),
    (106, 3, "2027-01-15", "S", 50, 7000, " HOLD", "Juniper"),
    (107, 4, "2025-12-31", "S", 110, 9000, None, "Fennel"),
    (108, 4, "2026-01-01", "S", 5, 5000, "HOLD\n", "Saffron"),
    (109, 6, "2026-02-01", "S", 200, 15000, None, "Clove"),
    (110, 7, "2026-04-30", "V", 100, 5000, None, "Saffron"),
    (111, 7, "2026-04-05", "S", 100, 3000, "HOLD", "Clove"),
    (112, 1, "2026-03-03", "S", 0, 7000, None, "Fennel"),
    (113, 1, "2026-03-15", "K", 20, 12000, None, "Saffron"),
    (114, 1, "2026-05-02", "F", 10, 9500, None, "Juniper"),
]

_CROSSINGS = [
    (1, 1, "2024-01-05", "T", 40, 5000, None, "Shingle"),
    (2, 1, "2024-01-06", "L", 5, 6500, "HOLD", "Shingle"),
    (3, 2, "2024-01-07", "T", 20, 3000, "", "Shingle"),
    (4, 2, "2024-01-08", "D", 41, 9000, None, "Shingle"),
    (5, 3, "2024-01-09", "B", 4, 8000, None, "Shingle"),
    (6, 3, "2024-01-10", "X", 20, 7000, None, "Shingle"),
    (7, 4, "2024-01-11", "T", 10, 6000, None, "Pebble"),
    (8, 4, "2024-01-12", "T", 20, 9125, None, "Gull"),
    (9, 1, "2024-02-01", "T", 12, 1000, "a\nHOLD", "Saltmarsh"),
    (10, 2, "2024-01-31", "T", 12, 2000, "\nHOLD\n", "Saltmarsh"),
    (11, 3, "2024-02-29", "X", 8, 4000, "HOLD ", "Saltmarsh"),
    (12, 5, "2024-03-01", "L", 6, -500, None, "Saltmarsh"),
    (13, 4, "2024-02-15", "T", 15, 2500, "hold", "Saltmarsh"),
    (14, 5, "2024-03-01", "T", 30, 1500, None, "Kestrel"),
    (15, 6, "2024-03-10", "T", 10, 3500, None, "Pebble"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the parents and the raw detail rows of the witness population of one business."""
    if domain == 54:
        return [], [(*row, _silent_visit(row[6])) for row in _HIVES]
    if domain == 55:
        return list(_BOOKINGS), [(*row, _chef_hold(row[6])) for row in _SERVICES]
    if domain == 56:
        return [], [(*row, _manifest_hold(row[6])) for row in _CROSSINGS]
    raise ValueError(f"unknown domain {domain}")


def _silent_visit(note: str | None) -> bool:
    return note is None


def _chef_hold(note: str | None) -> bool:
    return note == "HOLD"


def _manifest_hold(note: str | None) -> bool:
    return note is not None and "HOLD" in note.split("\n")
