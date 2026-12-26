"""Small hand-computed cases for the twelve numeric questions."""

import unittest
from functools import partial

from trial.paired_sqlite import answer


def event(key, entity, status, qty=0, cents=0, *, area, day="2024-02-01", note=None, flag=False):
    return key, entity, day, status, qty, cents, note, area, flag


dye = partial(event, area="Flax")
operation = partial(event, area="Pulley", note="ok")
check = partial(event, area="Ridge")


def order(key, budget=0, region="Basin", day="2024-01-31"):
    return key, day, budget, region


class ReferenceTests(unittest.TestCase):
    def test_empty_inputs(self):
        for domain in (51, 52, 53):
            for index in range(4):
                with self.subTest(domain=domain, index=index):
                    result = answer(domain, index, ([], []) if domain == 52 else ([],))
                    self.assertIs(type(result), int)
                    self.assertEqual(result, 0)

    def test_unknown_tasks(self):
        for task in ((50, 0), (54, 2), (51, -1), (51, 4), (52, 4), (53, 4)):
            with self.subTest(task=task), self.assertRaises(ValueError):
                answer(*task, ())

    def test_exact_rates_and_repeat_passes(self):
        rows = [
            dye(1, 1, "S", 6, 12),
            dye(2, 1, "S", 6, 29, area="Madder"),
            dye(3, 1, "S", 6, 30),
            dye(4, 1, "S", 6, 11),
            dye(5, 2, "S", 0, 0),
            dye(6, 2, "S", -3, -9),
            dye(7, 3, "S", 5, 15, area="Amber"),
            dye(8, 3, "B", 5, 15),
            dye(9, 4, "S", 10**18, 5 * 10**18 - 1),
        ]
        self.assertEqual(answer(51, 0, (rows,)), 12 + 10**18)

    def test_hold_metres_share_compared_to_count_share(self):
        huge = 2_400_000_000_000_000_000
        rows = [
            dye(1, 1, "B", 6, note="line\nHOLD", flag=True),
            dye(2, 1, "R", 4),
            dye(3, 1, "T", 0, note="HOLD", flag=True),
            dye(4, 2, "R", 10, area="Amber", note="HOLD", flag=True),
            dye(5, 2, "B", 10, area="Amber", note="HOLD "),
            dye(6, 2, "B", -5, area="Lichen"),
            dye(7, 3, "R", huge, area="Madder", note="HOLD", flag=True),
            dye(8, 3, "R", huge + 1, area="Madder", note="HOLD", flag=True),
            dye(9, 3, "R", huge, area="Madder"),
        ]
        self.assertEqual(answer(51, 1, (rows,)), 2)

    def test_first_fixing_relative_to_first_tint(self):
        rows = [
            dye(1, 1, "X", day="2024-03-01"),
            dye(2, 1, "T", day="2024-02-29"),
            dye(3, 2, "T", day="2023-12-30"),
            dye(4, 2, "X", day="2024-01-02", area="Lichen"),
            dye(5, 3, "X", day="2024-02-02"),
            dye(6, 3, "T"),
            dye(7, 3, "X"),
            dye(8, 4, "T", day="2024-02-04"),
            dye(9, 4, "T"),
            dye(10, 4, "X", day="2024-02-05"),
            dye(11, 5, "T"),
            dye(12, 6, "X"),
        ]
        self.assertEqual(answer(51, 2, (rows,)), 2)

    def test_tied_daily_levels_and_other_process_costs(self):
        rows = [
            dye(1, 1, "T", 6, 2),
            dye(2, 1, "T", 4, 3),
            dye(3, 2, "X", 0, -7),
            dye(4, 1, "T", 10, 11, day="2024-02-02"),
            dye(5, 1, "T", 9, 13, day="2024-02-03"),
            dye(6, 2, "T", 9, 17, day="2024-02-04"),
            dye(7, 2, "T", 8, 100, day="2024-02-05"),
            dye(8, 2, "T", -1, 19, area="Amber"),
            dye(9, 2, "B", 100, 200, day="2024-02-02", area="Amber"),
            dye(10, 2, "X", 3, 300, area="Lichen"),
        ]
        self.assertEqual(answer(51, 3, (rows,)), 2 + 3 - 7 + 11 + 13 + 17 + 19)

    def test_undocumented_net_charge_and_bounds(self):
        rows = [
            operation(1, 1, "Q", 30, 11, note=None, flag=True),
            operation(2, 1, "K", 119, -19, area="Spindle", note=" \t", flag=True),
            operation(3, 1, "P", 29, 100, note="", flag=True),
            operation(4, 1, "A", 120, 100, note="", flag=True),
            operation(5, 1, "C", 60, 100, area="Piston", note="", flag=True),
            operation(6, 1, "C", 60, 100, note="\n"),
        ]
        self.assertEqual(answer(52, 0, ([order(1)], rows)), -8)

    def test_paused_and_cancelled_minutes(self):
        rows = [
            operation(1, 1, "P", 5),
            operation(2, 1, "K", 5),
            operation(3, 1, "C", 9),
            operation(4, 2, "K", 6),
            operation(5, 2, "C", 5),
            operation(6, 3, "P", 8),
            operation(7, 3, "C", 4),
            operation(8, 3, "C", 4),
            operation(9, 3, "Q", 55),
            operation(10, 4, "P", 2),
        ]
        self.assertEqual(answer(52, 1, ([order(k) for k in range(1, 5)], rows)), 2)

    def test_first_completion_next_calendar_month(self):
        parents = [order(1, day="2023-12-01"), order(2), order(3), order(4), order(5)]
        rows = [
            operation(1, 1, "C", day="2024-01-31"),
            operation(2, 2, "C", day="2024-02-29"),
            operation(3, 2, "Q", day="2024-01-31"),
            operation(4, 3, "C"),
            operation(5, 3, "C", day="2024-01-31"),
            operation(6, 4, "C", day="2024-03-01"),
        ]
        self.assertEqual(answer(52, 2, (parents, rows)), 2)

    def test_top_orders_ties_and_per_order_positive_overspend(self):
        parents = [
            order(4),
            order(3, -7),
            order(1, 10),
            order(2, 50),
            order(5, 20, "Heath"),
            order(6, -9, "Orchard"),
        ]
        rows = [
            operation(1, 1, "Q", 6, 18),
            operation(2, 1, "K", 6, -3),
            operation(3, 2, "C", 11, 10),
            operation(4, 4, "C", 0, 90),
            operation(5, 5, "A", 1, 24),
        ]
        self.assertEqual(answer(52, 3, (parents, rows)), 5 + 7 + 4 + 9)

    def test_passed_positive_adjustments(self):
        rows = [
            check(1, 1, "V", cents=100),
            check(2, 1, "V", cents=499),
            check(3, 1, "V", cents=500),
            check(4, 2, "V", cents=99),
            check(5, 2, "V", cents=-200),
            check(6, 2, "D", cents=120),
            check(7, 2, "V", cents=180, area="Dune"),
        ]
        self.assertEqual(answer(53, 0, (rows,)), 2)

    def test_fewer_leaks_but_more_readings(self):
        rows = [
            check(1, 1, "W", 6),
            check(2, 1, "E", 2),
            check(3, 1, "E", 3, area="Marsh"),
            check(4, 2, "W", 6),
            check(5, 2, "E", 5),
            check(6, 3, "W", 5),
            check(7, 3, "E", 3),
            check(8, 3, "E", 2),
            check(9, 4, "E", -2),
            check(10, 5, "W", 12),
        ]
        self.assertEqual(answer(53, 1, (rows,)), 1)

    def test_prairie_calendar_month_ends(self):
        prairie = partial(check, area="Prairie")
        rows = [
            prairie(1, 1, "E", 6, day="2023-02-07"),
            prairie(2, 1, "V", 7, day="2023-02-22"),
            prairie(3, 1, "E", 10, day="2024-02-07"),
            prairie(4, 2, "V", 20, day="2024-02-22"),
            prairie(5, 1, "E", 5, day="2024-02-23"),
            prairie(6, 2, "V", 12, day="2024-03-08"),
            prairie(7, 2, "L", 4, day="2024-03-25"),
            prairie(8, 1, "E", 5, day="2024-04-01"),
            prairie(9, 2, "D", 3, day="2024-04-24"),
            prairie(10, 1, "W", 2, day="2024-04-30"),
            check(11, 1, "V", 10, day="2024-04-30"),
            prairie(12, 1, "E", -3, day="2024-05-01"),
        ]
        self.assertEqual(answer(53, 2, (rows,)), 3)

    def test_failed_checks_rank_ties_and_network_scope(self):
        rows = [
            check(1, 1, "L", 5, 1),
            check(2, 1, "D", 5, -4),
            check(3, 2, "E", 10, 7),
            check(4, 3, "W", 9, 8),
            check(5, 4, "L", 9, 13),
            check(6, 5, "E", 8, 100),
            check(7, 5, "V", 100, 200),
            check(8, 1, "V", 7, 300),
            check(9, 5, "D", 1, -6, area="Marsh"),
            check(10, 6, "V", 3, 400, area="Marsh"),
        ]
        self.assertEqual(answer(53, 3, (rows,)), 1 - 4 + 7 + 8 + 13 - 6)
