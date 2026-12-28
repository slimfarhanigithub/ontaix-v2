"""Hand-written witness populations of the three businesses of the eleventh pipeline study.

Each population is small enough to compute every answer by hand. Rows in a place outside the release
(arena Polar, marina Kittiwake, county Eastmarch, studio Rubato) are part of the raw rows and are left
out by the release.
"""

_ICE_ROWS = [
    (101, 10, "2024-03-01", "O", 12, 5000, "warm-up", "Aurora"),
    (102, 10, "2024-03-02", "O", 40, 4999, None, "Aurora"),
    (103, 10, "2024-03-03", "O", -13, 7000, "", "Aurora"),
    (104, 10, "2024-03-04", "O", 9, 6000, "  ", "Aurora"),
    (105, 10, "2024-03-05", "O", 9, 5500, None, "Aurora"),
    (106, 10, "2024-03-06", "O", 15, 8000, "edge drills", "Aurora"),
    (107, 10, "2024-03-07", "O", 20, 9000, None, "Aurora"),
    (108, 10, "2024-03-08", "O", 30, 12000, "full", "Aurora"),
    (109, 10, "2024-03-09", "O", 35, 5200, None, "Aurora"),
    (110, 99, "2024-03-10", "O", 50, 9000, None, "Polar"),
    (111, 10, "2024-03-11", "Z", 60, 9000, "resurface", "Aurora"),
    (201, 20, "2024-05-10", "H", 8, 10000, "jumps", "Glacier"),
    (202, 20, "2024-05-10", "H", 6, 8000, None, "Frost"),
    (203, 20, "2024-05-11", "H", 7, 9000, "spins", "Aurora"),
    (204, 20, "2024-05-12", "H", 5, 7000, None, "Boreal"),
    (211, 21, "2024-05-10", "H", 4, 5000, "", "Glacier"),
    (212, 21, "2024-05-13", "H", 3, 8000, None, "Frost"),
    (213, 21, "2024-05-13", "N", 10, 2000, "ice fault", "Frost"),
    (214, 21, "2024-05-14", "H", 2, 3000, None, "Boreal"),
    (215, 21, "2024-05-14", "H", -1, -3000, "correction", "Boreal"),
    (216, 21, "2024-05-20", "N", 1, 6000, None, "Glacier"),
    (221, 22, "2024-05-15", "H", 2, 1000, "pairs", "Frost"),
    (222, 22, "2024-05-16", "H", 11, 6000, None, "Aurora"),
    (223, 22, "2024-05-16", "H", -2, -4000, "refund", "Aurora"),
    (231, 23, "2024-05-17", "H", 4, -500, None, "Aurora"),
    (232, 23, "2024-05-17", "H", 9, 3000, None, "Polar"),
    (233, 24, "2024-05-18", "H", 1, 20000, "guest", "Polar"),
    (301, 30, "2024-06-01", "E", 5, 1000, None, "Glacier"),
    (302, 30, "2024-06-01", "Z", 6, 1500, "\t", "Glacier"),
    (303, 30, "2024-06-01", "O", 7, 2000, None, "Boreal"),
    (401, 40, "2024-07-01", "O", 2, 3000, None, "Frost"),
    (402, 40, "2024-07-02", "Z", 3, 1000, "", "Boreal"),
    (403, 40, "2024-07-03", "E", 4, 2000, None, "Boreal"),
    (411, 41, "2024-07-05", "O", 2, 4000, None, "Glacier"),
    (412, 41, "2024-07-06", "Z", 3, 6000, "", "Aurora"),
    (413, 41, "2024-07-07", "Z", -1, -3000, None, "Aurora"),
]

_LEASES = [
    (1, "2024-01-05", 50000, "Avonshire"),
    (2, "2024-01-06", 12000, "Avonshire"),
    (3, "2024-01-06", 30000, "Avonshire"),
    (4, "2024-01-08", 10000, "Brackley"),
    (5, "2024-01-07", -2000, "Brackley"),
    (6, "2024-01-09", 7000, "Brackley"),
    (7, "2024-01-10", 15000, "Cresswell"),
    (8, "2024-01-11", 8000, "Dunholme"),
    (9, "2024-01-12", 9000, "Dunholme"),
    (10, "2024-01-13", 4000, "Eastmarch"),
]

