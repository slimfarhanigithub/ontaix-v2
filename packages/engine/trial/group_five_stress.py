"""Synthetic, unscoped diagnostic populations for group five."""


def _day(day):
    return f"2025-03-{day:02d}"


def _kilns():
    rows = [
        # Multiple steps per kiln-day, including a tie and a missing stage.
        (101, 1, "F", 8, -9, None, "Indigo"),
        (102, 1, "F", 3, -5, "", "Indigo"),
        (103, 1, "D", 10, -3, "", "Indigo"),
        (101, 2, "F", 17, -4, " \t ", "Indigo"),
        (102, 2, "D", 8, 3, None, "Indigo"),
        (103, 2, "D", 10, 4, None, "Indigo"),
        (104, 2, "F", 12, -6, None, "Alto"),
        (105, 2, "D", 12, 4, "", "Alto"),
        (104, 3, "F", 14, -2, "\t", "Snow"),
        (103, 3, "D", 16, -1, None, "Violet"),
        (105, 4, "F", 19, 0, " ", "Indigo"),
        (106, 4, "F", 6, 3, None, "Indigo"),
        (107, 4, "F", 9, -8, "\n", "Indigo"),
        (108, 4, "F", 11, -7, " x ", "Indigo"),
        (103, 4, "D", 31, 2, None, "Indigo"),
        (105, 5, "F", 24, -2, None, "Cobalt"),
        # Repeated qualifying days, repeated kilns, and a change of kiln overnight.
        (101, 3, "G", 4, -7, "  ", "Indigo"),
        (101, 3, "G", 5, 3, "", "Alto"),
        (101, 3, "G", 3, -1, None, "Snow"),
        (101, 4, "G", 5, -3, "\t", "Indigo"),
        (101, 4, "G", 4, 8, None, "Violet"),
        (102, 3, "G", 7, 9, " ", "Indigo"),
        (102, 3, "G", 6, -2, "wet", "Indigo"),
        (102, 4, "G", 6, 5, "", "Alto"),
        (103, 2, "G", 8, -4, None, "Violet"),
        (103, 2, "G", 3, 5, None, "Snow"),
        (104, 3, "G", 7, -4, None, "Violet"),
        (104, 3, "G", 7, 4, "", "Cobalt"),
        # Step IDs deliberately do not give chronological order.
        (101, 8, "W", 6, 51, "", "Indigo"),
        (101, 4, "W", 5, 32, None, "Snow"),
        (101, 5, "R", 3, -8, "", "Alto"),
        (101, 5, "W", 3, 17, None, "Alto"),
        (101, 6, "R", 2, -6, None, "Indigo"),
        (101, 7, "W", 2, 11, "", "Alto"),
        (101, 7, "W", 1, -3, None, "Alto"),
        (101, 7, "W", 4, 13, None, "Violet"),
        (101, 7, "W", 3, 41, None, "Cobalt"),
        (102, 3, "R", 4, -3, "", "Violet"),
        (102, 4, "W", 5, 37, "", "Cobalt"),
        (102, 5, "W", 3, -7, "", "Snow"),
        (102, 6, "R", 3, -9, None, "Alto"),
        (102, 7, "W", 5, 25, None, "Indigo"),
        (103, 5, "W", 4, 31, "", "Alto"),
        (103, 5, "R", 6, -7, None, "Alto"),
        (104, 3, "R", 4, -5, None, "Cobalt"),
        (104, 7, "W", 4, 19, "", "Indigo"),
    ]
    return [], [
        (i, lot, _day(day), stage, count, variance, note, kiln, note is None or note.strip(" \t") == "")
        for i, (lot, day, stage, count, variance, note, kiln) in enumerate(rows, 1001)
    ]


