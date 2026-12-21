"""Deterministic raw trial populations. Each call returns fresh, unfiltered tuples."""

from datetime import date, timedelta
from random import Random

# Day zero is a Monday. Day 7 is New Year's Day, 66 is leap day, 98 is April 1.
_EPOCH = date(2023, 12, 25)

# A detail tag combines its state code with its location's initial.
# '*' always denotes the excluded location at that level.
_AREAS = {
    34: {"R": "River Gate", "O": "Oriole", "H": "Hazel", "B": "Beacon", "*": "Summit"},
    35: {"I": "Iris", "J": "Jade", "S": "Silver Hall", "*": "Willow"},
    36: {"H": "Heather", "M": "Moss", "F": "Flint", "*": "Slate"},
    37: {"E": "Elm", "C": "Coral", "F": "Fir", "G": "Granite", "*": "Sand"},
}
_ZONES = {
    35: {"C": "City", "L": "Lake", "F": "Forest", "O": "Old Town", "*": "Northern"},
    37: {"M": "Main", "R": "Rural", "I": "Industrial", "*": "Rail"},
}
_STATES = {34: "LCIR", 35: "PMEB", 36: "SAR", 37: "CREW"}
_NOTES = (
    None,
    "",
    " ",
    "\t  \t",
    "\n",
    "ok",
    "HOLD",
    "HOLD ",
    " HOLD",
    "hold",
    "HOLD\r\nnext",
    "x\nHOLD\ny",
    "HOLD\nend",
    "start\nHOLD",
    "HOLDER",
    "on HOLD",
    "\u00a0",
    "\tHOLD",
    "HOLD\nHOLD",
    "a\tb",
)


def _day(offset):
    return (_EPOCH + timedelta(days=offset)).isoformat()


def _flag(domain, note):
    if domain == 34:
        return note is not None and "HOLD" in note.split("\n")
    if domain == 35:
        return note is None or not note.strip(" \t")
    if domain == 36:
        return note == "HOLD"
    return note is None


class _Rows:
    def __init__(self, domain, case):
        self.domain = domain
        self.rng = Random(114403 + domain * 100 + case)
        self.parents = []
        self.details = []

    def parent(self, key, day, cents, zone):
        self.parents.append((key, _day(day), cents, _ZONES[self.domain][zone]))

    def add(self, key, *events):
        for day, tag, amount, cents, *note in events:
            text = note[0] if note else "ok"
            location = _AREAS[self.domain][tag[1]]
            self.details.append(
                (
                    1001 + 3 * len(self.details),
                    key,
                    _day(day),
                    tag[0],
                    amount,
                    cents,
                    text,
                    location,
                    _flag(self.domain, text),
                )
            )

    def hidden(self):
        # Include raw rows that would alter results if considered in scope.
        if self.domain == 34:
            self.add(1, (-21, "I*", 8, 320, "HOLD"), (7, "R*", 90, -110))
            self.add(90, (7, "I*", 0, 0), (12, "C*", 52, 18, None))
        elif self.domain == 36:
            self.add(1, (-21, "S*", 40, 31), (7, "R*", 31, -30, "HOLD"))
            self.add(90, (7, "S*", 15, 20, None), (7, "R*", 15, -90))
        else:
            self.parent(851, 7, 760, "*")
            self.parent(859, 10, -70, "*")
            if self.domain == 35:
                self.add(851, (3, "EI", 53, -870, ""), (7, "PJ", 0, 30))
                self.add(1, (-17, "P*", 98, 420), (7, "M*", 57, -210, None))
                self.add(849, (2, "E*", 23, 400, None))
                self.add(None, (7, "MS", 80, 77))
                self.add(9901, (21, "EI", 50, 201))
            else:
                self.add(851, (6, "CE", 96, 404, None), (10, "RC", 80, -10))
                self.add(1, (-17, "W*", 20, 400), (7, "R*", 51, -200, None))
                self.add(849, (2, "C*", 17, -88, ""))
                self.add(None, (7, "WE", 100, -190))
                self.add(9901, (21, "RG", 56, 240))


