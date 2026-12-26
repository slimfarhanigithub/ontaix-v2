"""Independent diagnostic populations. Keep the arithmetic assertions in the tests."""

from datetime import date, timedelta


def _textile():
    rows = []

    def treatment(batch, day, house, state, units, cents, note=None):
        flag = note is not None and "HOLD" in note.split("\n")
        rows.append((1001 + len(rows), batch, day, state, units, cents, note, house, flag))

    for metres, amount, note in (
        (1, 7, None),
        (-1, 11, "HOLD "),
        (-50, -5, None),
        (50, -3, "hold"),
        (0, 100, None),
        (51, 101, None),
        (-51, 102, None),
        (35, 103, "start\nHOLD\nend"),
    ):
        treatment(1, "2024-02-01", "Amber", "T", metres, amount, note)
    treatment(1, "2024-02-02", "Lichen", "T", 20, 112)
    treatment(1, "2024-02-03", "Amber", "R", 20, 114)

    for batch, madder, lichen in ((5, [-5, -2], [-8]), (6, [3], [1, 2]), (7, [1, 5], [4]), (8, [7], [])):
        for house, amounts in (("Madder", madder), ("Lichen", lichen)):
            for amount in amounts:
                treatment(batch, "2024-09-10", house, "X", 2, amount)
    for batch, first, second, house in (
        (5, "2023-12-31", "2024-01-01", "Flax"),
        (5, "2024-02-29", "2024-03-01", "Flax"),
        (6, "2024-09-30", "2024-10-01", "Flax"),
        (7, "2024-02-28", "2024-03-01", "Flax"),
        (8, "2024-02-29", "2024-03-01", "Lichen"),
    ):
        treatment(batch, first, "Flax", "T", 1, 55)
        treatment(batch, second, house, "R", 1, 88)

    treatment(9, "2024-02-27", "Amber", "S", 5, 210, "HOLD")
    treatment(9, "2024-02-27", "Amber", "X", 5, 220)
    treatment(9, "2024-02-28", "Amber", "S", 5, 13)
    treatment(9, "2024-02-28", "Madder", "S", 5, -2)
    treatment(9, "2024-02-28", "Woad", "X", 5, 500)
    treatment(9, "2024-02-29", "Amber", "X", 5, -9)
    treatment(9, "2024-02-29", "Lichen", "S", 5, 6)
    treatment(9, "2024-02-29", "Flax", "B", 5, -4)
    treatment(9, "2024-03-01", "Amber", "X", 5, 555)
    treatment(10, "2024-02-28", "Amber", "S", 5, 20, "HOLD")
    treatment(10, "2024-02-29", "Madder", "X", 5, 5)
    return [], rows


def _work():
    base = date(2024, 2, 16)

    def day(delta):
        return (base + timedelta(days=delta)).isoformat()

    parents = [
        (1, day(0), 25000, "Iron Valley"),
        (2, day(1), 24999, "Iron Valley"),
        (3, day(13), 40, "Basin"),
        (4, day(14), 10, "Basin"),
        (5, day(4), 15, "Basin"),
        (6, day(2), -7, "Orchard"),
        (7, day(2), 0, "Orchard"),
        (8, day(-8), -500, "Outside"),
        (9, day(5), 25, "Heath"),
    ]
    rows = []

    def op(key, delta, minutes, cents, shop="Spindle", state="C", note=None):
        flag = note is None or not note.strip(" \t")
        rows.append((2001 + len(rows), key, day(delta), state, minutes, cents, note, shop, flag))

    op(1, 1, 25, 48)
    op(1, 2, 9, -11, note=" \t")
    op(1, 2, -1, 2, note="\n")
    op(1, 1, 30, 40, "Pulley")
    op(1, 1, 50, 900, "Gasket")
    op(1, 2, 60, 101, state="P")
    op(2, 4, 50, 20)
    op(2, 3, 50, 21, "Pulley")
    op(3, 14, 9, 65)
    op(3, 15, 7, 5, "Pulley")
    op(4, 15, 14, 1)
    op(4, 16, 10, 9, "Pulley")
    op(7, 4, 10, 8)
    op(7, 5, 8, 8, "Pulley")
    op(8, 1, 50, 500)
    op(9, 7, 10, 7, "Piston")
    for key, offset in ((1, 1), (1, 1), (2, 1), (2, 2), (3, 14), (4, 15), (6, 4)):
        op(key, offset, 10, 112, state="A")
    return parents, rows


def _weather():
    rows = []

    def check(station, day, status, cents, network="Dune"):
        rows.append((3001 + len(rows), station, day, status, 5, cents, None, network, False))

    check(1, "2024-01-01", "V", 50)
    check(1, "2024-01-01", "V", -50, "Prairie")
    check(1, "2024-01-01", "D", 160, "Ridge")
    check(1, "2024-01-02", "E", 110)
    check(1, "2024-01-06", "E", 30)
    check(1, "2024-01-06", "V", 49)
    check(1, "2024-01-06", "V", -500, "Mesa")
    check(2, "2024-02-03", "E", 20)
    check(2, "2024-02-04", "E", 15)
    check(2, "2024-02-05", "E", 100, "Ridge")
    check(3, "2025-02-03", "E", 25)
    check(3, "2025-02-04", "V", -60)
    check(3, "2025-02-04", "V", 201, "Marsh")
    check(4, "2024-12-01", "E", 100)
    check(4, "2024-12-02", "E", 100)
    check(5, "2024-12-04", "V", 72, "Prairie")
    check(5, "2024-12-04", "V", -90, "Prairie")
    return [], rows


def population(d: int):
    return {51: _textile, 52: _work, 53: _weather}[d]()
