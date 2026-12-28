"""Synthetic raw populations, including rows outside each permitted scope."""


def _fabric() -> list[tuple]:
    rows = []

    def add(batch, day, process, metres, cents, house, note=None):
        hold = note is not None and "HOLD" in note.split("\n")
        rows.append((51001 + len(rows), batch, day, process, metres, cents, note, house, hold))

    # Two February leaders at Amber. Some fixes precede the final tint or share its day.
    add(101, "2024-02-29", "X", 120, 61, "Amber")
    add(101, "2024-02-26", "T", 120, 615, "Amber")
    add(101, "2024-02-27", "X", 100, 1111, "Amber")
    add(101, "2024-02-28", "T", 80, 222, "Amber", "HOLD")
    add(101, "2024-02-28", "X", 130, 1222, "Amber")
    add(101, "2024-02-29", "X", 80, -9, "Amber")
    add(101, "2024-03-01", "X", 90, 3333, "Amber")
    add(102, "2024-02-27", "T", 200, -94, "Amber", "HOLD\r\nrinse")
    add(102, "2024-02-28", "X", 160, 32, "Amber")
    add(103, "2024-02-27", "T", 199, 1100, "Amber", "clear\nHOLD\nrepeat")
    add(103, "2024-02-29", "X", 180, 912, "Amber")
    add(103, "2024-03-01", "R", 180, 75, "Flax")
    add(103, "2024-03-02", "X", 180, 777, "Amber")
    add(104, "2025-02-27", "T", 255, 33, "Amber", "hold")
    add(104, "2025-02-28", "X", 255, 23, "Amber")

    # Reuse a leader across houses and months. A later rinse must follow the last fix anywhere.
    add(101, "2024-02-27", "T", 145, -69, "Lichen", "ready\nHOLD ")
    add(101, "2024-02-28", "X", 145, 11, "Lichen")
    add(102, "2024-02-26", "T", 130, 721, "Lichen", "HOLD\ncheck")
    add(102, "2024-02-27", "X", 130, 910, "Lichen")
    add(102, "2024-02-28", "R", 130, 85, "Lichen")
    add(101, "2024-03-30", "T", 119, 1444, "Lichen", "")
    add(101, "2024-03-31", "X", 119, 14, "Lichen")
    add(101, "2024-04-02", "R", 110, 30, "Madder")
    add(101, "2024-04-03", "R", 105, 75, "Amber")
    add(105, "2024-12-30", "T", 492, 760, "Flax")
    add(105, "2024-12-31", "X", 490, -6, "Flax")
    add(105, "2025-01-01", "R", 490, 60, "Flax")
    add(106, "2024-12-31", "T", 600, 250, "Madder")
    add(106, "2024-12-31", "X", 600, 733, "Madder")
    add(106, "2025-01-01", "X", 600, 554, "Madder")
    add(106, "2025-01-01", "R", 600, 75, "Madder")

    # Split totals, a tie and batches lacking one process.
    add(101, "2024-02-19", "S", 79, 10, "Amber")
    add(101, "2024-02-20", "S", 61, 10, "Lichen")
    add(101, "2024-02-21", "B", 72, 10, "Flax")
    add(101, "2024-02-22", "B", 69, 10, "Madder")
    add(102, "2024-01-19", "S", 61, 10, "Amber")
    add(102, "2024-01-20", "B", 61, 10, "Amber")
    add(103, "2024-01-19", "S", 50, 10, "Madder")
    add(103, "2024-01-20", "S", 50, 10, "Madder")
    add(103, "2024-01-21", "B", 70, 10, "Madder")
    add(104, "2024-12-31", "S", 260, 10, "Amber")
    add(104, "2025-01-01", "B", 230, 10, "Amber")
    add(104, "2025-01-02", "B", 40, 10, "Lichen")
    add(105, "2024-12-28", "S", 412, 10, "Flax")
    add(105, "2024-12-29", "B", 492, 10, "Flax")
    add(107, "2024-11-10", "S", 200, 10, "Flax")
    add(108, "2024-11-10", "B", 120, 10, "Flax")
    add(108, "2024-11-11", "R", 120, 20, "Flax")

    add(104, "2024-12-30", "S", 180, 10, "Woad")
    add(101, "2024-04-04", "X", 105, 5, "Woad")
    add(108, "2024-11-12", "T", 222, 628, "Woad")
    add(108, "2024-11-13", "X", 222, 550, "Woad")
    return rows