def _consignments():
    parents = [
        (201, _day(1), 29, "Delta"),
        (202, _day(2), -11, "North Shore"),
        (203, _day(1), 53, "Canal"),
        (204, _day(1), 61, "Delta"),
        (205, _day(2), 8, "Upland"),
        (206, _day(2), 31, "North Shore"),
        (207, _day(1), 13, "Delta"),
        (208, _day(1), 43, "Western"),
        (209, _day(2), 29, "Delta"),
        (210, _day(1), 37, "North Shore"),
        (211, _day(3), 9, "Canal"),
    ]
    rows = [
        # Booking-day loads, exact lines, and near matches.
        (201, 1, "L", 3, 17, None, "Sable"),
        (201, 1, "L", 2, -4, "", "Thistle"),
        (201, 1, "L", 4, 33, "sealed\nHOLD\nok", "Sable"),
        (201, 2, "L", 5, 21, None, "Sable"),
        (202, 2, "L", 5, 7, "HOLD ", "Thistle"),
        (202, 2, "L", 6, 42, "HOLD", "Thistle"),
        (203, 1, "L", 3, -6, "hold", "Sable"),
        (203, 1, "L", 6, 24, "ok\nHOLD", "Thistle"),
        (204, 1, "L", 2, 19, "HOLDING", "Thistle"),
        (205, 2, "L", 3, 23, None, "Spruce"),
        (205, 3, "L", 3, 13, "", "Thistle"),
        (206, 2, "L", 4, -2, " HOLD", "Sable"),
        (208, 1, "L", 2, 47, None, "Sable"),
        (209, 2, "L", 4, 31, None, "Calder"),
        # Inspected totals can reverse the result of a row-by-row comparison.
        (201, 2, "I", 2, 1, None, "Spruce"),
        (201, 3, "I", 7, 2, "", "Spruce"),
        (201, 4, "I", 8, 3, None, "Sable"),
        (202, 3, "I", 4, 2, None, "Sable"),
        (202, 3, "I", 4, 2, None, "Spruce"),
        (203, 2, "I", 10, 1, None, "Spruce"),
        (203, 2, "I", 6, 5, None, "Sable"),
        (203, 3, "I", 5, 4, None, "Sable"),
        (204, 1, "I", 18, 8, "HOLD\ncheck", "Spruce"),
        (205, 2, "I", 5, 7, None, "Sable"),
        (206, 3, "I", 13, 1, None, "Spruce"),
        (206, 3, "I", 3, 2, None, "Sable"),
        (206, 3, "I", 19, 3, None, "Thistle"),
        (208, 2, "I", 11, 3, None, "Spruce"),
        (208, 2, "I", 3, 2, None, "Sable"),
        (211, 3, "I", 5, 2, "HOLD", "Spruce"),
        (211, 3, "I", 4, 1, None, "Sable"),
        # Releases before, on and after a hold. Some retainers repeat.
        (201, 1, "R", 19, 2, None, "Sable"),
        (201, 4, "R", 22, 6, "HOLD", "Thistle"),
        (201, 3, "R", 3, 3, None, "Sable"),
        (201, 3, "R", 7, 2, "", "Spruce"),
        (202, 3, "R", 11, 1, None, "Thistle"),
        (203, 2, "R", 20, 1, None, "Sable"),
        (204, 2, "R", 9, 8, None, "Spruce"),
        (204, 2, "R", 2, 7, None, "Calder"),
        (204, 4, "R", 30, 2, None, "Spruce"),
        (206, 2, "A", 3, 2, "HOLD", "Calder"),
        (206, 5, "R", 16, 3, None, "Sable"),
        (207, 3, "A", 6, 2, "HOLD", "Thistle"),
        (207, 3, "R", 15, 2, None, "Thistle"),
        (209, 3, "R", 7, 6, "HOLD", "Sable"),
        (209, 4, "R", 1, 7, None, "Calder"),
        (209, 5, "R", 6, 3, None, "Spruce"),
        (209, 5, "R", 5, 4, None, "Spruce"),
        (210, 3, "R", 13, 1, None, "Sable"),
        (210, 4, "A", 4, 2, "HOLD", "Thistle"),
        # Matched actions need not belong to one consignment.
        (203, 6, "A", 3, 2, None, "Sable"),
        (205, 6, "R", 7, 3, None, "Sable"),
        (205, 6, "A", 2, 3, None, "Thistle"),
        (206, 6, "R", 5, 2, None, "Thistle"),
        (205, 7, "A", 3, 2, None, "Sable"),
        (203, 7, "R", 3, 3, None, "Sable"),
        (205, 7, "A", 4, 3, None, "Spruce"),
        (205, 7, "R", 4, 2, None, "Spruce"),
        (206, 7, "A", 2, 3, None, "Thistle"),
        (203, 7, "R", 2, 2, None, "Thistle"),
        (203, 8, "A", 1, 1, None, "Spruce"),
        (205, 8, "A", 2, 1, None, "Spruce"),
        (203, 8, "R", 3, 1, None, "Spruce"),
        (205, 8, "R", 4, 1, None, "Spruce"),
        (203, 8, "A", 5, 1, None, "Sable"),
        (205, 8, "R", 6, 1, None, "Thistle"),
        (203, 9, "A", 3, 1, None, "Spruce"),
        (203, 9, "R", 3, 1, None, "Spruce"),
        (205, 9, "A", 3, 1, None, "Calder"),
        (205, 9, "R", 3, 1, None, "Calder"),
        (205, 10, "A", 3, 1, None, "Sable"),
        (205, 10, "R", 3, 1, None, "Sable"),
        (203, 10, "A", 3, 1, None, "Spruce"),
        (208, 10, "R", 3, 1, None, "Spruce"),
    ]
    return parents, [
        (
            i,
            consignment,
            _day(day),
            action,
            count,
            toll,
            note,
            quay,
            note is not None and "HOLD" in note.split("\n"),
        )
        for i, (consignment, day, action, count, toll, note, quay) in enumerate(rows, 2001)
    ]


