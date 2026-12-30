"""Hand-written witness populations of the three businesses of the multistage study."""

_LOCK_PASSAGES = [
    (1, 101, "2019-03-10", "C", 2, 1500, "HOLD", "Anchor"),
    (2, 101, "2020-05-05", "C", 3, 2200, None, "Beacon"),
    (3, 101, "2019-06-06", "W", 1, 0, "", "Anchor"),
    (4, 102, "2021-02-14", "C", 4, 3000, "hold", "Capstan"),
    (5, 102, "2021-06-01", "C", -3, -1200, None, "Anchor"),
    (6, 103, "2020-03-01", "C", 5, 4000, " HOLD", "Davit"),
    (7, 103, "2022-12-31", "C", 1, 900, None, "Beacon"),
    (8, 104, "2019-01-05", "W", 1, 500, None, "Anchor"),
    (9, 104, "2020-07-07", "W", 2, 700, "HOLDS", "Beacon"),
    (10, 105, "2025-04-04", "C", 3, 1800, None, "Capstan"),
    (11, 105, "2021-01-03", "C", 1, 600, "HOLD", "Zenith"),
    (12, 105, "2026-02-02", "E", 1, 300, None, "Davit"),
    (13, 106, "2024-01-01", "C", 6, 5000, None, "Anchor"),
    (14, 106, "2025-03-03", "T", 2, 0, "", "Beacon"),
    (15, 107, "2022-12-31", "C", 2, 1100, None, "Davit"),
    (16, 107, "2026-12-31", "C", 2, 1100, "HOLD", "Capstan"),
    (17, 107, "2023-08-08", "S", 1, 0, None, "Anchor"),
    (18, 108, "2026-05-05", "W", 1, 200, None, "Beacon"),
    (19, 108, "2026-06-06", "W", 1, 200, None, "Anchor"),
    (20, 109, "2019-11-11", "E", 2, 800, None, "Davit"),
    (21, 109, "2021-11-11", "T", 1, 0, None, "Capstan"),
    (22, 109, "2022-01-15", "S", 2, 400, None, "Anchor"),
    (23, 110, "2023-02-02", "W", 1, 100, None, "Beacon"),
    (24, 110, "2024-03-03", "E", 1, 100, None, "Zenith"),
    (25, 111, "2024-06-06", "W", 1, 100, None, "Davit"),
    (26, 111, "2025-09-09", "W", 1, 100, None, "Zenith"),
]

_STUDIO_LEASES = [
    (1, "2019-04-01", 500000, "Alderton"),
    (2, "2023-06-15", -20000, "Beckford"),
    (3, "2020-01-10", 30000, "Calloway"),
    (4, "2024-02-29", 40000, "Dunsfold"),
    (5, "2019-01-01", 10000, "Alderton"),
    (6, "2019-02-02", 15000, "Beckford"),
    (7, "2020-05-05", 5000, "Calloway"),
    (8, "2021-07-07", 7000, "Dunsfold"),
    (9, "2019-03-03", 9000, "Eastmere"),
]

_KILN_FIRINGS = [
    (10, 5, "2020-01-01", "F", 100, 50000, None, "Basalt"),
    (11, 5, "2020-01-10", "U", 5, 100, "HOLD", "Ember"),
    (12, 5, "2020-02-10", "U", -2, 200, "glaze ok\nHOLD", "Flint"),
    (13, 5, "2020-03-10", "L", 9, 400, "HOLD \nkiln", "Ember"),
    (14, 5, "2020-04-10", "U", 4, 800, "hold", "Ember"),
    (15, 5, "2020-05-10", "F", 7, 1600, "", "Ember"),
    (16, 5, "2020-05-10", "F", 7, 3200, None, "Slate"),
    (17, 5, "2020-06-10", "U", 1, -6400, "HOLD\r\nkiln", "Flint"),
    (21, 6, "2019-05-05", "F", 10, 1000, None, "Ember"),
    (22, 6, "2019-06-06", "F", 3, 1000, None, "Flint"),
    (23, 6, "2021-03-03", "F", -5, 1000, None, "Ember"),
    (24, 6, "2022-04-04", "F", 2, 1000, None, "Ember"),
    (25, 6, "2022-05-05", "F", 4, 1000, "HOLDING", "Slate"),
    (26, 6, "2024-07-07", "F", 6, 10000, None, "Slate"),
    (31, 7, "2024-08-08", "F", 5, 700, None, "Ember"),
    (32, 7, "2025-01-15", "F", 10, 700, None, "Ember"),
    (33, 7, "2025-02-15", "F", -2, 700, None, "Ember"),
    (34, 7, "2025-03-15", "F", 9, 700, None, "Flint"),
    (35, 7, "2026-01-20", "F", 4, 9000, None, "Ember"),
    (41, 1, "2021-04-01", "G", 2, 300, None, "Flint"),
    (42, 1, "2022-03-31", "G", 3, 300, None, "Flint"),
    (43, 1, "2022-05-05", "G", 1, 300, None, "Ember"),
    (44, 1, "2026-03-03", "F", -6, 300, None, "Ember"),
    (45, 1, "2026-04-04", "F", 3, 300, None, "Flint"),
    (51, 2, "2023-02-01", "G", 2, 250, None, "Flint"),
    (52, 2, "2023-07-01", "L", 3, 250, None, "Ember"),
    (53, 2, "2023-08-01", "U", 6, 250, None, "Ember"),
    (54, 2, "2023-09-01", "G", 2, 250, None, "Basalt"),
    (61, 3, "2020-12-31", "G", 1, 150, None, "Flint"),
    (62, 3, "2021-01-05", "L", -4, 150, None, "Flint"),
    (63, 3, "2021-02-05", "U", -3, 150, None, "Flint"),
    (64, 3, "2021-03-05", "U", 3, 150, None, "Slate"),
    (71, 4, "2024-04-01", "G", 2, 400, None, "Flint"),
    (72, 4, "2024-05-05", "U", 8, 400, None, "Slate"),
    (73, 4, "2024-06-06", "L", 2, 400, None, "Basalt"),
    (74, 4, "2024-07-07", "U", 5, 400, None, "Basalt"),
]

