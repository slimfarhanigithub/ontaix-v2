"""Synthetic raw populations for releases 51, 52 and 53, including excluded rows."""


def _fabric():
    rows = []

    def add(batch, day, house, process, metres, cents, note=None):
        held = note is not None and "HOLD" in note.split("\n")
        rows.append((len(rows) + 1, batch, day, process, metres, cents, note, house, held))

    # Repeated lengths, exact lines, near matches and signed costs.
    add(101, "2024-01-03", "Amber", "B", 21, 94, "HOLD")
    add(101, "2024-01-03", "Amber", "B", 21, 31, "Ivory\nHOLD\nInspect")
    add(102, "2024-01-04", "Lichen", "B", 16, 1, "HOLD\nReview")
    add(102, "2024-01-05", "Lichen", "B", 13, 63, "Pale\nHOLD")
    add(103, "2024-01-04", "Amber", "B", 34, 0, "HOLD")
    add(103, "2024-01-05", "Lichen", "B", 39, -22, "HOLD")
    add(104, "2024-01-06", "Amber", "B", 28, 99, "ON HOLD")
    add(104, "2024-01-07", "Lichen", "B", 29, 82, "HOLD ")
    add(105, "2024-01-06", "Amber", "B", 19, 52, "hold")
    add(105, "2024-01-08", "Lichen", "B", 25, 82)
    add(106, "2024-01-07", "Flax", "B", 11, 72, "HOLD")
    add(107, "2024-01-07", "Woad", "B", 36, 98, "HOLD")

    # Unequal frequencies, ties, one-sided activity and non-rinses.
    add(101, "2024-01-09", "Lichen", "R", 9, 15)
    add(101, "2024-01-09", "Lichen", "R", 9, 15)
    add(101, "2024-01-10", "Flax", "R", 22, 72)
    add(101, "2024-01-11", "Flax", "X", 22, 14)
    add(102, "2024-01-11", "Lichen", "R", 13, 43)
    add(103, "2024-01-12", "Flax", "R", 14, 73)
    add(103, "2024-01-13", "Lichen", "R", 30, 21)
    add(104, "2024-01-12", "Flax", "R", 15, 21)
    add(104, "2024-01-13", "Flax", "R", 15, 21)
    add(104, "2024-01-14", "Lichen", "R", 37, 45)

    # A leap day, same-day tinting, repeated dates and cross-house activity.
    add(111, "2024-02-20", "Lichen", "S", 32, 45)
    add(111, "2024-02-23", "Amber", "T", 32, 15)
    add(111, "2024-02-27", "Amber", "S", 32, 24)
    add(111, "2024-02-27", "Amber", "T", 32, 39)
    add(111, "2024-02-29", "Amber", "S", 32, 16)
    add(111, "2024-03-01", "Lichen", "T", 32, 78)
    add(111, "2024-03-08", "Amber", "T", 32, 18)
    add(111, "2024-03-02", "Amber", "T", 32, 64)
    add(111, "2024-03-02", "Amber", "T", 32, 12)
    add(112, "2024-12-30", "Amber", "S", 25, 11)
    add(112, "2024-12-30", "Amber", "S", 25, 55)
    add(112, "2025-01-01", "Amber", "T", 25, 41)
    add(113, "2024-03-24", "Amber", "S", 27, 24)
    add(113, "2024-03-24", "Amber", "T", 27, 26)
    add(113, "2024-03-26", "Madder", "T", 27, 53)
    add(114, "2024-04-04", "Amber", "T", 16, 19)

    # Superseded tint, same-day fixing, endpoint rinses and later activity.
    add(121, "2024-05-01", "Madder", "T", 24, 710, "HOLD")
    add(121, "2024-05-03", "Madder", "X", 24, 230)
    add(121, "2024-05-05", "Flax", "T", 24, 61, "Check\nHOLD")
    add(121, "2024-05-05", "Madder", "X", 24, -13)
    add(121, "2024-05-05", "Flax", "R", 24, 12)
    add(121, "2024-05-06", "Amber", "X", 24, 975)
    add(121, "2024-05-06", "Flax", "T", 24, 21, "HOLD later")
    add(121, "2024-05-07", "Madder", "B", 24, -16)
    add(121, "2024-05-08", "Madder", "X", 24, 45)
    add(121, "2024-05-08", "Madder", "R", 24, 11)
    add(121, "2024-05-09", "Flax", "X", 24, 151)
    add(121, "2024-05-10", "Lichen", "T", 24, 712, "HOLD")
    add(122, "2024-06-02", "Madder", "T", 17, -33, "HOLD")
    add(122, "2024-06-03", "Madder", "R", 17, 15)
    add(122, "2024-06-03", "Flax", "R", 17, 21)
    add(122, "2024-06-03", "Flax", "R", 17, 21)
    add(122, "2024-06-04", "Flax", "X", 17, 51)

    # Nonpositive intervals, mistimed rinses and missing boundaries.
    add(123, "2024-06-11", "Flax", "T", 8, 24, "HOLD")
    add(123, "2024-06-12", "Flax", "R", 8, 22)
    add(123, "2024-06-13", "Madder", "R", 8, 19)
    add(123, "2024-06-14", "Flax", "X", 8, -93)
    add(124, "2024-07-01", "Flax", "R", 11, 30)
    add(124, "2024-07-02", "Madder", "T", 11, 63, "HOLD")
    add(124, "2024-07-03", "Madder", "R", 11, 8)
    add(124, "2024-07-03", "Madder", "R", 11, 9)
    add(124, "2024-07-04", "Flax", "X", 11, 21)
    add(125, "2024-07-05", "Flax", "T", 20, 33, "HOLD")
    add(125, "2024-07-06", "Flax", "R", 20, 18)
    add(125, "2024-07-07", "Flax", "X", 20, 34)
    add(125, "2024-07-08", "Madder", "R", 20, 15)
    add(126, "2024-08-03", "Madder", "T", 18, 91, "HOLD")
    add(126, "2024-08-03", "Madder", "X", 18, 24)
    add(126, "2024-08-03", "Madder", "R", 18, 17)
    add(126, "2024-08-03", "Flax", "R", 18, 12)
    add(127, "2024-08-10", "Madder", "T", 14, 38, " HOLD")
    add(127, "2024-08-11", "Madder", "R", 14, 28)
    add(127, "2024-08-11", "Flax", "R", 14, 16)
    add(127, "2024-08-12", "Flax", "X", 14, 15)
    return [], rows


