"""Diagnostic histories for the operation comparison. Scope only when installing."""

from datetime import date, timedelta


def _dye():
    rows = []

    def add(key, day, house, state, metres, cents, note=None):
        flag = note is not None and "HOLD" in note.split("\n")
        rows.append((8101 + len(rows), key, day, state, metres, cents, note, house, flag))

    # Concentrate amount and note boundaries on one day, with two distinct houses.
    same = "2024-02-11"
    for house, units, cost, note in (
        ("Amber", 11, 500, None),
        ("Flax", -4, 501, "HOLD "),
        ("Flax", 7, 1100, "hold"),
        ("Amber", 13, 502, "HOLDING"),
        ("Amber", 17, 510, "HOLD\r\n"),
        ("Amber", 19, -500, None),
        ("Flax", 29, 499, None),
        ("Flax", 31, 502, "HOLD"),
        ("Amber", 37, 500, "a\nHOLD\nb"),
        ("Amber", 41, 999, "HOLD\n"),
    ):
        add(1, same, house, "X", units, cost, note)
    add(1, same, "Flax", "T", 55, 700)
    add(1, same, "Madder", "X", 65, 600)
    for batch, madder, lichen in (
        (2, [-8, 3], [-4]),
        (3, [20], [8, 12]),
        (4, [5, 7], [11]),
        (5, [], [80]),
        (6, [-80], []),
        (12, [5, 6], [-7, 14]),
        (14, [2], [3]),
    ):
        for amount in madder:
            add(batch, same, "Madder", "S", 5, amount)
        for amount in lichen:
            add(batch, same, "Lichen", "B", 5, amount)

    # Nonchronological IDs and same-day offsets in addition to the calendar boundaries.
    add(7, "2024-02-29", "Lichen", "S", 7, 7)
    add(7, "2023-12-31", "Madder", "X", 8, -5)
    add(7, "2024-03-01", "Madder", "B", 7, 2)
    add(7, "2024-01-01", "Lichen", "R", 6, 2)
    add(7, "2024-01-01", "Lichen", "R", 6, 2)
    add(7, "2023-12-31", "Madder", "X", 5, 3)
    add(7, "2024-02-29", "Lichen", "T", 5, 3)

    add(8, "2024-04-30", "Flax", "X", 2, -12)
    add(8, "2024-05-01", "Amber", "T", 6, -4)
    add(8, "2024-05-02", "Flax", "X", 3, -8)
    add(8, "2024-10-31", "Flax", "R", 1, 16)
    add(8, "2024-12-01", "Flax", "T", 4, 14)

    add(9, "2024-02-28", "Amber", "X", 3, 99)
    add(9, "2024-02-29", "Woad", "X", 77, 2000)
    add(9, "2024-03-01", "Flax", "X", 4, 80)
    for batch, a, b, initial, final in (
        (10, "2024-01-31", "2024-03-01", 10, 20),
        (11, "2023-12-31", "2024-01-01", 15, 6),
        (13, "2024-02-29", "2024-03-01", 2, 2),
    ):
        add(batch, a, "Flax", "T", 1, initial)
        add(batch, b, "Flax", "R", 2, final)
    return [], rows