def _parcels(r, case):
    a = r.add
    if case == 1:
        # Same-day order, intervening events and repeated inspections.
        a(
            1,
            (0, "IR", 1, 6),
            (0, "CO", 4, 2),
            (0, "IO", 0, -9),
            (0, "LR", 3, -6, "HOLD\nstop"),
            (0, "RR", 8, 6),
            (1, "RR", 0, 12),
            (1, "RR", 9, 12),
            (2, "IR", 1, -3),
            (3, "CR", 2, 0),
            (4, "LR", 1, -5),
        )
        a(
            2,
            (0, "LO", 5, 4),
            (1, "IO", 1, -1),
            (2, "LR", 7, 4),
            (3, "RO", 5, 8, "pre\nHOLD"),
            (4, "CO", 0, 4),
        )
        a(
            3,
            (0, "IR", 2, 8, None),
            (1, "CR", 6, 6),
            (1, "RB", 9, 0, "x\nHOLD\nx"),
            (1, "IB", 4, -4),
            (1, "IB", 2, 4, "HOLD"),
            (2, "CO", 0, -4),
        )
        a(
            4,
            (1, "LO", 6, -7, "HOLD "),
            (2, "LO", 6, -4),
            (3, "LO", 3, -3),
            (4, "RO", 1, -1),
            (5, "CO", 4, 7),
            (6, "CO", 5, -8),
            (8, "CO", 6, -2, "x\r\nHOLD\r\n"),
        )
        # Three equal piece totals below a distinct leader, then a new week.
        a(
            5,
            (0, "LH", 7, 24),
            (1, "CH", 4, 12),
            (2, "LH", 2, -60),
            (2, "CH", 2, 6),
            (5, "CH", 4, 6),
            (6, "IH", 5, -5),
            (7, "CH", 0, -9),
            (8, "LH", 1, -2),
        )
        a(
            6,
            (3, "IB", 3, 0, " HOLD"),
            (5, "IB", 2, -3),
            (6, "RB", 7, 3),
            (7, "RB", 4, -11, "HOLD"),
            (9, "RB", 3, 3),
        )
        a(
            7,
            (7, "CB", 13, -2, ""),
            (9, "CB", 3, 3),
            (10, "CB", 7, 4),
            (10, "IB", 4, 0),
            (11, "IB", 5, 2),
            (12, "IB", 9, 3),
        )
        a(
            8,
            (35, "CR", 6, 12),
            (36, "LR", 3, -3),
            (37, "CR", 3, -3),
            (38, "IR", 1, 9),
            (39, "IR", 5, 6, "HOLD"),
        )
        a(9, (35, "CO", 9, 17), (36, "LO", 4, -4), (37, "LO", 5, -6), (38, "IO", 6, 36), (39, "RO", 0, 5))
        # Equal maximal windows in an otherwise quiet month.
        a(10, (66, "LH", 18, -9), (66, "RH", 3, -6), (70, "LH", 18, -3), (71, "IH", 1, 8))
        a(11, (66, "LB", 18, -3), (70, "RB", 2, 5))
    elif case == 2:
        # Eight collected parcels, exactly one with a hold at a separate hub.
        for key in range(1, 9):
            a(key, (6, "CR", 0 if key < 5 else 2, 1, "HOLD" if key == 2 else ""))
        a(1, (6, "IB", 0, -5, "\nHOLD\n"), (6, "RR", 1, -2))
        a(2, (7, "IB", 0, -4, "HOLD\r\n"), (7, "IB", 1, -4, "hold"))
        a(3, (8, "LB", 0, -5, " HOLD"), (9, "LB", 0, -2, None))
        a(4, (9, "CR", 0, 7), (10, "LR", 1, -2))
    else:
        # Equal totals, changes of month and year, and overlapping reviews.
        for i in range(1, 7):
            h = "ROHBRO"[i - 1]
            a(
                i,
                (4, "L" + h, 5, 8 - i, "HOLD" if i % 2 else "ok"),
                (4, "I" + h, i, 0),
                (6, "C" + h, 5, -i),
                (7, "R" + h, 5, 4 - i),
                (8, "I" + h, 1, -5, "last\nHOLD"),
            )
        a(
            11,
            (17, "IB", 3, 7),
            (17, "LB", 7, 0),
            (17, "RB", 2, 6),
            (21, "IB", 0, -8, "HOLD\r"),
            (26, "LB", 6, -17),
        )
        a(
            12,
            (66, "IH", 0, 8),
            (67, "LH", 5, -8),
            (68, "CH", 1, 12),
            (68, "RH", 0, -12, "HOLD"),
            (68, "IH", 3, -12),
        )
        a(
            13,
            (70, "LR", 8, 5),
            (70, "CR", 8, -8, "HOLD"),
            (71, "IR", 0, -1, "HOLD"),
            (72, "RR", 7, 2),
            (73, "IR", 8, -5),
            (74, "IR", 8, 10),
            (75, "IR", 8, -4),
        )
        a(14, (70, "CO", 17, -4), (71, "CO", 2, 2), (72, "CO", 10, -17), (74, "RO", 0, -2), (75, "RO", 2, 19))
        for i in range(4):
            a(21 + i, (372 + i, "LH", i, 9 if i % 2 else -9), (372 + i, "IB", 0, -9 if i % 2 else 9, None))


