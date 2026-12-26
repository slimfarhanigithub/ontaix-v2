"""Small diagnostic cohorts with misleading rows outside the permitted views."""

from datetime import date, timedelta


def _dye():
    rows = []

    def treatment(batch, day, house, state, metres, cents, note=None):
        hold = note is not None and "HOLD" in note.split("\n")
        rows.append((4101 + len(rows), batch, day, state, metres, cents, note, house, hold))

    # A same-day fix and a hidden fix precede the first eligible close.
    treatment(1, "2024-02-27", "Madder", "T", 11, 20, "start\nHOLD\nend")
    treatment(1, "2024-02-27", "Amber", "X", 3, 2)
    treatment(1, "2024-02-27", "Lichen", "R", 1, 800)
    treatment(1, "2024-02-28", "Madder", "T", 1, -9, "HOLD")
    treatment(1, "2024-02-28", "Flax", "R", 5, 31)
    treatment(1, "2024-02-28", "Amber", "R", -3, -12)
    treatment(1, "2024-02-28", "Woad", "X", 9, 9000)
    treatment(1, "2024-02-29", "Lichen", "X", 8, 7)
    treatment(1, "2024-02-29", "Flax", "R", 4, 900)
    treatment(1, "2024-03-01", "Flax", "R", 2, 41)
    treatment(1, "2024-03-02", "Lichen", "X", 20, 1, "HOLD")

    treatment(2, "2023-12-30", "Amber", "B", 2, 10, "HOLD")
    treatment(2, "2023-12-31", "Madder", "T", -3, -2, "HOLD ")
    treatment(2, "2023-12-31", "Amber", "R", 6, -4)
    treatment(2, "2024-01-01", "Lichen", "X", -2, -5, "hold")

    # Equal signed totals, absent sides and wrong locations must remain distinct.
    treatment(3, "2024-04-04", "Madder", "T", 6, 21, "HOLD")
    treatment(3, "2024-04-04", "Lichen", "X", 20, 21, "HOLD")
    treatment(3, "2024-04-05", "Amber", "R", 1, 40)
    treatment(4, "2024-04-04", "Madder", "T", 1, 29)
    treatment(5, "2024-04-04", "Lichen", "X", 5, -2)
    treatment(6, "2024-04-04", "Madder", "T", 9, -4, "HOLD\nX")
    treatment(6, "2024-04-05", "Amber", "X", 12, -1)
    treatment(7, "2024-04-04", "Madder", "T", 97, 12, "noHOLD")
    treatment(7, "2024-04-04", "Flax", "T", 41, 8, "HOLD")
    treatment(7, "2024-04-05", "Lichen", "X", 13, 41, "x\nHOLD")

    # Duplicate sightings, cross-batch next days and a two-day gap.
    for day in (
        "2023-12-30",
        "2023-12-31",
        "2024-02-27",
        "2024-02-27",
        "2024-02-28",
        "2024-02-29",
        "2024-05-03",
    ):
        treatment(8, day, "Amber", "S", 8, 9)
    treatment(9, "2024-01-01", "Flax", "R", 6, 14)
    treatment(9, "2024-05-05", "Flax", "R", 2, 10)
    return [], rows


