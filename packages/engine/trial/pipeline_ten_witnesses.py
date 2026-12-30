"""Hand-written witness populations of the three businesses of the sixth multistage study.

Each population is small enough to compute every answer by hand. Rows outside the listed places
(bakery Rye, kennel Elm, suburb Oakfield, district Docks) are part of the raw population and are
left out by the release.
"""

_BAKES_60: list[tuple] = [
    (1, 1, "2024-03-01", "U", 10, 1299, "HOLD", "Barley"),
    (2, 1, "2024-03-02", "U", 12, -150, None, "Millet"),
    (3, 2, "2024-03-03", "U", 9, 5000, "", "Barley"),
    (4, 2, "2024-03-04", "U", 15, 2550, None, "Spelt"),
    (5, 3, "2024-03-05", "B", 20, 3000, "hold", "Millet"),
    (6, 3, "2024-03-06", "U", 11, 99, None, "Millet"),
    (7, 4, "2024-03-07", "U", 30, 4000, None, "Rye"),
    (11, 10, "2024-04-01", "P", 8, 800, None, "Millet"),
    (12, 10, "2024-04-02", "B", 12, 1200, None, "Millet"),
    (13, 10, "2024-04-03", "P", 5, 500, None, "Spelt"),
    (14, 10, "2024-04-04", "B", 7, 700, " HOLD", "Spelt"),
    (15, 11, "2024-04-01", "B", 6, 600, None, "Millet"),
    (16, 11, "2024-04-02", "P", 6, 650, None, "Spelt"),
    (17, 12, "2024-04-01", "B", 9, 900, None, "Millet"),
    (18, 12, "2024-04-02", "P", 3, 300, None, "Millet"),
    (19, 12, "2024-04-03", "B", 4, 400, None, "Spelt"),
    (20, 13, "2024-04-01", "P", 2, 200, None, "Millet"),
    (21, 13, "2024-04-02", "B", -1, -100, None, "Spelt"),
    (22, 13, "2024-04-03", "D", -5, -500, "HOLDS", "Spelt"),
    (23, 14, "2024-04-01", "B", 5, 500, None, "Millet"),
    (24, 14, "2024-04-02", "P", 1, 100, None, "Rye"),
    (31, 20, "2024-02-27", "S", 5, 500, None, "Emmer"),
    (32, 20, "2024-03-01", "D", 5, 500, None, "Emmer"),
    (33, 20, "2024-03-02", "D", 5, 500, None, "Barley"),
    (34, 20, "2024-02-27", "D", 5, 500, None, "Emmer"),
    (35, 21, "2024-05-10", "S", 4, 400, None, "Emmer"),
    (36, 21, "2024-05-11", "S", 4, 400, None, "Spelt"),
    (37, 21, "2024-05-12", "D", 4, 400, None, "Barley"),
    (38, 22, "2024-06-01", "S", 3, 300, None, "Rye"),
    (39, 22, "2024-06-02", "D", 3, 300, None, "Barley"),
    (40, 23, "2024-07-01", "D", 2, 200, None, "Emmer"),
    (41, 23, "2024-07-02", "S", 2, 200, None, "Emmer"),
    (42, 25, "2024-05-12", "D", 4, 400, None, "Spelt"),
    (51, 30, "2024-09-10", "S", 6, 600, None, "Barley"),
    (52, 31, "2024-09-10", "S", 6, 600, None, "Barley"),
    (53, 30, "2024-09-12", "S", 6, 600, None, "Barley"),
    (54, 32, "2024-09-11", "S", 6, 600, None, "Spelt"),
    (55, 33, "2024-09-13", "S", 6, 600, None, "Rye"),
    (56, 34, "2024-09-10", "U", 7, 700, None, "Spelt"),
    (57, 35, "2024-09-10", "U", -2, -200, None, "Millet"),
    (58, 34, "2024-09-12", "U", 4, 400, None, "Emmer"),
    (59, 36, "2024-09-10", "U", 50, -1, None, "Barley"),
    (60, 35, "2024-09-11", "U", 6, 600, None, "Spelt"),
    (61, 36, "2024-09-13", "U", 8, 800, None, "Millet"),
    (62, 34, "2024-09-12", "B", 9, 900, None, "Spelt"),
    (63, 37, "2024-09-10", "U", 11, 1100, None, "Rye"),
]

_STAYS_61: list[tuple] = [
    (1, "2024-01-05", 1000, "Ashgrove"),
    (2, "2024-01-06", 2000, "Kingsmead"),
    (3, "2024-01-07", -400, "Redhill"),
    (4, "2024-01-08", 0, "Thornbury"),
    (5, "2024-01-09", 800, "Ashgrove"),
    (6, "2024-01-10", 500, "Kingsmead"),
    (7, "2024-01-11", 300, "Redhill"),
    (8, "2024-01-12", 100, "Oakfield"),
    (9, "2024-02-01", 1500, "Thornbury"),
    (10, "2024-02-02", 700, "Redhill"),
    (12, "2024-02-04", 400, "Ashgrove"),
]