def _productions(r, case):
    p, a = r.parent, r.add
    if case == 1:
        for i, subsidy in enumerate((-25, -10, -17, -15, 15, 15), 1):
            p(i, 7, subsidy, "C")
        p(8, 8, 10, "L")
        p(9, 8, -15, "L")
        p(10, 9, -2, "L")
        p(11, 37, 12, "L")
        p(20, 66, 0, "F")
        p(21, 97, 3, "F")
        p(22, 98, 3, "F")
        p(23, 99, -10, "F")
        # A first crossing at premiere, then a loss. Days 13, 14, 27 and 28.
        a(
            1,
            (4, "PI", 17, -15, ""),
            (5, "PI", 7, 18, None),
            (7, "MI", 2, 4, "\t"),
            (7, "EI", 4, 18, None),
            (8, "BI", 9, 13, " "),
            (9, "MJ", 0, -6),
            (9, "EI", 4, 8, ""),
            (14, "MI", 2, 7, None),
            (14, "MJ", 1, 3),
            (20, "MI", 10, -50, "\t"),
            (21, "EI", 4, 6, ""),
            (21, "EJ", 4, 5),
            (34, "EI", 10, 3, None),
            (35, "EI", 11, -85),
        )
        # Two tied second-place productions with dissimilar previews and receipts.
        a(
            2,
            (5, "PI", 2, 16, ""),
            (7, "EI", 6, -7, "\n"),
            (8, "MI", 4, -2),
            (9, "MI", 4, -1),
            (10, "BI", 6, -19),
            (21, "EI", 100, -11),
            (22, "ES", 0, 7),
        )
        a(
            3,
            (6, "PJ", 0, -2),
            (7, "EJ", 7, 14, None),
            (7, "MJ", 7, 5, "  "),
            (8, "BJ", 3, -9),
            (20, "BJ", 3, 5),
            (34, "EJ", 3, 16, "\t"),
            (37, "EJ", 2, -48),
        )
        a(4, (3, "PS", 0, 13, ""), (6, "PS", 0, 1, None), (7, "MS", 19, 0, "\t"), (21, "ES", 55, 66, " "))
        a(5, (36, "ES", 0, 0))
        # No day 0-13 activity for production 8. A fourth show at a new venue.
        a(
            8,
            (1, "PJ", 7, -3),
            (2, "PJ", 8, 2),
            (2, "PJ", 9, -4),
            (2, "MS", 3, 9),
            (22, "EJ", 5, 6),
            (29, "ES", 5, -12),
        )
        a(9, (8, "MS", 2, 2), (8, "EI", 6, 6), (9, "MI", 5, -5), (15, "MS", 3, 7), (15, "MI", 0, -1))
        a(
            10,
            (9, "ES", 2, -2),
            (10, "ES", 2, 4),
            (11, "ES", 0, 0),
            (12, "ES", 2, 25),
            (13, "BS", 2, -2),
            (14, "MS", 3, -9),
        )
        # Ties in receipts, attendance and circuit venue totals.
        a(20, (66, "BJ", 10, 13), (67, "EJ", 6, -2), (67, "EI", 8, 3))
        a(21, (66, "BJ", 12, 13), (67, "EJ", 4, -2), (97, "EI", 16, 5))
        a(22, (98, "EI", 8, 7), (99, "EI", 0, 1))
    elif case == 2:
        for key in (1, 2, 3):
            p(key, 66, 0 if key < 3 else 1, "O")
        p(4, 67, -1, "F")
        a(
            1,
            (65, "PJ", 0, -1, None),
            (66, "MJ", 2, -6, " \t"),
            (66, "EJ", 3, 0, ""),
            (73, "MJ", 0, 1, ""),
            (73, "EI", 2, 0, "\n"),
            (80, "EJ", 0, -8, "\t"),
        )
        a(4, (67, "PI", 0, 0, " "), (67, "MI", 0, 0, "\u00a0"))
    else:
        for key, day, cents, zone in (
            (1, 0, -4, "L"),
            (2, 6, -5, "L"),
            (3, 6, -4, "L"),
            (4, 7, 1, "L"),
            (5, 37, 3, "L"),
            (6, 38, 6, "L"),
            (7, 97, -15, "O"),
            (8, 97, -10, "O"),
            (9, 97, 1, "O"),
            (10, 98, -1, "O"),
            (11, 99, 2, "O"),
            (12, 101, 2, "O"),
            (13, 372, 5, "C"),
            (14, 373, 5, "C"),
        ):
            p(key, day, cents, zone)
        a(
            1,
            (-4, "PS", 5, -1, ""),
            (0, "ES", 3, 5),
            (0, "MS", 1, -3),
            (1, "BS", 2, 4, None),
            (4, "MS", 0, -3),
            (5, "BI", 8, -4),
            (7, "MS", 4, 7),
            (7, "MI", 0, 8),
            (14, "ES", 3, -11),
        )
        a(
            2,
            (-4, "PI", 8, -1),
            (0, "ES", 7, -4),
            (6, "PI", 1, 8),
            (7, "BS", 4, 7),
            (8, "MS", 22, -9),
            (20, "EI", 0, 37),
        )
        a(3, (6, "ES", 2, -1), (7, "BS", 5, 4), (8, "MS", 23, 20), (9, "ES", 0, -1), (10, "BS", 4, 1))
        a(
            4,
            (7, "MI", 5, 22),
            (14, "MI", 6, 3),
            (14, "MS", 1, 32),
            (14, "EJ", 8, -10, None),
            (21, "MI", 8, -9),
        )
        a(
            5,
            (36, "PJ", 4, 19, ""),
            (37, "BJ", 3, 2, "  "),
            (38, "EJ", 3, 6, None),
            (39, "EJ", 5, 11, ""),
            (52, "EJ", 3, -7, ""),
        )
        for key in (7, 8, 9):
            a(
                key,
                (90, "PJ", 1, 0, ""),
                (90, "PJ", 2, 0, "\t"),
                (90, "PJ", 0, 0, None),
                (90, "PS", 3, key),
                (96, "EJ", key, -1),
                (111, "EJ", 8, key - 10, "   "),
            )
        a(7, (97, "MI", 4, 16, ""), (97, "EI", 8, 4), (101, "BS", 5, -50))
        a(
            8,
            (97, "MI", 8, 5, " "),
            (98, "MI", 9, 5),
            (99, "MI", 5, 5),
            (100, "MI", 2, 3),
            (101, "MI", 5, 3),
            (102, "MI", 3, 1),
        )
        a(10, (98, "MS", 5, 10), (99, "MS", 5, -13))
        a(13, (372, "BJ", 8, 8), (373, "BJ", 10, 19))
        a(14, (373, "BJ", 10, 19))


