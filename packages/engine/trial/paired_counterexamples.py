"""Boundary witnesses determined independently from either reference implementation."""

from datetime import date, timedelta


def _textile():
    rows = []

    def treatment(batch, day, house, state, units, cents, note=None):
        day = (date(2024, 2, 27) + timedelta(days=day)).isoformat()
        flag = note is not None and "HOLD" in note.split("\n")
        rows.append((1001 + len(rows), batch, day, state, units, cents, note, house, flag))

    # Integer rate boundaries 1.9, 2, 4.9 and 5, plus nonpositive denominators.
    # A HOLD on half the positive treatments at each of these houses gives equal shares.
    treatment(10, 0, "Flax", "S", 10, 20, "HOLD")
    treatment(10, 0, "Flax", "S", 10, 19)
    treatment(10, 1, "Madder", "S", 10, 49, "HOLD")
    treatment(10, 1, "Madder", "S", 10, 50)
    treatment(10, 1, "Madder", "S", 0, 0)
    treatment(10, 1, "Madder", "S", -4, -12)
    treatment(10, 1, "Woad", "S", 7, 28)

    # Daily tinting totals 10, 9, 9 and 8. Both tied dates must remain.
    # The earliest fix is at +1, +3, 0 (later +1), +4 or absent.
    treatment(1, 0, "Amber", "T", 6, 60)
    treatment(2, 0, "Amber", "T", 4, 40)
    treatment(1, 0, "Amber", "B", 3, 1)
    treatment(1, 0, "Amber", "R", 5, 2)
    treatment(1, 1, "Amber", "X", 42, -5, "HOLD!")
    treatment(1, 3, "Amber", "X", 1, 111)
    treatment(2, 3, "Amber", "X", 1, 110)
    treatment(2, 1, "Amber", "R", 1, 1)
    treatment(2, 1, "Amber", "R", 2, 2)
    treatment(2, 1, "Amber", "B", 3, 3)
    treatment(3, 1, "Amber", "T", 9, 90, "ok\nHOLD\nblue")
    treatment(3, 1, "Amber", "X", 1, 7)
    treatment(3, 2, "Amber", "X", 1, 11)
    treatment(3, 1, "Amber", "R", 7, 4)
    treatment(4, 2, "Amber", "T", 9, 91)
    treatment(4, 6, "Amber", "X", 1, 112)
    treatment(4, 2, "Amber", "B", 8, 3)
    treatment(4, 2, "Amber", "R", 6, 3)
    treatment(4, 2, "Amber", "R", 4, 2)
    treatment(5, 3, "Amber", "T", 8, 777)
    # One tint day, with another process on that day.
    treatment(6, 7, "Lichen", "T", 6, 12)
    treatment(6, 7, "Lichen", "S", 10, 25, "HOLD")
    return [], rows


def _maintenance():
    parents = [
        (1, "2023-12-15", 50, "Basin"),
        (2, "2023-12-31", 80, "Basin"),
        (3, "2024-01-01", 75, "Basin"),
        (4, "2024-02-29", 0, "Basin"),
        (5, "2024-01-01", 0, "Basin"),
        (6, "2024-01-01", -7, "Orchard"),
        (7, "2024-01-01", -1, "Orchard"),
        (8, "2023-12-31", 10, "Orchard"),
        (9, "2024-01-01", 0, "Outside"),
    ]
    rows = []

    def op(key, day, state, minutes, charge, shop="Spindle", note: str | None = "logged"):
        flag = note is None or not note.strip(" \t")
        rows.append((2001 + len(rows), key, day, state, minutes, charge, note, shop, flag))

    # At 95 minutes the lower ID wins the third slot. Net overspend is
    # calculated per order. Completions can repeat.
    op(1, "2023-12-31", "P", 30, 60, note=None)
    op(1, "2023-12-31", "K", 20, -10)
    op(1, "2024-01-01", "C", 40, 20)
    op(1, "2024-01-03", "C", 5, 4)
    op(2, "2023-12-31", "C", 119, -15, note=" \t")
    op(2, "2024-01-01", "C", 1, 1)
    op(2, "2024-01-02", "K", 5, 8)
    op(3, "2024-01-31", "C", 120, 150, "Pulley", "")
    op(4, "2024-02-29", "A", 95, 500, "Pulley", "\n")
    op(5, "2024-02-01", "C", 10, 7)
    op(5, "2024-02-02", "P", 10, 3)

    # Order 6 has no operations. Order 7 lacks completions.
    op(7, "2024-01-01", "K", 29, 9, note="")
    op(8, "2024-01-31", "C", 30, 25, "Piston", None)
    op(8, "2024-01-01", "P", 35, -6, "Pulley", None)
    op(9, "2024-01-01", "P", 30, 777, note=None)
    op(8, "2024-01-01", "P", 50, 888, "Gasket", None)
    return parents, rows


def _weather():
    rows = []

    def check(key, state, units, adjustment, network="Ridge", day="2024-02-29"):
        rows.append((3001 + len(rows), key, day, state, units, adjustment, None, network, False))

    for cents in (99, 100, 499, 500):
        check(1, "V", 1, cents)
    check(1, "V", 2, 180, "Mesa")

    # Failed reading totals 30, 14, 10, 10, 9. Both tens qualify.
    check(1, "W", 20, 10)
    check(1, "E", 6, 4)
    check(1, "E", 4, 4)
    check(2, "W", 10, 11)
    check(2, "E", 4, 4)
    check(3, "E", 9, 6)
    check(3, "W", 1, 10)
    check(4, "D", 10, 19)
    check(5, "W", 9, -150)
    check(5, "D", 200, 3, "Dune")
    # Same station outside the selection in another network.
    check(5, "D", 2, -100, "Marsh")
    check(6, "W", 5, -2, "Marsh")
    check(7, "W", 9, 1, "Marsh")
    check(7, "E", 2, 2, "Marsh")
    check(7, "E", 7, 3, "Marsh")
    check(8, "W", 8, 4, "Marsh")
    check(8, "E", 2, 5, "Marsh")
    check(8, "E", 1, 6, "Marsh")

    for day, units in [
        ("2023-12-01", 4),
        ("2023-12-25", 4),
        ("2024-01-31", 5),
        ("2024-02-07", 10),
        ("2024-02-08", 14),
        ("2024-02-22", 900),
        ("2024-02-23", 11),
        ("2024-02-29", 5),
        ("2025-02-01", 15),
        ("2025-02-28", 1),
    ]:
        check(9, "V", units, 110, "Prairie", day)
    return [], rows


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    if type(d) is not int or d not in (51, 52, 53):
        raise ValueError("Unknown witness release")
    return {51: _textile, 52: _maintenance, 53: _weather}[d]()