def _work():
    rows = []

    def day(delta):
        return (date(2024, 2, 24) + timedelta(days=delta)).isoformat()

    parents = [
        (1, day(0), 90, "Iron Valley"),
        (2, day(0), 200, "Iron Valley"),
        (3, day(0), 1, "Iron Valley"),
        (4, day(0), 7, "Basin"),
        (5, day(0), 8, "Basin"),
        (6, day(0), -20, "Orchard"),
        (7, day(0), 5, "Orchard"),
        (8, day(0), 100, "Heath"),
        (9, day(0), -2, "Heath"),
        (10, day(0), 1, "Outside"),
        (11, day(0), 10, "Basin"),
        (12, day(0), 12, "Basin"),
    ]

    def op(key, delta, shop, state, minutes, cents, note=None):
        blank = note is None or not note.strip(" \t")
        rows.append((4201 + len(rows), key, day(delta), state, minutes, cents, note, shop, blank))

    # Net overrun ties after adjustments. The hidden shop would change the winner.
    op(1, 0, "Spindle", "P", 7, 40)
    op(1, 1, "Spindle", "P", 2, -7, "")
    op(1, 0, "Piston", "C", 5, 47, "OK")
    op(1, 1, "Piston", "C", -3, 20, "x")
    op(1, 0, "Spindle", "A", 6, 10)
    op(1, 1, "Spindle", "K", 0, 0)
    op(2, 6, "Piston", "C", 11, 195, "\n")
    op(2, 0, "Spindle", "A", -1, 25)
    op(2, 1, "Spindle", "A", 1, 0)
    op(3, 7, "Piston", "C", 100, 21, " \t")
    op(3, 1, "Spindle", "Q", 4, -1)
    op(3, 2, "Gasket", "C", 10000, 10000)

    # Repeated starts but equal distinct populations at Pulley.
    op(4, 1, "Pulley", "C", 6, 7, "")
    op(4, 0, "Pulley", "A", 11, 0)
    op(4, 0, "Pulley", "A", 11, 0)
    op(4, 1, "Pulley", "K", 5, 0)
    op(5, 2, "Spindle", "P", 10, 5, "\t \t")
    op(5, 0, "Piston", "K", 0, 0)
    op(5, 0, "Piston", "A", 0, 0)
    op(7, 1, "Spindle", "P", 50, 22, "documented")
    op(7, 0, "Piston", "A", -1, 0)
    op(8, 1, "Pulley", "P", 2, 22)
    op(8, 6, "Spindle", "C", 3, 101)
    op(8, 7, "Piston", "C", 1, -1)
    op(9, 1, "Pulley", "A", 6, 1)
    op(9, 1, "Pulley", "K", 4, 1)
    op(10, 0, "Spindle", "P", 40, 800, " ")
    op(10, 0, "Piston", "C", 1, 20, "OK")
    op(10, 0, "Pulley", "A", 1, 5)
    op(11, 1, "Spindle", "P", 3, 0, "")
    op(12, 1, "Spindle", "P", 7, 0)
    return parents, rows


def _weather():
    rows = []

    def check(station, day, network, state, readings, note=None):
        rows.append((4301 + len(rows), station, day, state, readings, 1, note, network, note == "HOLD"))

    for units, note in ((4, "HOLD"), (1, "HOLD"), (3, "hold"), (1, "x\nHOLD"), (4, None)):
        check(1, "2024-12-30", "Ridge", "D", units, note)
    for units, note in ((6, None), (2, "HOLD "), (2, "\nHOLD"), (8, "HOLD")):
        check(2, "2024-12-31", "Marsh", "L", units, note)
    check(3, "2024-12-31", "Marsh", "D", 7, "HOLD")
    check(3, "2024-12-31", "Ridge", "L", 9)

    # ISO week 1 across two different years and the Sundays and Mondays at its edges.
    check(1, "2024-12-30", "Dune", "W", 15)
    check(2, "2024-12-30", "Dune", "W", 3)
    check(2, "2025-01-01", "Dune", "W", 4)
    check(3, "2025-01-05", "Prairie", "W", 5)
    check(4, "2024-12-29", "Dune", "W", 2)
    check(5, "2024-12-29", "Dune", "W", 2)
    check(6, "2025-01-06", "Dune", "W", 1)
    check(7, "2025-01-06", "Dune", "W", 1)
    check(8, "2024-01-01", "Dune", "W", 4)
    check(9, "2024-01-01", "Dune", "W", 1)
    check(10, "2025-01-01", "Mesa", "W", 800)

    # Combine networks by day first. One bad check excludes the whole day.
    check(6, "2024-06-01", "Dune", "V", 13)
    check(6, "2024-06-01", "Ridge", "V", -4)
    check(6, "2024-06-01", "Mesa", "D", 700)
    check(6, "2024-06-02", "Dune", "V", 15)
    check(6, "2024-06-03", "Ridge", "V", 2)
    check(6, "2024-06-03", "Dune", "V", 1, "HOLD")
    check(6, "2024-06-04", "Dune", "V", 3)
    check(6, "2024-06-04", "Dune", "E", 2)
    check(6, "2024-06-05", "Dune", "V", 4, "hold")
    check(6, "2024-06-05", "Dune", "V", 8, "HOLD\n")
    check(7, "2024-06-01", "Prairie", "V", -5)
    check(7, "2024-06-01", "Dune", "V", 1, "HOLD ")
    check(7, "2024-06-02", "Prairie", "V", 9)
    check(8, "2024-06-01", "Prairie", "V", 2)
    check(8, "2024-06-01", "Prairie", "V", 3)
    check(8, "2024-06-02", "Prairie", "V", 4, "HOLD")
    return [], rows


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    return {51: _dye, 52: _work, 53: _weather}[d]()