def _meters(r, case):
    a = r.add
    if case == 1:
        # Successive removals, multiple unclaimed adjustments, survey reset.
        a(
            1,
            (0, "SH", 7, 50),
            (0, "AH", 3, 11),
            (0, "SM", 4, 7),
            (0, "AH", 5, -12, "HOLD "),
            (0, "AM", 2, 30, "HOLD"),
            (0, "RM", 3, 2),
            (0, "RF", 14, -5),
            (0, "RH", 50, 23),
            (1, "SH", 12, 31),
            (1, "AF", 8, 41),
            (4, "RM", 6, 8),
            (30, "RH", 13, -31),
            (30, "AH", 13, 31),
            (31, "SH", 11, 99),
        )
        a(
            2,
            (0, "AM", 31, 16),
            (0, "AM", 6, -6),
            (0, "RH", 8, 7),
            (1, "RM", 2, 7),
            (2, "SM", 4, -7, "HOLD"),
            (4, "AM", 11, -9),
        )
        # Prior-week adjustment totals of 35. Compare 9, 10 and 11 minutes.
        for key, depot, duration in [(3, "H", 10), (4, "M", 11), (5, "F", 9)]:
            a(
                key,
                (35, "A" + depot, 8, -20),
                (37, "A" + depot, 10, -5),
                (37, "A" + depot, 5, 25),
                (41, "A" + depot, 12, 20),
                (42, "A" + depot, duration, -5, "HOLD"),
            )
        # Exactly 80% and just below it, with meters netting zero or negative.
        for i, c in enumerate((80, 10, 10, 0, -50), 11):
            a(i, (100, "SH", 8, c), (100, "SM", 8, c - 1 if i == 11 else c))
        # An eligible prior calendar quarter and near misses.
        a(
            6,
            (6, "SF", 14, 33),
            (7, "AM", 12, -33, "HOLD"),
            (8, "AH", 17, -33),
            (14, "AH", 0, -33),
            (20, "AM", 9, -33),
            (21, "AM", 13, -33),
            (97, "SF", 10, 16),
            (98, "AF", 4, 6, "HOLD"),
        )
        a(7, (5, "RH", 17, -3), (6, "SM", 6, 14), (7, "AF", 28, 8, "HOLD"))
        a(
            8,
            (6, "SF", 3, -15),
            (7, "RF", 3, -2),
            (7, "SF", 8, 17),
            (10, "AF", 21, -19),
            (11, "AF", 9, -6),
            (12, "SF", 5, 29),
            (13, "AF", 2, -4),
            (14, "AM", 12, 4),
            (99, "AM", 8, -3),
        )
        # Lower median, repeated maximum, HOLD-only depot-day, shared rank.
        for i, minutes in enumerate((1, 3, 8, 8), 21):
            a(i, (188, "SH", minutes, 5), (188, "RM", 4 + i % 2, -1, "HOLD"))
        a(25, (188, "AF", 2, 17, "HOLD"), (188, "SH", 13, 5, "HOLD"))
        a(26, (189, "AF", 60, 9), (190, "SM", 5, 4, "HOLD"))
        a(27, (189, "AF", 60, -8), (190, "RH", 9, 12, "HOLD"))
        a(28, (189, "AF", 59, -8), (190, "RM", 20, -3, "HOLD"))
    elif case == 2:
        # Exact half rounding in the duration share and in the spread of rates.
        a(1, (6, "SH", 0, -4), (7, "AM", 1, 0, "HOLD"), (7, "AM", 7, 0), (8, "RH", 8, 1))
        a(2, (6, "SH", 0, 0, None), (6, "AH", 0, -2), (7, "RH", 0, -1), (7, "SH", 0, 3, "HOLD\n"))
        a(3, (6, "SM", 0, 0), (7, "RM", 0, -6, "HOLD"))
    else:
        # Active months with gaps. At Flint, two months tie for second place.
        for key, day, cents in [(1, 0, 20), (2, 7, 30), (3, 38, 20), (4, 98, 5)]:
            a(key, (day, "SF", 5, cents + 5), (day + 1, "AF", 15, -5))
        a(5, (38, "SF", 8, 2), (38, "RF", 9, -2))
        a(6, (98, "AF", 6, -8), (99, "AF", 1, -8), (102, "AF", 11, 16))
        a(7, (98, "RF", 6, 1), (99, "RF", 8, -9))
        # Two long gaps separated by short ones, and same-day switchbacks.
        a(
            10,
            (1, "SH", 13, 8),
            (1, "AM", 5, -7),
            (1, "AH", 3, 77),
            (2, "AH", 8, -8, "HOLD"),
            (15, "AH", 8, -8),
            (31, "RH", 9, 8),
            (32, "AH", 13, -85),
            (34, "RM", 13, 42),
        )
        a(11, (1, "SM", 13, -8), (1, "AH", 5, 3), (2, "AM", 2, 0), (2, "RM", 8, 8), (2, "RH", 1, 8))
        a(
            12,
            (6, "SH", 2, 10),
            (7, "AH", 6, 10),
            (7, "AM", 2, 11),
            (8, "RH", 5, -10),
            (9, "RH", 6, -10),
            (21, "RM", 23, -10),
        )
        a(13, (6, "SM", 7, 12), (7, "AM", 6, -4), (8, "RH", 2, -8))
        a(
            14,
            (66, "SH", 5, 9, "HOLD\n"),
            (66, "AM", 6, 9, "HOLD"),
            (66, "SH", 7, 2),
            (66, "AH", 6, -4),
            (67, "RM", 25, -9),
        )
        for i, start in enumerate((180, 191, 201)):
            for offset in range(5):
                a(31 + i, (start + offset, "SM", 12 if i else 5, 7))
            a(38 + i, (start + 3, "RM", 2, -4, "HOLD"))
        a(31, (185, "RM", 32, 9, "HOLD"))
        a(
            40,
            (372, "SH", 2, 15),
            (373, "AM", 10, 8, "HOLD"),
            (374, "AH", 10, -8),
            (375, "SH", 4, -15),
            (376, "RM", 3, 10),
        )


