"""Hand-written witness populations of businesses 87, 88 and 89.

Each population holds raw rows, before the release leaves out the places and regions it does not list.
The condition of each detail row is computed from its note with the definition of its business.
"""

_LETTINGS_87 = [
    (1, 501, "2020-04-01", "L", 4, 1003, "HOLD", "Cornhill"),
    (2, 502, "2025-10-31", "V", 4, -1200, "hold", "Haymarket"),
    (3, 501, "2022-06-15", "L", 2, 501, None, "Shambles"),
    (4, 503, "2023-03-10", "L", -2, 301, "", "Butterwalk"),
    (5, 502, "2021-01-04", "V", 2, 9, " HOLD", "Cornhill"),
    (6, 504, "2020-03-31", "L", 1, 1000, None, "Haymarket"),
    (7, 504, "2025-11-01", "V", 1, 2000, "HOLDS", "Shambles"),
    (8, 504, "2024-05-05", "L", 0, 900, None, "Butterwalk"),
    (9, 504, "2022-02-01", "L", 1, 40000, "HOLD", "Guildhall"),
    (10, 504, "2023-04-30", "Q", 1, 300, None, "Cornhill"),
    (11, 501, "2024-09-30", "D", 1, 600, None, "Haymarket"),
    (12, 502, "2019-07-08", "L", 3, 1500, None, "Shambles"),
    (13, 504, "2026-02-02", "L", 3, 600, None, "Butterwalk"),
    (14, 504, "2025-12-15", "L", 5, 2100, None, "Cornhill"),
    (15, 504, "2019-03-03", "L", 2, -400, None, "Haymarket"),
    (16, 505, "2026-03-01", "Q", 1, 120, None, "Shambles"),
    (17, 504, "2025-12-31", "V", 3, 800, None, "Butterwalk"),
    (18, 502, "2021-08-18", "F", 1, 250, None, "Cornhill"),
    (19, 502, "2022-11-09", "D", 1, 75, None, "Guildhall"),
    (20, 503, "2020-10-14", "F", 2, 700, None, "Haymarket"),
    (21, 503, "2024-01-17", "D", 1, -50, None, "Shambles"),
    (22, 505, "2023-07-19", "F", 1, 444, None, "Butterwalk"),
]

_LOFTS_88 = [
    (701, "2020-03-01", 900, "Pennine"),
    (702, "2021-06-15", -100, "Pennine"),
    (703, "2021-06-15", 1000, "Pennine"),
    (704, "2023-09-10", 500, "Pennine"),
    (711, "2020-02-29", 700, "Solway"),
    (712, "2022-01-20", 1000, "Solway"),
    (713, "2024-08-01", 300, "Solway"),
    (721, "2019-05-05", 600, "Severn"),
    (731, "2019-11-20", 800, "Wessex"),
    (732, "2022-12-20", 1001, "Wessex"),
    (741, "2021-01-01", 999, "Cheviot"),
]

_RACES_88 = [
    (801, 701, "2020-03-01", "I", 30, 100, None, "Thurso"),
    (802, 701, "2021-06-15", "I", 20, 100, "", "Berwick"),
    (803, 702, "2021-06-20", "I", 50, -42, " \t ", "Tours"),
    (804, 702, "2023-03-15", "K", 7, -33, "ok", "Thurso"),
    (805, 702, "2023-09-10", "B", 4, -34, " late ", "Berwick"),
    (806, 703, "2022-07-15", "I", 10, 400, "\n", "Thurso"),
    (807, 703, "2024-02-10", "X", 9, 500, None, "Berwick"),
    (808, 703, "2026-12-31", "K", 6, 334, None, "Tours"),
    (809, 704, "2023-09-10", "K", 8, 250, None, "Thurso"),
    (810, 704, "2025-08-01", "B", 5, 251, None, "Berwick"),
    (811, 711, "2021-01-29", "I", 30, 100, None, "Thurso"),
    (812, 711, "2023-03-30", "S", 12, 300, None, "Berwick"),
    (813, 712, "2021-01-25", "I", -5, 600, None, "Tours"),
    (814, 712, "2024-07-31", "K", 9, 600, None, "Thurso"),
    (815, 712, "2022-12-31", "B", 3, 999, None, "Berwick"),
    (816, 712, "2023-01-01", "B", 2, 400, None, "Thurso"),
    (817, 721, "2019-05-04", "I", 40, 100, None, "Thurso"),
    (818, 721, "2024-06-05", "B", 11, 300, None, "Berwick"),
    (819, 721, "2025-05-20", "X", 15, 200, None, "Tours"),
    (821, 731, "2021-04-10", "I", 25, 100, None, "Berwick"),
    (822, 731, "2022-12-20", "K", 6, 500, None, "Thurso"),
    (823, 732, "2024-01-10", "I", 12, 334, None, "Tours"),
    (824, 732, "2023-06-01", "I", 100, 900, None, "Calais"),
    (825, 732, "2026-01-05", "B", 3, 333, None, "Berwick"),
    (826, 732, "2025-12-01", "K", 4, 100, None, "Thurso"),
]

_READINGS_89 = [
    (1, 901, "2019-06-03", "G", 2, 600, "a\nb", "Ure"),
    (2, 904, "2026-08-14", "V", 5, 400, "x\n", "Ure"),
    (3, 901, "2022-03-03", "V", 1, 200, "HOLD\nlater", "Swale"),
    (4, 901, "2020-11-11", "G", 3, -80, "", "Swale"),
    (5, 901, "2024-12-30", "G", 2, -170, "p\n\nq", "Nidd"),
    (6, 903, "2021-09-09", "O", 6, 777, "z", "Nidd"),
    (7, 902, "2023-05-05", "V", 2, 820, "HOLD", "Wharfe"),
    (9, 903, "2019-10-10", "O", 3, 50, None, "Aire"),
    (10, 902, "2025-03-03", "G", 4, 120, "l1\nl2\nl3", "Derwent"),
    (11, 904, "2021-02-02", "G", -3, 0, "\n", "Wharfe"),
    (12, 903, "2023-08-21", "V", 2, 60, None, "Nidd"),
    (21, 901, "2024-02-10", "F", 4, 500, "\n", "Ure"),
    (22, 901, "2023-02-14", "R", 3, 70, "q\nr\ns", "Swale"),
    (23, 902, "2021-04-05", "F", 2, 300, "  HOLD  ", "Wharfe"),
    (24, 903, "2020-02-29", "R", 2, -40, "", "Aire"),
    (25, 903, "2025-12-31", "F", 3, 210, None, "Aire"),
    (26, 904, "2022-06-30", "R", -1, 999, None, "Wharfe"),
    (27, 901, "2019-01-15", "F", 9, 5000, "o", "Derwent"),
    (28, 904, "2026-02-20", "F", 2, 33, "c\nHOLD", "Ure"),
]


def population(domain: int) -> tuple[list[tuple], list[tuple]]:
    """Return the raw parents and details of the witness population of one business."""
    if domain == 87:
        return [], [row + (_held_letting(row[6]),) for row in _LETTINGS_87]
    if domain == 88:
        return list(_LOFTS_88), [row + (_unverified_race(row[6]),) for row in _RACES_88]
    if domain == 89:
        return [], [row + (_held_reading(row[6]),) for row in _READINGS_89]
    raise ValueError(f"unknown domain {domain}")


def _held_letting(note: str | None) -> bool:
    return note == "HOLD"


def _unverified_race(note: str | None) -> bool:
    return note is None or note.strip(" \t") == ""


def _held_reading(note: str | None) -> bool:
    return note is not None and "HOLD" in note.split("\n")
