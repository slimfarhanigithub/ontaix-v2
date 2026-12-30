"""Hand-written witness populations of the twelfth multistage study, one per business."""

_TRAM_DEPARTURES = [
    (1, 1, "2020-01-10", "B", 10, 500, None, "Tanner"),
    (2, 2, "2020-01-10", "D", 12, 300, "x", "Tanner"),
    (3, 1, "2020-01-31", "D", 12, -200, "", "Tanner"),
    (4, 3, "2020-01-31", "R", 5, 700, "  ", "Tanner"),
    (5, 2, "2020-02-29", "T", 15, 1000, None, "Tanner"),
    (6, 2, "2021-03-05", "W", 4, 250, "late", "Weaver"),
    (7, 3, "2021-03-05", "D", 1, -150, None, "Weaver"),
    (8, 3, "2021-03-20", "D", 9, 400, "ok", "Weaver"),
    (9, 1, "2021-04-01", "B", 9, 600, None, "Weaver"),
    (10, 1, "2022-12-31", "D", 7, 800, None, "Cooper"),
    (11, 3, "2023-01-01", "D", 8, 350, "a", "Cooper"),
    (12, 3, "2023-01-15", "R", 6, 120, None, "Cooper"),
    (13, 2, "2024-06-30", "D", 3, 900, "HOLD", "Fletcher"),
    (14, 1, "2024-06-30", "D", 3, 100, None, "Fletcher"),
    (15, 1, "2020-01-31", "D", 30, 5000, None, "Mason"),
    (16, 3, "2024-06-30", "D", 20, 2000, None, "Mason"),
    (17, 2, "2024-01-05", "B", 1, 50, None, "Fletcher"),
    (18, 2, "2020-01-20", "D", 2, 75, None, "Weaver"),
    (19, 3, "2021-04-01", "R", -1, -90, None, "Weaver"),
]

_FLOCK_REGISTRATIONS = [
    (101, "2021-02-10", 1001, "Allendale"),
    (102, "2022-05-01", 500, "Bowmont"),
    (103, "2023-07-15", 2400, "Coquet"),
    (104, "2020-03-03", -300, "Derwent"),
    (105, "2024-11-20", 800, "Allendale"),
    (106, "2021-06-01", 9000, "Eskdale"),
    (107, "2025-01-10", 600, "Bowmont"),
]

_SHEEP_SHEARINGS = [
    (201, 101, "2021-03-01", "S", 15, 1500, " \t", "Sheepwash"),
    (202, 101, "2022-08-08", "G", 6, 640, "checked", "Sheepwash"),
    (203, 101, "2023-07-15", "G", 5, 520, "ok", "Lowfold"),
    (204, 101, "2021-02-28", "B", 10, 300, "fine", "Hilltop"),
    (205, 102, "2022-05-01", "S", 3, 330, None, "Sheepwash"),
    (206, 102, "2024-02-29", "G", 10, -400, "x", "Lowfold"),
    (207, 102, "2023-01-10", "B", 6, 250, "y", "Lowfold"),
    (208, 103, "2023-09-01", "S", 8, 800, "good", "Lowfold"),
    (209, 103, "2025-10-31", "B", 0, 450, "done", "Hilltop"),
    (210, 103, "2024-04-04", "R", 20, 700, "rej", "Sheepwash"),
    (211, 103, "2024-05-05", "S", 7, 1200, None, "Ridgeway"),
    (212, 104, "2021-03-01", "S", -10, -250, "", "Hilltop"),
    (213, 104, "2020-07-07", "P", 5, 100, "p", "Sheepwash"),
    (214, 104, "2023-07-20", "S", 4, 160, "far", "Ridgeway"),
    (215, 106, "2023-08-01", "S", 25, 5000, None, "Ridgeway"),
    (216, 107, "2025-03-01", "S", 10, 900, "fine", "Sheepwash"),
    (217, 107, "2025-11-01", "B", 15, 610, "late", "Lowfold"),
]

_LIBRARY_LOANS = [
    (1, 21, "2019-01-05", "I", 3, 0, None, "Eastgate"),
    (2, 22, "2019-02-10", "R", 15, 0, "HOLD", "Northgate"),
    (3, 23, "2020-12-15", "N", 12, 0, "hold", "Westgate"),
    (4, 21, "2021-02-28", "I", 18, 0, " HOLD", "Eastgate"),
    (5, 24, "2021-03-01", "I", 50, 0, "", "Southgate"),
    (6, 25, "2022-06-10", "I", -3, 0, None, "Riverside"),
    (7, 22, "2022-12-01", "I", 25, 0, "HOLDS", "Northgate"),
    (8, 23, "2023-01-31", "N", 10, 999, None, "Southgate"),
    (9, 21, "2023-12-31", "I", 15, 0, None, "Eastgate"),
    (10, 22, "2024-02-29", "I", 20, 0, "HOLD", "Northgate"),
    (11, 24, "2026-12-20", "I", 5, 0, None, "Northgate"),
    (12, 26, "2026-12-05", "I", 100, 0, None, "Harbour"),
    (13, 25, "2021-05-05", "R", 9, 0, None, "Riverside"),
    (14, 21, "2022-09-09", "R", 6, 0, None, "Eastgate"),
    (15, 24, "2023-03-03", "R", 4, 0, None, "Southgate"),
    (16, 11, "2020-07-01", "L", 1, 900, None, "Northgate"),
    (17, 12, "2025-06-30", "L", 1, 800, None, "Eastgate"),
    (18, 13, "2021-08-15", "O", 1, 700, "HOLD", "Northgate"),
    (19, 14, "2022-01-20", "O", 1, 650, None, "Eastgate"),
    (20, 11, "2022-11-11", "L", 1, 600, None, "Eastgate"),
    (21, 12, "2023-04-04", "O", 1, 500, None, "Riverside"),
    (22, 12, "2023-10-10", "L", 1, 450, None, "Riverside"),
    (23, 15, "2024-02-02", "O", 1, 400, None, "Westgate"),
    (24, 11, "2024-05-05", "O", 1, 350, None, "Northgate"),
    (25, 13, "2024-08-08", "L", 1, 300, None, "Southgate"),
    (26, 15, "2024-12-12", "O", 1, 250, None, "Riverside"),
    (27, 14, "2025-01-15", "O", 1, 200, None, "Southgate"),
    (28, 13, "2025-03-03", "O", 1, 200, None, "Eastgate"),
    (29, 15, "2021-01-01", "O", 1, -950, None, "Northgate"),
    (30, 14, "2020-06-30", "O", 1, 1000, None, "Westgate"),
    (31, 15, "2025-07-01", "L", 1, 1100, None, "Eastgate"),
    (32, 16, "2023-06-06", "O", 1, 5000, None, "Harbour"),
    (33, 13, "2022-02-02", "L", 1, 100, None, "Harbour"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return (parents, details) of the witness population of one business, before release filtering."""
    if domain == 78:
        return [], [(*row, _unlogged_departure(row[6])) for row in _TRAM_DEPARTURES]
    if domain == 79:
        details = [(*row, _unchecked_fleece(row[6])) for row in _SHEEP_SHEARINGS]
        return list(_FLOCK_REGISTRATIONS), details
    if domain == 80:
        return [], [(*row, _held_loan(row[6])) for row in _LIBRARY_LOANS]
    raise ValueError(f"unknown domain {domain}")


def _unlogged_departure(note: str | None) -> bool:
    return note is None


def _unchecked_fleece(note: str | None) -> bool:
    return note is None or note.strip(" \t") == ""


def _held_loan(note: str | None) -> bool:
    return note == "HOLD"