_BRIDGE_SURVEYS = [
    (1, 208, "2021-03-01", "H", 4, 100250, None, "Weirside"),
    (2, 208, "2024-06-30", "S", 3, -5000, "", "Holloway"),
    (3, 209, "2022-07-07", "S", 2, 80000, " \t", "Weirside"),
    (4, 209, "2021-02-28", "H", 2, 0, "signed", "Holloway"),
    (5, 210, "2024-07-01", "S", 1, 0, "\n", "Weirside"),
    (6, 210, "2022-01-01", "C", 50, 0, " x ", "Weirside"),
    (7, 210, "2022-01-01", "H", 1, 0, None, "Millrace"),
    (8, 210, "2022-02-02", "H", 1, 0, None, "Quayside"),
    (9, 201, "2019-07-07", "H", 1, 5000, None, "Millrace"),
    (10, 201, "2019-08-08", "S", 1, 3000, None, "Fordham"),
    (11, 201, "2019-05-05", "C", 10, 0, None, "Millrace"),
    (12, 201, "2020-06-06", "V", -4, 0, None, "Fordham"),
    (13, 201, "2025-12-12", "C", 5000, 0, None, "Quayside"),
    (14, 202, "2020-09-09", "H", 1, 2000, None, "Fordham"),
    (15, 202, "2021-10-10", "V", 7, 0, None, "Millrace"),
    (16, 203, "2020-02-10", "H", 1, -1000, None, "Millrace"),
    (17, 203, "2020-02-20", "C", 100, 0, None, "Fordham"),
    (18, 204, "2023-04-04", "H", 1, 3000, None, "Fordham"),
    (19, 204, "2023-05-05", "S", 1, 3000, None, "Millrace"),
    (20, 204, "2021-08-01", "C", 1000, 0, None, "Millrace"),
    (21, 205, "2022-03-03", "S", 1, -500, None, "Fordham"),
    (22, 205, "2022-05-15", "C", 20, 0, None, "Millrace"),
    (23, 206, "2024-09-01", "H", 1, 1000, None, "Quayside"),
    (24, 206, "2024-10-10", "S", 1, 500, None, "Millrace"),
    (25, 206, "2024-09-30", "C", 300, 0, None, "Fordham"),
    (26, 207, "2021-08-31", "C", 2, 0, None, "Fordham"),
    (27, 207, "2023-11-11", "C", 2, 0, None, "Quayside"),
    (31, 301, "2019-02-01", "P", 1, 95000, None, "Millrace"),
    (32, 301, "2020-02-01", "P", 1, 101000, None, "Millrace"),
    (33, 301, "2021-02-01", "P", 1, 100000, None, "Millrace"),
    (34, 301, "2022-02-01", "P", 1, 100000, None, "Millrace"),
    (35, 301, "2023-02-01", "P", 1, 97000, None, "Millrace"),
    (36, 301, "2024-02-01", "P", 1, 99500, None, "Millrace"),
    (37, 301, "2025-02-01", "P", 1, 100000, None, "Millrace"),
    (38, 301, "2026-02-01", "P", 1, 100000, None, "Millrace"),
    (41, 302, "2019-02-01", "P", 1, 50000, None, "Weirside"),
    (42, 302, "2020-02-01", "P", 1, 50000, None, "Weirside"),
    (43, 302, "2023-02-01", "P", 1, 50000, None, "Weirside"),
    (44, 302, "2024-02-01", "P", 1, 50000, None, "Weirside"),
    (45, 302, "2025-02-01", "P", 1, 50000, None, "Weirside"),
    (46, 302, "2026-02-01", "P", 1, 50000, None, "Weirside"),
    (51, 303, "2020-02-01", "P", 1, -100, None, "Holloway"),
    (52, 303, "2021-02-01", "P", 1, -100, None, "Holloway"),
    (53, 303, "2022-02-01", "P", 1, -100, None, "Holloway"),
    (54, 303, "2023-02-01", "P", 1, -100, None, "Holloway"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return (parents, details) of the witness population of one business, places not yet filtered."""
    if domain == 75:
        return [], [(*row, _held_passage(row[6])) for row in _LOCK_PASSAGES]
    if domain == 76:
        return list(_STUDIO_LEASES), [(*row, _held_firing(row[6])) for row in _KILN_FIRINGS]
    if domain == 77:
        return [], [(*row, _unsigned_survey(row[6])) for row in _BRIDGE_SURVEYS]
    raise ValueError(f"unknown domain {domain}")


def _held_passage(note: str | None) -> bool:
    return note == "HOLD"


def _held_firing(note: str | None) -> bool:
    return note is not None and "HOLD" in note.split("\n")


def _unsigned_survey(note: str | None) -> bool:
    return note is None or note.strip(" \t") == ""