def _work():
    parents = [
        (i, "2023-12-01", amount, area)
        for i, area, amount in (
            (1, "Iron Valley", 120),
            (2, "Iron Valley", 100),
            (3, "Basin", 40),
            (4, "Basin", 60),
            (5, "Orchard", 80),
            (6, "Orchard", -10),
            (7, "Heath", 2000),
            (8, "Heath", -700),
            (9, "Heath", 8000),
            (10, "Outside", -9000),
            (11, "Iron Valley", 100),
        )
    ]
    rows = []
    monday = date(2024, 12, 30)

    def add(order, shop, state, minutes, cents, note=None, offset=0):
        day = (monday + timedelta(days=offset)).isoformat()
        flag = note is None or not note.strip(" \t")
        rows.append((8201 + len(rows), order, day, state, minutes, cents, note, shop, flag))

    for key, shop, cents in (
        (1, "Piston", 60),
        (1, "Piston", 10),
        (1, "Pulley", 80),
        (1, "Spindle", -5),
        (2, "Piston", 10),
        (2, "Pulley", 170),
        (2, "Spindle", 20),
        (3, "Piston", 61),
        (3, "Pulley", -30),
        (4, "Pulley", 1300),
        (5, "Piston", 80),
        (6, "Piston", -5),
        (11, "Pulley", 99),
    ):
        add(key, shop, "C", 0, cents)
    add(4, "Piston", "A", 35, 300)
    add(1, "Piston", "K", 75, 500)
    for state, minutes, cents, note in (
        ("A", 30, 35, None),
        ("P", 89, -14, " \t"),
        ("P", 31, 9, ""),
        ("P", 29, 101, None),
        ("A", 90, 102, None),
        ("A", 45, 103, "\n"),
        ("P", 35, 104, "done"),
        ("Q", 50, 105, None),
    ):
        add(7, "Pulley", state, minutes, cents, note)

    for offset, minutes in (
        (-364, 20),
        (-359, -2),
        (0, 6),
        (4, 1),
        (5, 5),
        (6, 3),
        (7, 8),
        (12, 8),
        (14, -3),
        (26, 2),
        (27, -4),
        (34, 1),
        (35, 4),
    ):
        add(7, "Spindle", "A", minutes, 0, offset=offset)
    add(9, "Gasket", "C", 45, 1000)
    add(1, "Gasket", "C", 35, -1000)
    add(10, "Pulley", "P", 45, 1100)
    add(10, "Spindle", "A", 99, 0)
    add(10, "Piston", "C", 3, 1100)
    return parents, rows


def _weather():
    rows = []

    def add(station, day, network, code, cents, note=None):
        rows.append((8301 + len(rows), station, day, code, 7, cents, note, network, note == "HOLD"))

    saturday = "2024-01-06"
    sunday = "2024-01-07"
    add(1, saturday, "Dune", "D", -100)
    add(1, saturday, "Estuary", "W", -401, "HOLD ")
    add(1, saturday, "Ridge", "W", -100)
    add(1, sunday, "Dune", "L", -99)
    add(1, sunday, "Estuary", "E", 50)
    add(1, sunday, "Ridge", "V", -50)
    add(1, "2024-01-08", "Dune", "D", -900, "HOLD")
    add(1, "2025-01-04", "Dune", "E", -610)
    add(1, "2025-01-04", "Ridge", "D", 100)
    add(2, saturday, "Estuary", "D", -500, "hold")
    add(2, saturday, "Dune", "W", -100, "x\nHOLD\ny")
    add(2, "2024-02-01", "Estuary", "V", -300)
    add(2, "2024-02-02", "Dune", "V", -200)
    add(2, "2024-02-03", "Ridge", "E", 100, "HOLD")
    add(2, "2024-03-01", "Prairie", "L", 100)
    add(3, sunday, "Ridge", "W", -1)
    add(3, sunday, "Prairie", "L", -500)
    add(3, "2024-01-08", "Estuary", "D", -200, "HOLD")
    add(4, "2023-12-31", "Estuary", "D", -98)
    add(4, "2024-01-01", "Marsh", "W", -850)
    add(4, "2024-01-01", "Dune", "V", -101, "HOLD\r\n")
    add(4, "2024-01-01", "Dune", "E", 951)
    add(5, "2024-02-03", "Mesa", "W", -7000)
    add(5, "2024-02-03", "Mesa", "V", -7000)
    add(5, "2024-02-03", "Estuary", "E", -120)
    add(5, "2024-02-04", "Marsh", "V", 30)
    add(5, "2024-02-05", "Prairie", "L", 0)
    add(6, sunday, "Prairie", "W", -600, "HOLD")
    add(6, sunday, "Prairie", "W", -600, "HOLD")
    add(6, sunday, "Dune", "V", 20)
    add(6, sunday, "Dune", "V", 20)
    add(6, sunday, "Marsh", "E", 0)
    return [], rows


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    """Return all synthetic rows including the out-of-scope probes."""
    if type(d) is not int or d not in (51, 52, 53):
        raise ValueError("Unknown domain")
    return {51: _dye, 52: _work, 53: _weather}[d]()
