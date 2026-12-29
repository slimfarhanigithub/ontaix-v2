"""Small independent populations for exercising semantic question boundaries."""

from datetime import date, timedelta


def _day(offset):
    # Cross a month boundary and a leap day.
    return (date(2024, 2, 26) + timedelta(days=offset)).isoformat()


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    parents, details = [], []
    if d == 51:

        def dye(batch, day, house, code, metres, cents, note=None):
            hold = note is not None and "HOLD" in note.split("\n")
            details.append((1001 + len(details), batch, _day(day), code, metres, cents, note, house, hold))

        # Rinses on both endpoints. Only one batch credit for multiple fixes.
        dye(101, 0, "Amber", "T", 40, 101)
        dye(101, 0, "Amber", "R", 5, 7)
        dye(101, 1, "Amber", "X", 42, -23, "hold")
        dye(101, 1, "Amber", "R", 6, -5)
        dye(101, 3, "Amber", "S", 7, 11)
        dye(101, 4, "Amber", "B", 5, 13)
        dye(101, 6, "Amber", "X", 41, 17, "red\nHOLD\nblue")
        dye(101, 7, "Amber", "X", 40, 19, "clear")
        dye(101, -1, "Amber", "S", 51, 29)
        dye(101, 1, "Flax", "T", 39, 31)

        # Flax overtakes Madder well after its own window closes.
        dye(102, 0, "Madder", "T", 55, 37, "HOLD")
        dye(102, 4, "Flax", "T", 35, 41)
        dye(102, 12, "Flax", "T", 32, 43)
        dye(102, 2, "Flax", "S", 48, 47)
        dye(102, 7, "Flax", "X", 52, 53, "HOLDING")
        dye(102, 7, "Flax", "R", 23, 59)
        dye(102, 0, "Lichen", "R", 33, 61)
        dye(102, 1, "Lichen", "B", 44, 67)
        dye(102, 10, "Flax", "X", 55, -71, "HOLD\n")

        # Tied leaders, repeated rinses at a single house, intervening rinse.
        dye(103, 1, "Amber", "T", 80, 73, " HOLD")
        dye(103, 2, "Flax", "T", 40, 79, "red\nHOLD")
        dye(103, 3, "Flax", "T", 40, 83, "HOLD\r\n")
        dye(103, 3, "Madder", "X", 52, 89, "HOLD")
        dye(103, 2, "Lichen", "R", 23, 97)
        dye(103, 3, "Lichen", "R", 41, 103)
        dye(103, 4, "Madder", "B", 11, 107)

        # Tied runners-up. A later tint cannot restart the first-tint clock.
        dye(104, 0, "Lichen", "T", 80, 109)
        dye(104, 0, "Amber", "T", 40, 113, "HOLD ")
        dye(104, 0, "Madder", "T", 40, 127)
        dye(104, 2, "Madder", "R", 31, 131)
        dye(104, 4, "Lichen", "X", 44, -137)
        dye(104, 5, "Lichen", "T", 31, 139)
        dye(104, 8, "Lichen", "X", 53, 149)
        dye(105, 0, "Amber", "T", 40, 151, "HOLD")
        dye(105, 0, "Amber", "X", 42, 157, "x\nHOLD\ny")
        dye(105, 8, "Flax", "X", 46, -163, "note\tHOLD")
        dye(105, 9, "Lichen", "R", 31, 167)
        dye(105, 8, "Amber", "B", 21, 173)
        dye(105, 10, "Amber", "B", 21, 179)
        dye(106, 1, "Madder", "R", 21, 181)
        dye(106, 1, "Lichen", "R", 23, 191)
        dye(106, 1, "Madder", "B", 23, 193)
        dye(106, 2, "Madder", "B", 24, 197)
        dye(106, 3, "Flax", "X", 43, 199)
        dye(107, 3, "Madder", "X", 22, 211)
        dye(107, 2, "Lichen", "X", 22, 223)
        dye(107, 0, "Madder", "T", 22, 227)
        dye(108, 0, "Amber", "T", 63, 229)
        dye(108, 1, "Outside", "X", 49, 233)
        dye(108, 2, "Outside", "R", 55, 239)
        dye(108, 2, "Outside", "T", 99, 241)

    elif d == 52:

        def order(oid, day, amount, region):
            parents.append((oid, _day(day), amount, region))

        def op(day, shop, code, minutes, cents, note: str | None = "logged"):
            oid, request, _, _ = parents[-1]
            actual = (date.fromisoformat(request) + timedelta(days=day)).isoformat()
            blank = note is None or not note.strip(" \t")
            details.append((2001 + len(details), oid, actual, code, minutes, cents, note, shop, blank))

        order(201, 0, 1000, "Basin")
        op(0, "Spindle", "A", 30, 101, None)
        op(1, "Spindle", "C", 25, 103)
        op(1, "Spindle", "P", 10, -107)
        op(2, "Pulley", "C", 32, 109)
        op(3, "Pulley", "K", 5, -113, "")
        op(0, "Piston", "Q", 5, 127)
        op(-1, "Piston", "C", 600, 131, " ")

        # Tied minutes, more Spindle completions. A start on day zero is too late.
        order(202, 3, 500, "Heath")
        op(0, "Spindle", "C", 11, 137)
        op(0, "Spindle", "C", 19, 139)
        op(2, "Spindle", "K", 20, 149, " \t ")
        op(0, "Pulley", "A", 45, -151)
        op(1, "Pulley", "C", 5, 157)
        op(1, "Piston", "K", 15, -163, None)

        # Three-way tie goes to Piston. Both paused rows precede completion.
        order(203, 5, 0, "Iron Valley")
        op(2, "Spindle", "C", 30, -167, "")
        op(2, "Pulley", "C", 21, -173, None)
        op(2, "Pulley", "K", 9, 179)
        op(0, "Piston", "P", 6, 181)
        op(1, "Piston", "P", 4, 191, "")
        op(3, "Piston", "C", 20, 193)
        op(-1, "Spindle", "K", 70, 197)

        order(204, -2, -200, "Orchard")
        op(-1, "Spindle", "A", 43, 199, None)
        op(0, "Spindle", "C", 17, 211, "\n")
        op(1, "Pulley", "P", 7, 223, None)
        op(2, "Spindle", "C", 18, 227)
        op(2, "Pulley", "K", 9, 229)
        order(205, 2, 0, "Orchard")
        op(1, "Pulley", "C", 11, 233)
        op(1, "Spindle", "C", 19, 239)
        op(0, "Pulley", "K", 9, 241, "\t")
        op(2, "Pulley", "K", 7, 251)
        order(206, 3, 100, "Iron Valley")
        op(0, "Piston", "K", 14, 257, None)
        order(207, 1, 200, "Iron Valley")
        op(0, "Spindle", "C", 17, 263)
        op(2, "Outside", "K", 91, 269, None)
        order(208, 0, 0, "Basin")
        op(1, "Pulley", "C", 27, 271)
        order(209, 0, -200, "Heath")
        op(1, "Spindle", "C", 36, 277)
        order(210, 4, 555, "Basin")
        op(0, "Piston", "A", 30, 281, None)
        op(1, "Spindle", "Q", 9, -283)
        op(2, "Outside", "C", 11, 293)
        order(211, 7, 100, "Iron Valley")
        op(-1, "Piston", "C", 20, 307, None)
        op(-2, "Spindle", "A", 13, 311)
        order(212, 1, 314, "Basin")
        order(213, 2, 1, "Heath")
        op(-1, "Spindle", "A", 5, 313)
        op(-1, "Pulley", "C", 44, 317)
        op(1, "Spindle", "C", 33, 0)
        op(2, "Pulley", "C", 34, -331)
        op(2, "Piston", "C", 41, 337)
        order(214, 0, 1000, "Outside")
        op(0, "Spindle", "A", 83, 347, None)
        op(1, "Pulley", "C", 17, 349)

    elif d == 53:

        def check(station, day, network, code, readings, cents, note=None):
            details.append(
                (
                    3001 + len(details),
                    station,
                    _day(day),
                    code,
                    readings,
                    cents,
                    note,
                    network,
                    note == "HOLD",
                )
            )

        # Both leaks qualify at seven days. The next check day has two passes.
        check(301, 0, "Dune", "W", 2, 11)
        check(301, 0, "Dune", "W", 3, 13)
        check(301, 0, "Dune", "E", 5, 17)
        check(301, 0, "Dune", "D", 7, 19)
        check(301, 7, "Dune", "V", 11, 89)
        check(301, 7, "Dune", "V", 13, -3)
        check(301, 9, "Marsh", "V", 17, 999)
        check(302, 0, "Dune", "E", 19, 23)
        check(302, 0, "Dune", "E", 23, -29)
        check(302, 1, "Dune", "D", 29, 31)
        check(302, 1, "Dune", "L", 31, -37)
        check(302, 2, "Ridge", "V", 37, 41)
        check(302, 3, "Dune", "D", 41, -119)
        check(302, 3, "Dune", "W", 43, 20)
        check(302, 4, "Outside", "V", 47, 43)
        check(303, 4, "Dune", "V", 53, 800)
        check(303, 4, "Dune", "V", 59, 900)

        # Mixed next day blocks a later pass. Equal magnitudes of opposite sign.
        check(304, 0, "Marsh", "E", 61, 47)
        check(304, 0, "Marsh", "W", 67, -53)
        check(304, 1, "Marsh", "V", 71, 59)
        check(304, 1, "Marsh", "D", 73, -61, "HOLD")
        check(304, 8, "Marsh", "V", 79, 67)
        check(304, 10, "Marsh", "D", 83, -113, "HOLD\n")
        check(304, 10, "Marsh", "L", 89, -100)
        check(304, 10, "Marsh", "V", 97, 148)
        check(305, 1, "Marsh", "W", 101, 71)
        check(305, 2, "Marsh", "V", 103, 73)
        check(305, 4, "Marsh", "E", 107, 65)
        check(305, 5, "Estuary", "D", 109, -101, "hold")
        check(305, 6, "Estuary", "D", 113, -103, " HOLD")

        check(306, 0, "Prairie", "W", 127, 79)
        check(306, 1, "Prairie", "W", 131, 83)
        check(306, 8, "Prairie", "V", 137, 89)
        check(306, 9, "Prairie", "E", 139, 97)
        check(306, 9, "Prairie", "D", 149, -101)
        check(306, 9, "Prairie", "D", 151, -103)
        check(307, 0, "Prairie", "E", 157, -107)
        check(307, 0, "Prairie", "D", 163, -109)
        check(307, 4, "Prairie", "D", 167, -130)

        # A large single adjustment cancels. No power faults here.
        check(308, 0, "Estuary", "D", 173, 0)
        check(308, 1, "Estuary", "D", 179, 113)
        check(308, 1, "Estuary", "L", 181, -127, "HOLD")
        check(308, 2, "Estuary", "L", 191, -500, "HOLDING")
        check(308, 2, "Estuary", "V", 193, 503)
        check(309, 0, "Estuary", "W", 197, -137)
        check(309, 8, "Estuary", "V", 199, 157)
        check(310, 2, "Ridge", "W", 211, 139)
        check(310, 3, "Estuary", "V", 223, -149)
        check(311, 1, "Estuary", "W", 227, 151)
        check(311, 3, "Ridge", "V", 229, 153)
        check(311, 3, "Prairie", "E", 233, 157)
    else:
        raise ValueError(f"Unknown domain {d}")
    return parents, details