def _maintenance():
    orders = [
        (201, "2024-01-02", 920, "Basin"),
        (202, "2024-01-03", 730, "Heath"),
        (203, "2024-01-08", 850, "Basin"),
        (204, "2024-01-11", 540, "Heath"),
        (205, "2024-01-12", 690, "Foothills"),
        (211, "2024-02-01", 740, "Iron Valley"),
        (212, "2024-02-03", 560, "Iron Valley"),
        (213, "2024-02-10", 680, "Iron Valley"),
        (214, "2024-02-12", 810, "Iron Valley"),
        (215, "2024-02-16", 480, "Iron Valley"),
        (216, "2024-02-20", 530, "Iron Valley"),
        (221, "2024-02-27", 920, "Orchard"),
        (222, "2024-04-03", 840, "Orchard"),
        (223, "2024-05-02", 610, "Orchard"),
        (224, "2024-12-30", 725, "Orchard"),
        (225, "2024-11-06", 990, "Orchard"),
        (231, "2024-06-01", 260, "Basin"),
        (232, "2024-06-09", 930, "Orchard"),
        (233, "2024-06-13", 685, "Basin"),
        (234, "2024-06-21", 940, "Basin"),
        (235, "2024-07-04", 720, "Orchard"),
        (236, "2024-07-10", 460, "Basin"),
        (237, "2024-07-20", 570, "Orchard"),
    ]
    rows = []

    def add(order, day, shop, outcome, minutes, cents, note=None):
        blank = note is None or note.strip(" \t") == ""
        rows.append((len(rows) + 1, order, day, outcome, minutes, cents, note, shop, blank))

    # Minute cutoff, signed amounts and different kinds of whitespace.
    add(201, "2024-01-03", "Pulley", "C", 45, 205)
    add(201, "2024-01-03", "Pulley", "C", 56, -32, " \t ")
    add(201, "2024-01-05", "Pulley", "C", 44, 341, "")
    add(201, "2024-01-05", "Piston", "C", 51, 128)
    add(201, "2024-01-05", "Spindle", "K", 0, 0)
    add(201, "2024-01-06", "Spindle", "P", 17, 78)
    add(202, "2024-01-04", "Pulley", "C", 65, 144, "")
    add(202, "2024-01-05", "Pulley", "C", 45, 144, "    ")
    add(202, "2024-01-05", "Pulley", "C", 53, 89, "\t")
    add(203, "2024-01-09", "Pulley", "C", 45, 81, "\n")
    add(203, "2024-01-09", "Pulley", "C", 48, 34, " \tAdjusted ")
    add(203, "2024-01-09", "Pulley", "C", 60, 53, "\u00a0")
    add(203, "2024-01-09", "Pulley", "P", 50, 64)
    add(204, "2024-01-12", "Piston", "C", 50, 72)
    add(204, "2024-01-12", "Pulley", "K", 47, 21)
    add(205, "2024-01-15", "Pulley", "C", 58, 91)

    # One workshop can report both outcomes, including multiple times.
    add(211, "2024-02-01", "Pulley", "K", 8, 0)
    add(211, "2024-02-02", "Pulley", "K", 11, 0)
    add(211, "2024-02-03", "Pulley", "K", 6, 0)
    add(211, "2024-02-04", "Pulley", "C", 52, 291)
    add(211, "2024-02-05", "Piston", "C", 24, 88)
    add(212, "2024-02-04", "Spindle", "C", 30, 114)
    add(212, "2024-02-04", "Piston", "P", 16, 42)
    add(213, "2024-02-11", "Pulley", "C", 31, 123)
    add(213, "2024-02-11", "Pulley", "C", 29, 109)
    add(213, "2024-02-12", "Spindle", "K", 0, 0)
    add(213, "2024-02-12", "Gasket", "C", 16, 78)
    add(214, "2024-02-13", "Spindle", "K", 0, 0)
    add(214, "2024-02-14", "Piston", "K", 0, 0)
    add(214, "2024-02-15", "Piston", "C", 40, 154)
    add(215, "2024-02-17", "Pulley", "Q", 0, 0)

    # First Spindle activity may be queued, early, same-day or in a new year.
    add(221, "2024-02-28", "Piston", "K", 0, 0)
    add(221, "2024-03-06", "Spindle", "C", 27, 112)
    add(221, "2024-03-02", "Spindle", "Q", 0, 0)
    add(221, "2024-03-02", "Spindle", "A", 18, 45)
    add(221, "2024-03-04", "Piston", "C", 33, 134)
    add(221, "2024-03-04", "Piston", "A", 12, 72)
    add(222, "2024-04-01", "Spindle", "A", 16, 71)
    add(222, "2024-04-04", "Spindle", "C", 36, 145)
    add(223, "2024-05-02", "Spindle", "K", 0, 0)
    add(223, "2024-05-06", "Spindle", "C", 47, 172)
    add(224, "2024-12-31", "Pulley", "C", 47, 159)
    add(224, "2025-01-02", "Spindle", "P", 29, 110)
    add(224, "2025-01-03", "Pulley", "C", 38, 135)
    add(224, "2025-01-04", "Spindle", "K", 0, 0)
    add(225, "2024-11-07", "Piston", "C", 21, 84)

    # Latest day across both workshops, including ties and mixed outcomes.
    add(231, "2024-06-02", "Piston", "P", 23, 57)
    add(231, "2024-06-03", "Pulley", "C", 32, 120)
    add(231, "2024-06-04", "Pulley", "C", 43, 175)
    add(231, "2024-06-04", "Piston", "C", 38, 164)
    add(231, "2024-06-04", "Piston", "A", 14, -25)
    add(232, "2024-06-10", "Piston", "C", 40, 130)
    add(232, "2024-06-11", "Pulley", "C", 36, 176)
    add(232, "2024-06-11", "Piston", "P", 12, 24)
    add(233, "2024-06-14", "Pulley", "A", 10, 31)
    add(233, "2024-06-15", "Piston", "C", 27, 95)
    add(233, "2024-06-15", "Pulley", "K", 0, 0)
    add(234, "2024-06-22", "Piston", "C", 28, 102)
    add(234, "2024-06-23", "Pulley", "Q", 0, 0)
    add(234, "2024-06-23", "Piston", "A", 14, 48)
    add(235, "2024-07-05", "Pulley", "C", 29, 101)
    add(235, "2024-07-05", "Piston", "C", 35, 122)
    add(236, "2024-07-11", "Spindle", "Q", 0, 0)
    add(236, "2024-07-12", "Pulley", "C", 25, 114)
    add(237, "2024-07-22", "Piston", "C", 20, 95)
    add(237, "2024-07-21", "Pulley", "Q", 0, 0)
    add(237, "2024-07-22", "Piston", "Q", 0, 0)
    return orders, rows