def _maintenance() -> tuple[list[tuple], list[tuple]]:
    parents = [
        (201, "2024-02-22", 1000, "Iron Valley"),
        (202, "2024-02-23", 900, "Iron Valley"),
        (203, "2024-02-24", 600, "Iron Valley"),
        (204, "2024-02-25", 100, "Iron Valley"),
        (205, "2024-02-26", 500, "Iron Valley"),
        (211, "2024-02-24", 1000, "Orchard"),
        (212, "2024-02-25", 700, "Orchard"),
        (221, "2024-02-24", 1000, "Basin"),
        (222, "2024-02-25", 1400, "Basin"),
        (223, "2024-02-26", 700, "Basin"),
        (224, "2024-02-25", 600, "Basin"),
        (225, "2024-02-23", 200, "Basin"),
        (226, "2024-02-25", 700, "Basin"),
        (231, "2024-02-26", 500, "Heath"),
        (232, "2024-02-26", 410, "Heath"),
        (233, "2024-02-26", 400, "Heath"),
        (234, "2024-02-26", 200, "Heath"),
        (235, "2024-02-26", 350, "Heath"),
        (236, "2024-12-28", 250, "Heath"),
        (237, "2024-02-26", 260, "Heath"),
        (299, "2024-02-22", 100, "Foothills"),
    ]
    rows = []

    def add(order, day, outcome, minutes, cents, shop, note=None):
        missing = note is None or note.strip(" \t") == ""
        rows.append((52001 + len(rows), order, day, outcome, minutes, cents, note, shop, missing))

    # Iron Valley's two leading excesses depend on non-completions and signed charges.
    add(201, "2024-02-26", "Q", 12, 700, "Pulley")
    add(201, "2024-02-27", "P", 18, -100, "Spindle")
    add(201, "2024-02-28", "C", 11, 400, "Piston")
    add(201, "2024-02-29", "C", 13, 300, "Spindle", "done")
    add(202, "2024-02-26", "K", 15, 200, "Pulley")
    add(202, "2024-02-27", "C", 17, 450, "Piston", "\t  ")
    add(202, "2024-02-27", "C", 19, 350, "Pulley")
    add(202, "2024-02-28", "C", 23, 200, "Piston", "\n")
    add(203, "2024-02-26", "A", 18, 100, "Piston", " ")
    add(203, "2024-02-27", "C", 29, 500, "Spindle", "")
    add(203, "2024-02-28", "C", 31, 200, "Pulley", "\t")
    add(204, "2024-02-26", "C", 37, 2000, "Piston", "")
    add(204, "2024-02-26", "C", 41, 2400, "Piston", "\u00a0")
    add(204, "2024-02-27", "A", 34, 400, "Spindle")

    # Orchard includes zero and negative excesses.
    add(211, "2024-02-26", "C", 43, 600, "Piston", " ")
    add(211, "2024-02-27", "C", 47, 500, "Pulley")
    add(211, "2024-02-28", "C", 53, -100, "Piston", "")
    add(211, "2024-02-29", "C", 59, 0, "Piston", "\t")
    add(212, "2024-02-26", "C", 61, 200, "Spindle")
    add(212, "2024-02-27", "C", 67, 400, "Piston", " \t ")

    # Pulley pauses and Spindle completions can be repeated or absent independently.
    add(221, "2024-02-26", "P", 17, 300, "Pulley")
    add(221, "2024-02-27", "P", 16, 200, "Pulley")
    add(221, "2024-02-28", "C", 32, 500, "Spindle")
    add(221, "2024-02-29", "C", 11, 200, "Piston")
    add(222, "2024-02-26", "P", 7, 1100, "Pulley")
    add(222, "2024-02-27", "C", 39, 350, "Piston")
    add(222, "2024-02-28", "C", 5, 300, "Pulley")
    add(223, "2024-02-27", "P", 16, 300, "Pulley")
    add(223, "2024-02-27", "C", 13, 200, "Spindle")
    add(223, "2024-02-28", "C", 3, 400, "Spindle")
    add(223, "2024-02-28", "P", 50, 200, "Spindle")
    add(224, "2024-02-26", "P", 8, 400, "Pulley")
    add(224, "2024-02-27", "P", 10, 200, "Pulley")
    add(224, "2024-02-28", "C", 19, 300, "Spindle")
    add(224, "2024-02-29", "C", 16, -100, "Piston")
    add(225, "2024-02-27", "C", 10, 800, "Spindle")
    add(226, "2024-02-26", "P", 7, 100, "Pulley")

    # Out-of-order entries, repeated milestones, strict day boundaries and missing milestones.
    add(231, "2024-02-29", "K", 9, -50, "Spindle")
    add(231, "2024-02-27", "K", 8, 10, "Piston")
    add(231, "2024-02-28", "A", 15, 100, "Pulley")
    add(231, "2024-02-29", "A", 12, 50, "Spindle")
    add(231, "2024-03-01", "C", 25, 200, "Pulley")
    add(231, "2024-03-02", "C", 26, 200, "Spindle")
    add(232, "2024-02-27", "K", 8, 40, "Piston")
    add(232, "2024-02-27", "A", 10, 100, "Pulley")
    add(232, "2024-02-29", "A", 17, 100, "Pulley")
    add(232, "2024-03-02", "C", 19, 100, "Piston")
    add(232, "2024-02-29", "C", 20, 100, "Piston")
    add(233, "2024-02-28", "K", 3, 25, "Pulley")
    add(233, "2024-02-29", "A", 7, 30, "Spindle")
    add(234, "2024-02-29", "A", 8, 80, "Spindle")
    add(234, "2024-03-01", "C", 9, 100, "Pulley")
    add(235, "2024-02-27", "C", 6, 50, "Pulley")
    add(235, "2024-02-28", "K", 7, 50, "Piston")
    add(235, "2024-02-29", "A", 8, 100, "Piston")
    add(235, "2024-03-01", "C", 9, 100, "Piston")
    add(236, "2024-12-31", "K", 4, 10, "Spindle")
    add(236, "2025-01-01", "A", 5, 50, "Pulley")
    add(236, "2025-01-02", "C", 6, 90, "Piston")
    add(237, "2024-02-28", "K", 12, 30, "Spindle")
    add(237, "2024-03-01", "C", 15, 80, "Pulley")

    add(201, "2024-03-01", "C", 36, 222, "Gasket")
    add(204, "2024-02-28", "C", 23, 999, "Gasket")
    add(233, "2024-03-01", "C", 14, 330, "Gasket")
    add(299, "2024-02-27", "C", 51, 900, "Piston")
    add(299, "2024-02-28", "C", 52, 800, "Pulley")
    return parents, rows


