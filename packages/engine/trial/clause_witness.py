"""Small synthetic records with independent, hand-counted boundary cases."""


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    parents = []
    details = []

    def row(entity, day, code, units, cents, area, note=None):
        if d == 51:
            flag = note is not None and "HOLD" in note.split("\n")
        elif d == 52:
            flag = note is None or note.strip(" \t") == ""
        else:
            flag = note == "HOLD"
        details.append((len(details) + 1, entity, day, code, units, cents, note, area, flag))

    if d == 51:
        # Two passes on the same batch, tied with another day's single pass.
        row(101, "2024-02-26", "B", 40, 41, "Amber", "HOLDING")
        row(101, "2024-02-26", "B", 10, 40, "Amber", "ready\nHOLD\nblue")
        row(101, "2024-02-26", "T", 7, -9, "Amber")
        row(102, "2024-02-27", "B", 50, 50, "Amber", " HOLD")
        row(102, "2024-02-27", "S", 35, 71, "Amber", "hold")
        row(103, "2024-03-01", "B", 40, 161, "Amber", "HOLD\r\n")
        row(103, "2024-03-01", "B", 0, 4, "Amber", "HOLD")
        row(103, "2024-03-01", "B", -9, -20, "Amber", "HOLD")
        row(101, "2024-02-27", "R", 4, 5, "Amber")
        row(101, "2024-02-28", "R", 6, 11, "Amber")
        row(101, "2024-02-26", "S", 11, 8, "Amber")
        row(101, "2024-03-01", "X", 3, 27, "Amber", "note\nHOLD")
        row(101, "2024-03-07", "X", 8, 973, "Amber")

        row(102, "2024-02-27", "B", 11, 44, "Lichen")
        row(102, "2024-02-27", "B", 9, 26, "Lichen")
        row(102, "2024-02-28", "B", 20, 80, "Lichen", "HOLD")
        row(102, "2024-02-28", "R", 15, -21, "Lichen", "HOLD\nnext")
        row(102, "2024-02-29", "R", 20, 17, "Lichen")
        row(102, "2024-03-05", "X", 70, 100, "Lichen", "HOLD")
        row(103, "2024-03-04", "R", 7, 80, "Lichen")
        row(103, "2024-03-01", "X", 7, 9, "Lichen")
        row(104, "2024-03-03", "R", 4, 180, "Lichen")
        row(104, "2024-03-04", "X", 10, 12, "Lichen")
        row(104, "2024-03-03", "S", 8, -112, "Lichen")
        row(108, "2024-02-26", "R", 7, 13, "Lichen")

        # The only bleaching day here has negative volume.
        row(105, "2024-03-01", "B", -10, -30, "Madder", "HOLD")
        row(105, "2024-03-01", "R", 5, 10, "Madder", "HOLD")
        row(105, "2024-03-02", "R", 5, 9, "Madder")
        row(105, "2024-03-08", "X", 5, 11, "Madder")
        row(105, "2024-03-05", "S", 5, 20, "Madder")
        row(105, "2024-03-05", "S", 5, 8, "Madder")

        # These shares are distinct, but both round to 0.09.
        row(106, "2024-03-01", "T", 43, 544, "Flax", "HOLD\r\nnext")
        row(106, "2024-03-01", "R", 20, 5, "Flax", "HOLD\n")
        row(106, "2024-03-05", "R", 20, 6, "Flax", "hold")
        row(106, "2024-03-04", "X", 5, 13, "Flax", "HOLD ")
        row(106, "2024-03-05", "S", 50, -1, "Flax")
        row(107, "2024-03-01", "R", 20, 6, "Flax")
        row(108, "2024-03-01", "X", 20, 11, "Flax")
        row(109, "2024-03-01", "S", 30, 17, "Flax")
        row(110, "2024-03-02", "R", 10, 8, "Flax")
        row(110, "2024-03-01", "S", 1, 11, "Flax")
        row(110, "2024-03-02", "S", 2, 12, "Flax")

        row(107, "2024-03-04", "X", 10, 979, "Woad")

    elif d == 52:
        parents = [
            (201, "2024-01-15", 100, "Iron Valley"),
            (202, "2024-02-01", 0, "Iron Valley"),
            (203, "2024-02-01", 40, "Iron Valley"),
            (204, "2024-03-01", 0, "Iron Valley"),
            (205, "2023-02-01", 300, "Basin"),
            (206, "2024-01-01", 0, "Basin"),
            (207, "2024-01-01", -33, "Basin"),
            (208, "2024-04-01", 20, "Orchard"),
            (209, "2024-06-01", 70, "Heath"),
            (210, "2024-03-01", 0, "Outside"),
        ]
        row(201, "2024-01-15", "Q", 16, 101, "Piston")
        row(201, "2024-01-16", "A", 34, -61, "Pulley", "")
        row(201, "2024-01-17", "K", 51, 20, "Piston", "  \t ")
        row(201, "2024-01-29", "C", 90, 110, "Pulley", "\t")
        row(201, "2024-02-01", "C", 9, 10, "Pulley")

        row(202, "2024-02-01", "A", 75, 225, "Piston", "\n")
        row(202, "2024-02-07", "K", 75, 225, "Pulley", " \t\r")
        row(203, "2024-02-02", "Q", 15, 50, "Pulley", "")
        row(203, "2024-02-07", "K", 44, 10, "Pulley", "\u00a0")
        row(203, "2024-02-29", "C", 91, 10, "Piston")
        row(204, "2024-03-01", "A", 40, 310, "Pulley", "x")
        row(204, "2024-03-02", "Q", 30, 17, "Pulley", " ")
        row(204, "2024-03-07", "K", 41, 310, "Pulley", "x")
        row(204, "2025-03-03", "C", 10, 310, "Piston")

        row(205, "2023-02-05", "K", 25, 100, "Spindle")
        row(205, "2023-02-23", "C", 45, 100, "Spindle")
        row(205, "2023-02-24", "K", 26, 25, "Spindle")
        row(205, "2024-02-05", "P", 25, 0, "Spindle")
        row(205, "2024-02-24", "P", 35, -7, "Spindle")
        row(205, "2024-02-25", "P", 23, 11, "Spindle")
        row(205, "2024-02-29", "P", 1, 0, "Spindle")
        # The empty order 207 ties 206 on minutes and has a higher ID.
        row(206, "2024-01-01", "C", 0, 450, "Spindle")

        row(208, "2024-04-05", "A", 31, 51, "Spindle", " ")
        row(208, "2024-04-26", "K", 31, 41, "Spindle")
        row(208, "2024-04-25", "K", 1, 8, "Spindle", " ")
        row(208, "2024-05-01", "C", 19, 9, "Spindle", " ")
        row(208, "2024-05-26", "P", 25, -9, "Spindle", " ")
        row(208, "2024-05-27", "P", 18, -50, "Spindle", " ")
        row(209, "2024-06-05", "C", 20, 100, "Spindle")
        row(209, "2024-07-06", "Q", 90, 100, "Spindle")
        row(209, "2024-07-31", "A", 50, -30, "Spindle")

        row(209, "2024-10-15", "K", 200, 5000, "Gasket")
        row(210, "2024-03-01", "C", 20, 555, "Piston")

    elif d == 53:
        row(301, "2024-01-01", "D", 3, 21, "Dune", "HOLD")
        row(301, "2024-01-01", "D", 39, 31, "Dune", "HOLD\n")
        row(301, "2024-01-10", "L", 43, 41, "Marsh", "note\nHOLD")
        row(302, "2024-01-01", "D", 2, 50, "Dune", " HOLD")
        row(302, "2024-01-02", "D", 40, 51, "Dune", "hold")
        row(302, "2024-01-03", "L", 42, 21, "Dune")
        row(303, "2024-01-01", "D", 4, 22, "Dune")
        row(303, "2024-01-02", "L", 15, 50, "Dune")
        row(304, "2024-01-01", "D", 15, 27, "Dune")
        row(304, "2024-01-02", "L", 1, 12, "Dune")
        row(304, "2024-01-03", "L", 2, 13, "Dune")
        row(305, "2024-01-01", "L", 100, 9, "Dune")
        row(306, "2024-01-01", "D", 39, -7, "Dune")
        row(307, "2024-01-01", "D", 3, 20, "Dune")
        row(307, "2024-02-14", "D", 7, 22, "Marsh")
        row(307, "2024-02-15", "L", 200, 30, "Prairie")

        row(308, "2023-02-03", "V", 10, 1, "Marsh")
        row(308, "2023-02-26", "V", 11, 2, "Marsh")
        row(308, "2024-02-03", "V", 13, 3, "Marsh")
        row(308, "2024-02-26", "V", 20, 4, "Marsh")
        row(308, "2024-02-27", "V", 11, 5, "Marsh")
        row(308, "2024-02-29", "V", 1, 6, "Marsh")
        row(308, "2024-03-03", "V", 16, 7, "Marsh")
        row(308, "2024-03-28", "V", 20, 8, "Marsh")
        row(308, "2024-03-29", "V", 15, 9, "Marsh")
        row(308, "2024-04-03", "V", 10, 10, "Marsh")
        row(308, "2024-04-28", "V", 10, 11, "Marsh")
        row(308, "2024-05-01", "V", 10, 12, "Marsh")
        row(308, "2024-06-04", "V", 10, 13, "Marsh")
        row(308, "2024-06-30", "V", 9, 14, "Marsh")

        # Dune ties at second place. Ridge ties at first place.
        row(301, "2024-01-15", "W", 20, 15, "Dune")
        row(301, "2024-01-16", "W", 15, -8, "Dune")
        row(302, "2024-01-15", "W", 21, 45, "Dune")
        row(303, "2024-01-15", "W", 21, -10, "Dune")
        row(304, "2024-01-15", "W", 20, 200, "Dune")
        row(301, "2024-01-15", "W", 20, 900, "Ridge")
        row(302, "2024-01-15", "W", 30, 31, "Ridge")
        row(305, "2024-01-15", "W", 30, 24, "Ridge")
        row(306, "2024-01-15", "W", 21, 10, "Ridge")
        row(304, "2024-01-15", "W", 5, -11, "Estuary")

        row(301, "2024-02-29", "E", 5, 1, "Dune")
        row(301, "2024-02-28", "V", 6, 2, "Prairie")
        row(301, "2024-03-01", "V", 7, 3, "Prairie")
        row(301, "2024-03-02", "E", 8, 4, "Prairie")
        row(302, "2023-12-29", "E", 9, 5, "Dune")
        row(302, "2024-01-03", "V", 10, 6, "Dune")
        row(303, "2024-04-01", "E", 11, 7, "Prairie")
        row(303, "2024-04-04", "E", 12, 8, "Prairie")
        row(303, "2024-04-04", "V", 13, 9, "Prairie")
        row(303, "2024-04-07", "V", 14, 10, "Prairie")
        row(304, "2024-04-03", "E", 15, 11, "Estuary")
        row(304, "2024-04-03", "V", 16, 12, "Estuary")
        row(305, "2024-03-01", "E", 17, 13, "Dune")
        row(305, "2024-02-28", "V", 18, 14, "Dune")
        row(306, "2024-01-31", "E", 19, 15, "Prairie")
        row(306, "2024-02-03", "V", 20, 16, "Estuary")
        row(307, "2024-01-31", "E", 21, 17, "Dune")

        row(307, "2024-01-15", "W", 20, 2222, "Mesa")
    else:
        raise ValueError(f"Unknown domain {d}")
    return parents, details