_VISITS_61: list[tuple] = [
    (1, 1, "2024-01-31", "W", 30, 250, None, "Birch"),
    (2, 1, "2024-02-01", "G", 10, 249, "", "Hazel"),
    (3, 1, "2024-03-15", "F", 5, 900, " \t ", "Birch"),
    (4, 2, "2024-03-10", "W", 40, 600, "ok", "Hazel"),
    (5, 2, "2025-03-10", "W", 25, 900, " fed ", "Rowan"),
    (16, 2, "2024-04-02", "F", 5, 100, None, "Birch"),
    (6, 3, "2024-05-01", "G", 0, -100, None, "Birch"),
    (7, 3, "2024-05-31", "W", -20, -150, "\t", "Hazel"),
    (17, 3, "2024-05-15", "F", 5, 200, None, "Birch"),
    (8, 4, "2024-06-10", "W", 15, 5, None, "Birch"),
    (13, 4, "2024-07-10", "G", 100, 300, None, "Rowan"),
    (14, 4, "2024-08-10", "W", 90, 400, None, "Elm"),
    (9, 8, "2024-01-20", "W", 500, 1000, None, "Elm"),
    (10, 5, "2024-09-01", "W", 20, 100, None, "Rowan"),
    (11, 5, "2024-10-01", "W", 15, 100, "x", "Rowan"),
    (12, 6, "2024-11-01", "W", -10, 100, None, "Hazel"),
    (20, 9, "2024-08-05", "F", 5, 100, None, "Rowan"),
    (21, 9, "2024-08-05", "F", 5, 100, None, "Birch"),
    (22, 9, "2024-08-06", "T", 5, 100, None, "Hazel"),
    (23, 10, "2024-08-10", "F", 5, 100, None, "Elm"),
    (24, 10, "2024-08-11", "F", 5, 100, None, "Rowan"),
    (25, 10, "2024-08-12", "T", 5, 100, None, "Birch"),
    (28, 12, "2024-08-25", "F", 5, 100, None, "Hazel"),
    (29, 12, "2024-08-26", "F", 5, 100, None, "Rowan"),
]

_ROUNDS_62: list[tuple] = [
    (1, 1, "2024-01-10", "C", 70, 7000, None, "Tannery"),
    (2, 1, "2024-01-11", "C", 60, 6000, "late\nHOLD", "Tannery"),
    (3, 2, "2024-01-12", "C", 60, 6000, "HOLD ", "Chapel"),
    (4, 2, "2024-01-13", "C", -5, -500, "hold", "Chapel"),
    (5, 3, "2024-01-14", "P", 40, 4000, "HOLD", "Tannery"),
    (6, 3, "2024-01-15", "C", 30, 3000, "", "Market"),
    (7, 4, "2024-01-16", "C", 80, 8000, None, "Docks"),
    (10, 10, "2024-02-01", "R", 20, 500, None, "Market"),
    (11, 10, "2024-02-08", "C", 10, 1000, None, "Market"),
    (12, 10, "2024-02-09", "C", 10, 1000, "HOLD\r\nnext", "Foundry"),
    (13, 10, "2024-02-01", "C", 10, 1000, None, "Mill"),
    (14, 11, "2024-02-27", "R", 20, 500, None, "Foundry"),
    (15, 11, "2024-02-28", "R", 20, 500, None, "Mill"),
    (16, 11, "2024-03-01", "C", 10, 1000, None, "Market"),
    (17, 12, "2024-03-05", "R", 20, 500, None, "Docks"),
    (18, 12, "2024-03-06", "C", 10, 1000, None, "Market"),
    (19, 13, "2024-03-10", "C", 10, 1000, None, "Foundry"),
    (20, 13, "2024-03-11", "R", 20, 500, None, "Chapel"),
    (21, 14, "2024-12-28", "R", 20, 500, None, "Tannery"),
    (22, 14, "2025-01-04", "C", 10, 1000, None, "Foundry"),
    (30, 20, "2024-05-10", "R", 20, 500, None, "Tannery"),
    (31, 21, "2024-05-10", "R", 20, 500, None, "Mill"),
    (32, 22, "2024-05-03", "R", 20, 500, None, "Chapel"),
    (33, 22, "2024-05-03", "R", 20, 500, None, "Market"),
    (34, 22, "2024-05-03", "C", 50, 5000, None, "Mill"),
    (35, 22, "2024-05-04", "C", 9, 900, None, "Docks"),
    (36, 22, "2024-05-20", "C", 12, 1200, None, "Mill"),
    (37, 22, "2024-06-01", "C", -3, -300, None, "Foundry"),
    (38, 22, "2024-05-21", "P", 40, 4000, None, "Market"),
    (39, 22, "2024-04-01", "C", 7, 700, None, "Market"),
    (40, 20, "2024-05-11", "C", 25, 2500, None, "Foundry"),
    (41, 21, "2024-05-12", "C", 15, 1500, None, "Market"),
    (42, 23, "2024-04-20", "R", 20, 500, None, "Docks"),
    (43, 23, "2024-04-20", "R", 20, 500, None, "Docks"),
    (44, 23, "2024-04-20", "R", 20, 500, None, "Docks"),
    (45, 23, "2024-04-21", "C", 33, 3300, None, "Market"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the raw parents and detail rows of the witness population of one business."""
    if domain == 60:
        return [], [(*row, _held_bake(row[6])) for row in _BAKES_60]
    if domain == 61:
        return list(_STAYS_61), [(*row, _unlogged(row[6])) for row in _VISITS_61]
    if domain == 62:
        return [], [(*row, _flagged_round(row[6])) for row in _ROUNDS_62]
    raise ValueError(f"unknown domain {domain}")


def _held_bake(note: str | None) -> bool:
    """True when the note is exactly HOLD, as its entire value."""
    return note == "HOLD"


def _unlogged(note: str | None) -> bool:
    """True when the note is absent, empty, or made only of spaces and tabs."""
    return note is None or note.strip(" \t") == ""


def _flagged_round(note: str | None) -> bool:
    """True when one line of the note, lines separated by a line feed, is exactly HOLD."""
    return note is not None and "HOLD" in note.split("\n")