def _instruments() -> list[tuple]:
    rows = []

    def add(station, day, diagnosis, readings, cents, network, note=None):
        hold = note == "HOLD"
        rows.append((53001 + len(rows), station, day, diagnosis, readings, cents, note, network, hold))

    # Tied leaders, multiple last-day checks, and higher single-day totals.
    add(301, "2024-02-28", "V", 25, -15, "Marsh")
    add(301, "2024-02-25", "W", 10, 200, "Marsh", "HOLD")
    add(301, "2024-02-27", "E", 4, 1200, "Marsh")
    add(301, "2024-02-28", "W", 11, -60, "Marsh", "HOLD")
    add(302, "2024-02-26", "W", 21, 500, "Marsh", "HOLD\n")
    add(302, "2024-02-29", "D", 29, 125, "Marsh")
    add(303, "2024-02-28", "W", 38, 410, "Marsh", "x\nHOLD")
    add(303, "2024-02-29", "V", 11, 680, "Marsh", "HOLD")
    add(304, "2024-02-27", "W", 160, 525, "Marsh", "HOLD\t")
    add(304, "2024-02-27", "W", 100, 310, "Marsh", " HOLD")
    add(305, "2024-02-29", "W", 18, 135, "Marsh", "hold")
    add(306, "2024-02-27", "W", 9, 333, "Marsh", "HOLD")

    # Station 301 has a different last day here.
    add(301, "2024-03-28", "E", 15, 300, "Estuary")
    add(301, "2024-03-29", "V", 45, 45, "Estuary")
    add(305, "2024-03-01", "W", 10, 25, "Estuary", "HOLD")
    add(305, "2024-03-06", "W", 49, 483, "Estuary", "")
    add(303, "2024-03-04", "W", 60, 560, "Estuary")

    # Signal losses can occur in other networks or on the same day.
    add(302, "2024-02-28", "L", 2, 225, "Ridge")
    add(302, "2024-03-01", "L", 13, 75, "Ridge")
    add(307, "2024-02-27", "D", 3, 810, "Ridge")
    add(307, "2024-02-28", "L", 11, 176, "Ridge")
    add(308, "2024-03-03", "L", 55, 60, "Ridge")
    add(309, "2024-03-04", "D", 39, 670, "Ridge")
    add(309, "2024-03-04", "L", 1, 620, "Ridge")
    add(309, "2024-03-04", "L", 1, 740, "Ridge")
    add(317, "2024-03-04", "D", 6, 260, "Ridge")
    add(317, "2024-03-05", "D", 6, 250, "Ridge")
    add(317, "2024-03-06", "L", 2, 280, "Ridge")

    # Leap day, start and end of the inclusive window, and a misleading later fault.
    add(310, "2024-02-28", "E", 35, 560, "Dune")
    add(310, "2024-03-06", "V", 25, -48, "Dune")
    add(310, "2024-03-06", "V", 20, 14, "Dune")
    add(311, "2024-02-28", "E", 15, 200, "Dune")
    add(311, "2024-03-07", "V", 64, 190, "Dune")
    add(312, "2024-03-05", "E", 21, 790, "Dune")
    add(312, "2024-02-27", "E", 10, 60, "Dune")
    add(312, "2024-03-08", "V", 4, 30, "Dune")
    add(313, "2024-04-01", "E", 65, 110, "Dune")
    add(313, "2024-04-01", "V", 18, 220, "Dune")
    add(314, "2024-03-01", "V", 100, 810, "Dune")
    add(315, "2024-03-01", "V", 20, 25, "Dune")
    add(315, "2024-03-02", "E", 15, 70, "Dune")

    # No eligible Prairie station, but a valid cross-network pass over New Year.
    add(316, "2024-12-31", "E", 95, 250, "Prairie")
    add(316, "2025-01-01", "V", 25, 30, "Ridge")
    add(303, "2024-03-14", "W", 101, 760, "Prairie", "HOLD")
    add(318, "2024-03-14", "E", 79, 370, "Prairie")

    add(301, "2024-02-01", "E", 36, 800, "Mesa")
    add(301, "2024-02-02", "W", 45, 990, "Mesa", "HOLD")
    add(302, "2024-02-26", "D", 48, 510, "Mesa")
    add(308, "2024-02-28", "L", 44, 560, "Mesa")
    return rows


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    """Return fresh raw parent and detail lists in the question file's positional order."""
    if d == 51:
        return [], _fabric()
    if d == 52:
        return _maintenance()
    if d == 53:
        return [], _instruments()
    raise ValueError(f"Unknown domain {d}")