def _checks():
    rows = []

    def add(station, day, network, code, count, cents, note=None):
        rows.append((len(rows) + 1, station, day, code, count, cents, note, network, note == "HOLD"))

    # Threshold, sign, repeated reading counts and diagnosis filters.
    add(301, "2024-01-09", "Dune", "D", 12, -1)
    add(301, "2024-01-09", "Dune", "L", 12, -43)
    add(302, "2024-01-10", "Estuary", "D", 18, -22)
    add(302, "2024-01-11", "Estuary", "L", 17, -12)
    add(303, "2024-01-10", "Dune", "D", 11, -58)
    add(303, "2024-01-11", "Estuary", "L", 11, -19)
    add(304, "2024-01-12", "Dune", "L", 26, 0)
    add(304, "2024-01-12", "Estuary", "D", 28, 21)
    add(305, "2024-01-13", "Dune", "W", 31, -15)
    add(305, "2024-01-14", "Estuary", "E", 25, -31)
    add(306, "2024-01-14", "Prairie", "D", 27, -16)
    add(306, "2024-01-15", "Mesa", "L", 22, -36)

    # Repeated pairs and unmatched station, date or network.
    add(311, "2024-04-02", "Marsh", "V", 14, 11)
    add(311, "2024-04-02", "Marsh", "E", 17, -23)
    add(311, "2024-04-02", "Marsh", "E", 12, -13)
    add(311, "2024-04-03", "Marsh", "E", 9, -18)
    add(311, "2024-04-03", "Marsh", "V", 22, 16)
    add(312, "2024-04-02", "Marsh", "E", 15, -12)
    add(312, "2024-04-02", "Marsh", "V", 18, 15)
    add(312, "2024-04-02", "Marsh", "V", 19, 10)
    add(313, "2024-04-05", "Marsh", "V", 16, 13)
    add(313, "2024-04-06", "Marsh", "E", 11, -21)
    add(314, "2024-04-05", "Marsh", "E", 13, -31)
    add(314, "2024-04-05", "Ridge", "V", 10, 14)
    add(315, "2024-04-07", "Marsh", "V", 23, 6)
    add(315, "2024-04-07", "Prairie", "E", 15, -12)
    add(316, "2024-04-08", "Dune", "V", 12, 12)
    add(316, "2024-04-08", "Dune", "E", 13, -34)

    # Leak dates cross leap day and both endpoints have ties.
    add(321, "2024-02-12", "Ridge", "L", 13, -12)
    add(321, "2024-02-22", "Ridge", "W", 14, -11)
    add(321, "2024-02-22", "Ridge", "W", 12, -14)
    add(321, "2024-02-29", "Ridge", "W", 17, -9)
    add(322, "2024-03-05", "Ridge", "W", 18, -31)
    add(323, "2024-03-05", "Ridge", "W", 11, -25)
    add(322, "2024-03-15", "Ridge", "L", 22, -15)
    add(323, "2024-03-22", "Marsh", "W", 16, -24)

    # First exact note, a same-day pass and a mixed set of subsequent checks.
    add(331, "2024-07-01", "Dune", "E", 9, -16, "Inspect\nHOLD")
    add(331, "2024-07-02", "Prairie", "V", 14, -310)
    add(331, "2024-07-03", "Prairie", "E", 21, 14, "HOLD")
    add(331, "2024-07-03", "Dune", "V", 13, -207)
    add(331, "2024-07-04", "Dune", "W", 14, -315)
    add(331, "2024-07-04", "Marsh", "V", 18, -112)
    add(331, "2024-07-08", "Prairie", "V", 12, -83)
    add(331, "2024-07-05", "Dune", "V", 18, 15)
    add(331, "2024-07-05", "Dune", "V", 19, 21)
    add(331, "2024-07-05", "Prairie", "D", 13, -96)
    add(331, "2024-07-05", "Dune", "E", 17, -17)
    add(331, "2024-07-05", "Estuary", "W", 21, 161)
    add(331, "2024-07-06", "Prairie", "D", 12, -41, "HOLD")
    add(332, "2024-07-03", "Dune", "V", 13, -18, "HOLD")
    add(332, "2024-07-05", "Prairie", "V", 12, -58)
    add(332, "2024-07-05", "Dune", "L", 13, 21)
    add(332, "2024-07-06", "Dune", "V", 18, -33)

    # Positive and zero daily totals, inexact notes and absent later passes.
    add(333, "2024-08-01", "Dune", "L", 9, -11, "HOLD")
    add(333, "2024-08-02", "Dune", "V", 15, -16)
    add(333, "2024-08-02", "Prairie", "E", 17, 57)
    add(333, "2024-08-03", "Prairie", "V", 15, -91)
    add(334, "2024-08-04", "Prairie", "E", 13, 4, "HOLD")
    add(334, "2024-08-05", "Prairie", "V", 15, -17)
    add(334, "2024-08-05", "Prairie", "W", 13, 17)
    add(335, "2024-08-06", "Dune", "E", 11, -15, "HOLD ")
    add(335, "2024-08-06", "Prairie", "E", 13, -12, "hold")
    add(335, "2024-08-06", "Dune", "E", 14, -19, "HOLD\n")
    add(335, "2024-08-07", "Dune", "V", 13, -103)
    add(336, "2024-08-08", "Estuary", "E", 14, -9, "HOLD")
    add(336, "2024-08-10", "Prairie", "V", 12, -128)
    add(337, "2024-08-11", "Dune", "V", 18, -62)
    add(337, "2024-08-12", "Dune", "E", 11, -16, "HOLD")
    add(337, "2024-08-12", "Prairie", "V", 13, -113)
    add(337, "2024-08-13", "Estuary", "V", 17, -127)
    add(337, "2024-08-14", "Prairie", "E", 9, -135)
    return [], rows


def population(d: int):
    """Return fresh parent and detail tuple lists, before any access filtering."""
    return {51: _fabric, 52: _maintenance, 53: _checks}[d]()