def _agreements(r, case):
    p, a = r.parent, r.add
    if case == 1:
        for i, deposit in enumerate((12, 12, 21, 12, 12, 0, -6), 1):
            p(i, 7, deposit, "R")
        for i, deposit in enumerate((0, -5, -5, -9), 8):
            p(i, 38, deposit, "I")
        p(12, 67, 45, "M")
        p(13, 69, 13, "M")
        p(14, 70, 0, "M")
        # Same-day returns, zero-tool events, and a crossing after equality.
        a(
            1,
            (6, "CG", 9, 8),
            (7, "CF", 0, 4),
            (7, "RE", 1, -8),
            (8, "CG", 5, 8, None),
            (8, "RE", 4, -2, ""),
            (9, "RC", 0, -3),
            (10, "EE", 1, 8, " "),
            (10, "RF", 4, -8),
            (10, "RE", 2, 3),
            (11, "EG", 4, 5),
            (12, "RF", 2, -1),
        )
        a(
            2,
            (7, "CE", 5, 12),
            (7, "CF", 5, 6),
            (8, "RC", 2, 4),
            (8, "WE", 1, 8),
            (9, "RE", 1, 3),
            (11, "RG", 3, 5, None),
        )
        a(3, (7, "CF", 4, 20, None), (8, "EF", 3, 1, ""), (9, "RF", 1, 2), (10, "CG", 9, 7), (11, "RG", 0, 4))
        a(
            4,
            (7, "CG", 7, -21, "\t"),
            (8, "CE", 0, 2),
            (10, "RE", 2, -5),
            (13, "WE", 3, -14),
            (13, "RE", 3, 0),
            (16, "EE", 5, -8, None),
        )
        a(
            5,
            (7, "CC", 5, -20),
            (8, "RC", 3, 2),
            (8, "EC", 0, 0),
            (9, "RC", 3, -8),
            (9, "WC", 1, 6),
            (10, "RE", 4, -3),
        )
        a(6, (7, "RE", 0, 1), (7, "CC", 8, 3), (10, "RE", 4, 16, None))
        a(7, (7, "EF", 8, -4), (7, "WF", 7, 8), (10, "RG", 24, 4))
        # Tied winning branches, gaps to the next active date, negative deposits.
        a(8, (38, "CG", 7, -9), (38, "CC", 7, 9), (42, "RG", 9, -5), (42, "RC", 2, 8), (46, "WC", 3, -21))
        a(
            9,
            (38, "CE", 0, -11),
            (40, "EG", 1, -1),
            (44, "CE", 9, 8),
            (46, "RE", 1, -7, None),
            (51, "RE", 5, -2),
        )
        a(10, (37, "CF", 3, 4), (38, "CF", 1, 5), (42, "RC", 6, 8), (46, "WF", 5, -8), (47, "RG", 8, 3))
        a(
            12,
            (67, "CG", 6, 31),
            (72, "RG", 6, 17),
            (73, "CE", 2, 8),
            (74, "RE", 3, 3, None),
            (75, "RC", 1, 2),
            (80, "WC", 1, -5),
        )
        a(13, (71, "CE", 1, 45), (72, "WF", 1, 5), (73, "RF", 6, 9), (73, "RE", 3, 14), (77, "RE", 1, -31))
    elif case == 2:
        for i, deposit in enumerate((5, 5, 10, 0), 1):
            p(i, 66, deposit, "I")
        p(5, 67, -1, "M")
        a(1, (66, "CG", 1, -2, ""), (67, "RE", 0, -4, None), (73, "RE", 1, -6, " "))
        a(2, (66, "CG", 31, -8, None), (73, "RG", 0, 0, "\t"))
        a(3, (66, "EE", 0, -3), (67, "RE", 0, -7, None))
    else:
        for key, day, cents, zone in (
            (1, 4, 30, "M"),
            (2, 6, 5, "M"),
            (3, 6, 5, "M"),
            (4, 7, 11, "R"),
            (5, 7, 0, "R"),
            (6, 10, 0, "R"),
            (7, 38, -7, "R"),
            (8, 65, -12, "I"),
            (9, 66, -12, "I"),
            (10, 66, -25, "I"),
            (11, 67, 11, "I"),
            (12, 98, 80, "I"),
            (13, 372, 15, "M"),
            (14, 372, 9, "M"),
            (15, 373, 12, "M"),
        ):
            p(key, day, cents, zone)
        a(
            1,
            (3, "CE", 4, 15),
            (4, "CF", 4, 15),
            (6, "RG", 1, 2, None),
            (6, "WG", 2, -7),
            (8, "RG", 2, 3),
            (9, "RE", 1, 12),
        )
        a(2, (6, "CC", 6, -8), (6, "CF", 6, 0, None), (7, "RC", 3, -1), (8, "RF", 8, -5))
        a(
            4,
            (6, "CG", 4, -1),
            (7, "CE", 6, 7),
            (7, "CC", 6, 5),
            (7, "EF", 1, 2),
            (8, "RE", 1, 1),
            (9, "RC", 1, 7),
            (10, "EC", 3, 4),
            (11, "RC", 6, 0),
            (11, "WC", 3, 9),
        )
        a(
            5,
            (7, "CG", 3, -7),
            (7, "CF", 3, 1),
            (8, "RE", 0, -8),
            (10, "EG", 3, 4),
            (10, "WF", 0, 2),
            (12, "RG", 2, 5),
        )
        a(6, (10, "CC", 3, -8), (14, "RC", 3, 4), (14, "RC", 2, 8))
        a(7, (38, "CF", 1, -7), (38, "EG", 4, 2), (43, "RE", 2, 8), (48, "RC", 4, 21), (48, "WG", 2, -4))
        a(8, (65, "CF", 6, -11, None), (66, "CC", 8, -1, "\n"), (67, "RC", 4, 1), (68, "RG", 8, -3))
        a(
            9,
            (65, "EG", 0, -22),
            (66, "CG", 3, -4),
            (70, "CG", 2, 8),
            (71, "RG", 3, -2),
            (72, "RG", 0, -1),
            (73, "RE", 7, 9),
        )
        a(11, (67, "CG", 4, 0), (68, "CG", 3, -7), (73, "RG", 8, -1))
        a(
            12,
            (98, "CE", 4, 10),
            (99, "RE", 4, 1),
            (100, "WE", 6, -3),
            (101, "RE", 4, 30),
            (102, "RF", 6, 11),
            (103, "WF", 6, 4),
        )
        a(14, (372, "CG", 6, 9), (373, "CF", 2, 1), (374, "RE", 9, -5))
        a(15, (373, "CG", 7, 10), (374, "RG", 6, 4), (375, "WG", 1, 2))