def _rentals():
    rows = [
        # A pair of shorter hires outranks a longer single hire.
        (301, 1, "H", 20, 6, None, "Old Mill"),
        (301, 1, "S", 8, -9, None, "Old Mill"),
        (301, 1, "S", 4, 1, "", "Forum"),
        (301, 2, "H", 24, 4, "HOLD\nok", "Old Mill"),
        (301, 2, "H", 36, 8, None, "Forum"),
        (301, 2, "R", 5, -2, "", "Old Mill"),
        (301, 2, "R", 3, -2, "", "Old Mill"),
        (301, 2, "S", 6, -1, None, "Market"),
        (301, 3, "H", 11, 3, "", "Market"),
        (301, 3, "R", 3, -1, None, "Old Mill"),
        # A tie for first even though hire counts differ.
        (302, 3, "H", 52, 7, "HOLD", "Park"),
        (302, 3, "R", 4, -2, None, "Market"),
        (302, 4, "H", 26, 3, "", "Market"),
        (302, 4, "R", 4, -2, None, "Park"),
        (302, 5, "H", 26, -4, None, "Market"),
        (302, 6, "S", 12, 6, None, "Market"),
        # A tie below first place, with a large hire outside the scope.
        (303, 4, "H", 54, 2, None, "Atrium"),
        (303, 4, "H", 70, 7, None, "Museum"),
        (303, 5, "H", 26, 2, None, "Forum"),
        (303, 6, "H", 26, 4, None, "Market"),
        (303, 6, "R", 4, 2, None, "Atrium"),
        (303, 6, "S", 8, -3, None, "Forum"),
        (303, 6, "T", 7, -13, "", "Market"),
        # Relocation at the runner-up, then at the leader on a different day.
        (304, 5, "H", 39, 3, "hold", "Park"),
        (304, 5, "R", 8, -1, None, "Old Mill"),
        (304, 6, "H", 21, 6, " HOLD", "Old Mill"),
        (304, 7, "R", 4, -7, None, "Park"),
        (304, 7, "S", 3, 3, None, "Old Mill"),
        # Same-station moves, a near-threshold hire, and a zero balance.
        (305, 7, "H", 19, 4, "", "Park"),
        (305, 7, "R", 3, -1, None, "Park"),
        (305, 8, "H", 31, 0, None, "Park"),
        (305, 8, "T", 27, 8, None, "Park"),
        (305, 8, "H", 30, -10, "", "Park"),
        # A service on a different bike and an out-of-scope service.
        (306, 9, "H", 34, 3, "HOLD ", "Old Mill"),
        (306, 9, "S", 18, -6, "", "Museum"),
        (306, 9, "H", 13, -5, None, "Old Mill"),
        (307, 9, "S", 24, 1, None, "Old Mill"),
        (307, 9, "R", 2, -2, "", "Forum"),
        (306, 10, "H", 16, 6, None, "Forum"),
        (306, 11, "R", 6, 2, None, "Old Mill"),
        (308, 10, "H", 27, 3, "", "Park"),
        (308, 11, "R", 9, -3, None, "Park"),
        (308, 11, "H", 12, 5, None, "Museum"),
        (309, 11, "H", 25, 4, "", "Park"),
        (309, 11, "R", 12, -8, None, "Old Mill"),
        (309, 11, "S", 13, 1, None, "Forum"),
    ]
    return [], [
        (i, bike, _day(day), category, duration, balance, note, station, note == "HOLD")
        for i, (bike, day, category, duration, balance, note, station) in enumerate(rows, 3001)
    ]


def population(d: int) -> tuple[list, list]:
    if d == 38:
        return _kilns()
    if d == 39:
        return _consignments()
    if d == 40:
        return _rentals()
    raise ValueError(f"Unsupported domain {d!r}")
