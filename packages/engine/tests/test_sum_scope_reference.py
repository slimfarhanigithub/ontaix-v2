"""Hand-calculated cases for the five scoped sum references."""

import unittest

from trial.sum_scope_reference import answers

DAY = "2024-02-28"
NEXT = "2024-02-29"
LAST = "2024-03-01"
BIG = 2**63 - 1
LOW = -(2**63)


def event(i, parcel, day, kind, pieces, amount, hub="Oriole"):
    return (i, parcel, day, kind, pieces, amount, None, hub, False)


def show(i, production, day, venue, receipts):
    return (i, production, day, "E", 10, receipts, None, venue, True)


def job(i, meter, day, work, charge, note=None, depot="Moss"):
    return (i, meter, day, work, 5, charge, note, depot, note == "HOLD")


def move(i, agreement, branch, code, tools):
    return (i, agreement, DAY, code, tools, 99, None, branch, True)


class SumScopeReferenceTests(unittest.TestCase):
    def test_empty_activity(self):
        self.assertEqual(answers(34, [], []), {0: 0, 11: 0})
        self.assertEqual(answers(35, [(1, LAST, BIG, "City")], []), {17: 0})
        self.assertEqual(answers(36, [], []), {0: 0})
        self.assertEqual(answers(37, [(1, DAY, LOW, "Main")], []), {8: 0})

    def test_parcel_choose_before_checking_sign(self):
        events = [
            event(11, 1, DAY, "R", 500, -9),
            event(1, 1, DAY, "R", 400, 0),
            event(5, 1, DAY, "I", 3, 0),
            event(9, 1, DAY, "L", 4, 0),  # blocks the later return
            event(2, 2, NEXT, "R", 7, 6, "Hazel"),
            event(10, 2, DAY, "I", 0, 0),
            event(13, 2, DAY, "C", 300, 0),
            event(14, 2, DAY, "I", 2, 0),
            event(16, 3, DAY, "L", 8, -1, "Beacon"),
            event(15, 3, DAY, "I", 0, 0),
            event(17, 3, DAY, "I", 0, 0),
            event(18, 3, DAY, "R", 600, 0),
            event(21, 4, NEXT, "L", 12, -9),  # no inspection
            event(22, 5, DAY, "I", 0, 0),  # no successor
        ]
        self.assertEqual(answers(34, [], events), {0: 15, 11: 0})

    def test_parcel_declines_use_net_amounts_on_endpoint_dates(self):
        events = [
            event(1, 1, LAST, "L", 4, -12),
            event(2, 1, NEXT, "L", 1, -999),
            event(3, 1, DAY, "C", 2, 6),
            event(4, 1, LAST, "C", 2, 5, "River Gate"),
            event(5, 1, DAY, "R", 1, -8, "Beacon"),
            event(6, 2, DAY, "L", 0, 7),
            event(7, 2, NEXT, "C", 1, -3),
            event(8, 3, DAY, "R", 0, -99),
            event(9, 3, LAST, "L", 1, 99),
            event(10, 4, DAY, "C", 1, 5),
            event(11, 4, LAST, "C", 1, 5),
        ]
        # Declines of -2 to -7 and 7 to -3 contribute 5 and 10.
        self.assertEqual(answers(34, [], events), {0: 0, 11: 15})

    def test_performance_prefix_is_three_rows_and_stays_fixed(self):
        parents = [(1, LAST, -5, "Forest"), (2, DAY, 6, "City")]
        shows = [
            show(20, 1, DAY, "Iris", 100),
            show(2, 1, NEXT, "Jade", 15),
            show(1, 1, NEXT, "Iris", 200),
            show(30, 1, DAY, "Iris", 300),
            show(3, 1, NEXT, "Jade", -4),
            show(4, 1, NEXT, "Iris", 400),
            show(5, 2, DAY, "Jade", 9),
            show(6, 2, DAY, "Silver Hall", 9),
            show(7, 2, DAY, "Jade", 9),
            show(8, 2, DAY, "Iris", -22),
        ]
        self.assertEqual(answers(35, parents, shows), {17: -11})

    def test_meter_cycles_reset_at_survey_and_end_at_removal(self):
        jobs = [
            job(13, 1, DAY, "R", 20, "HOLD", "Flint"),
            job(12, 1, DAY, "A", -9, "HOLD\n", "Heather"),
            job(11, 1, DAY, "A", 500, "HOLD"),
            job(10, 1, DAY, "S", 500, "HOLD"),
            job(9, 1, DAY, "A", 300),
            job(8, 1, DAY, "S", 300),
            job(7, 1, DAY, "A", 200),
            job(14, 1, DAY, "A", 600),
            job(15, 1, DAY, "R", 700),
            job(16, 1, DAY, "S", 0),
            job(1, 1, NEXT, "A", 2),
            job(2, 1, NEXT, "R", 900),
            job(3, 1, LAST, "S", 0),
            job(4, 1, LAST, "A", 800),  # never closed
            job(5, 2, LAST, "R", 0),
            job(17, 3, DAY, "S", 0),
            job(18, 3, DAY, "A", 3),
            job(19, 3, DAY, "R", 0),
        ]
        self.assertEqual(answers(36, [], jobs), {0: -4})

    def test_tool_balances_must_straddle_zero_within_one_agreement(self):
        parents = [(n, NEXT, 0, "Rural") for n in range(1, 6)]
        movements = [
            move(1, 1, "Elm", "C", 19),
            move(2, 1, "Elm", "R", 10),
            move(3, 1, "Fir", "W", 6),
            move(4, 1, "Fir", "E", 100),
            move(5, 1, "Coral", "R", 2),
            move(6, 1, "Granite", "C", 3),
            move(7, 2, "Elm", "C", 100),
            move(8, 3, "Fir", "W", 100),
            move(9, 4, "Coral", "R", 8),
            move(10, 4, "Granite", "C", 4),
        ]
        self.assertEqual(answers(37, parents, movements), {8: 27})

    def test_exact_beyond_signed_bigint(self):
        events = [
            event(LOW, 1, DAY, "I", 0, BIG),
            event(1, 1, DAY, "R", BIG, BIG),
            event(2, 1, NEXT, "L", 0, LOW),
            event(3, 2, DAY, "I", 0, 0),
            event(BIG, 2, DAY, "L", BIG, -1),
        ]
        self.assertEqual(answers(34, [], events), {0: 2 * BIG, 11: 2 * BIG - LOW})
        shows = [show(i, 1, DAY, "Iris" if i < 4 else "Jade", BIG) for i in range(1, 6)]
        self.assertEqual(answers(35, [(1, DAY, 0, "Lake")], shows), {17: 2 * BIG})
        jobs = [job(i, 1, DAY, work, LOW) for i, work in enumerate("SAAR")]
        self.assertEqual(answers(36, [], jobs), {0: 2 * LOW})
        moves = [move(1, 1, "Elm", "C", BIG), move(2, 1, "Fir", "R", BIG)]
        self.assertEqual(answers(37, [(1, DAY, 0, "Main")], moves), {8: 2 * BIG})


if __name__ == "__main__":
    unittest.main()