_CALL_ROWS = [
    (1001, 1, "2024-02-10", "M", 3, 1000, None, "Puffin"),
    (1002, 1, "2024-02-10", "A", 2, 400, "HOLD", "Gannet"),
    (1003, 1, "2024-02-11", "D", 2, 600, None, "Cormorant"),
    (1011, 3, "2024-03-01", "M", 8, 500, "hold", "Gannet"),
    (1012, 3, "2024-03-01", "R", 1, 300, None, "Gannet"),
    (1013, 3, "2024-03-02", "M", 2, 900, "", "Puffin"),
    (1014, 3, "2024-03-03", "O", 3, 800, "HOLD ", "Cormorant"),
    (1021, 5, "2024-04-01", "M", 9, 700, None, "Gannet"),
    (1022, 5, "2024-04-01", "M", 5, -200, " HOLD", "Puffin"),
    (1023, 5, "2024-04-01", "A", 1, 250, None, "Cormorant"),
    (1024, 5, "2024-04-02", "M", 4, 2000, "HOLD", "Gannet"),
    (1031, 4, "2024-04-05", "M", 4, 3000, None, "Cormorant"),
    (1032, 4, "2024-04-05", "M", 4, 5000, None, "Kittiwake"),
    (1033, 4, "2024-04-06", "A", 4, 1500, "HOLDING", "Puffin"),
    (1041, 7, "2024-05-01", "D", 2, 1200, "HOLD", "Gannet"),
    (1042, 7, "2024-05-02", "O", 3, 900, "HOLD", "Puffin"),
    (1043, 7, "2024-05-02", "M", 6, -400, None, "Cormorant"),
    (1044, 7, "2024-05-03", "R", 1, 350, None, "Gannet"),
    (1051, 9, "2024-06-01", "A", 2, 100, "HOLD", "Gannet"),
    (1052, 9, "2024-06-01", "A", 3, 200, None, "Gannet"),
    (1053, 9, "2024-06-02", "D", 2, 300, None, "Puffin"),
    (1054, 9, "2024-06-03", "D", 2, 9000, "HOLD", "Kittiwake"),
]

_TUNING_ROWS = [
    (1, 1, "2024-01-15", "T", 220, 8000, "even", "Allegro"),
    (2, 1, "2024-02-20", "T", 220, 9500, None, "Vivace"),
    (3, 2, "2024-03-31", "T", 230, 9000, "", "Allegro"),
    (4, 2, "2024-04-01", "T", 230, 12000, " \t ", "Allegro"),
    (5, 3, "2024-09-30", "T", -230, 10000, "correction", "Vivace"),
    (6, 3, "2024-10-01", "T", 240, 7999, None, "Allegro"),
    (7, 4, "2024-06-10", "T", 210, 9000, "\n", "Rubato"),
    (8, 4, "2024-06-11", "T", 210, 9100, None, "Rubato"),
    (9, 4, "2024-07-01", "V", 200, 9000, "bright", "Allegro"),
    (10, 5, "2024-11-05", "T", 88, 6000, None, "Largo"),
    (11, 5, "2024-12-10", "R", 88, 15000, "hammer", "Largo"),
    (12, 5, "2025-01-03", "T", 88, 7000, "\t", "Presto"),
    (13, 6, "2024-05-05", "V", 150, 4000, None, "Presto"),
    (14, 6, "2024-05-06", "T", 150, -1500, "refund", "Presto"),
    (15, 6, "2024-08-08", "F", 150, 0, None, "Adagio"),
    (16, 6, "2024-08-09", "X", 150, 0, "  ", "Adagio"),
    (17, 7, "2024-02-29", "T", 200, 11000, "leap", "Adagio"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the raw parents and details of the witness population of one business."""
    if domain == 63:
        return [], [(*row, _unbriefed(row[6])) for row in _ICE_ROWS]
    if domain == 64:
        return list(_LEASES), [(*row, _held_call(row[6])) for row in _CALL_ROWS]
    if domain == 65:
        return [], [(*row, _unrecorded(row[6])) for row in _TUNING_ROWS]
    raise ValueError(f"unknown domain {domain}")


def _unbriefed(note: str | None) -> bool:
    return note is None


def _held_call(note: str | None) -> bool:
    return note == "HOLD"


def _unrecorded(note: str | None) -> bool:
    return note is None or note.strip(" \t") == ""