def _dense(r):
    d, rng = r.domain, r.rng
    choose = rng.choice
    areas = "".join(x for x in _AREAS[d] if x != "*")
    states = _STATES[d]
    cents = (-144, -91, -50, -33, -15, -12, -9, -1, 0, 0, 3, 5, 9, 12, 15, 33, 50, 91, 144)
    quantities = (0, 0, 1, 2, 2, 3, 3, 5, 6, 8, 11, 13, 17, 22, 27, 38)
    notes = _NOTES + (None, None, "HOLD", "HOLD", "", "ok", "ok", "ok")
    has_parents = d in _ZONES
    zones = "".join(x for x in _ZONES.get(d, {}) if x != "*")
    for key in range(1, 98 if has_parents else 76):
        base = choose((0, 4, 6, 7, 7, 28, 37, 38, 65, 66, 94, 97, 98, 188, 371, 373))
        if has_parents:
            r.parent(key, base, choose(cents), choose(zones))
            if key % 6 == 0:
                continue
        # Narrow footprints for some entities, frequent location changes for others.
        home, away = rng.sample(areas, 2)
        locations = (home, home, away) if key % 3 else areas
        if key % 11 == 0:
            locations = home
        total = 8 if has_parents else 10
        offsets = rng.sample(
            (-7, -2, -1, 0, 0, 1, 2, 3, 6, 7, 8, 13, 14, 15, 21, 27, 28, 30, 31, 90, 92), total
        )
        if key % 4 == 1:
            offsets[:6] = [-1, 0, 0, 1, 2, 3]
        elif key % 4 == 2:
            offsets[:6] = [0, 0, 7, 13, 14, 27]
        for j, offset in enumerate(offsets):
            kind = choose(states)
            place = choose(locations)
            amount = choose(quantities)
            if d == 35 and rng.randrange(5) == 0:
                amount *= 8
            if key % 5 == 1 and j < 6:
                kind = {34: "ICLRLC", 35: "PMEMEE", 36: "SAARAR", 37: "CCERER"}[d][j]
                place = home if j in (0, 1, 2, 4, 5) else away
            if rng.randrange(30) == 0:
                place = "*"
            r.add(key, (base + offset, kind + place, amount, choose(cents), choose(notes)))


def population(d: int, k: int) -> tuple[list[tuple], list[tuple]]:
    """Return raw parent and detail rows in release schema order."""
    if d not in _AREAS or k not in range(5):
        raise ValueError((d, k))
    rows = _Rows(d, k)
    if k == 0:
        if d in _ZONES:
            rows.parent(1, 7, -50, "C" if d == 35 else "M")
            rows.parent(2, 7, 0, "C" if d == 35 else "M")
            rows.parent(3, 8, 20, "C" if d == 35 else "M")
            rows.parent(4, 66, 5, "L" if d == 35 else "I")
    elif k == 4:
        _dense(rows)
    else:
        {34: _parcels, 35: _productions, 36: _meters, 37: _agreements}[d](rows, k)
    if d in _ZONES:
        # A visible parent with raw activity only at an excluded detail location.
        rows.parent(849, 280, 3, "L" if d == 35 else "I")
    rows.hidden()
    rows.rng.shuffle(rows.parents)
    rows.rng.shuffle(rows.details)
    return rows.parents, rows.details
