"""Small, independent examples for the numerical questions."""

import unittest
from datetime import date, timedelta
from functools import partial
from itertools import count

from trial.paired_python import answer

_ids = count(1)


def day(offset):
    if isinstance(offset, str):
        return offset
    return (date(2023, 12, 30) + timedelta(days=offset)).isoformat()


def event(
    entity,
    status,
    quantity=1,
    cents=0,
    area="Flax",
    when: int | str = 0,
    *,
    note: str | None = "ok",
    flag=False,
):
    return next(_ids), entity, day(when), status, quantity, cents, note, area, flag


def order(oid, requested=0, authorised=0, region="Basin"):
    return oid, day(requested), authorised, region


operation = partial(event, area="Spindle")
check = partial(event, area="Prairie")


class NumericalQuestions(unittest.TestCase):
    def test_empty(self):
        for domain in (51, 52, 53):
            for index in range(4):
                with self.subTest(domain=domain, index=index):
                    visible = ([], []) if domain == 52 else ([],)
                    self.assertEqual(answer(domain, index, visible), 0)

    def test_unknown(self):
        for domain, index in [(50, 0), (54, 2), (51, -1), (52, 4), (53, 4)]:
            with self.subTest(domain=domain, index=index), self.assertRaises(ValueError):
                answer(domain, index, ([], []) if domain == 52 else ([],))

    def test_scouring_exact_rates(self):
        n = 10**17
        rows = [
            event(1, "S", 2, 4),
            event(1, "S", 2, 4),
            event(2, "S", n, 5 * n - 1, "Madder"),
            event(3, "S", n, 2 * n - 1),
            event(4, "S", 5, 25),
            event(5, "S", 0, 0),
            event(6, "S", -3, -9),
            event(7, "B", 3, 9),
            event(8, "S", 3, 9, "Lichen"),
        ]
        self.assertEqual(answer(51, 0, (rows,)), n + 4)

    def test_hold_shares_compare_exactly_and_ignore_nonpositive_lengths(self):
        n = 10**17
        rows = [
            event(1, "T", n + 1, note="check\nHOLD", flag=True),
            event(1, "B", n),
            event(2, "S", 0, note="HOLD", flag=True),
            event(2, "T", 10, area="Madder", note="HOLD", flag=True),
            event(3, "B", 10, area="Madder"),
            event(3, "X", -1, area="Madder"),
            event(4, "X", -1, area="Amber", note="HOLD", flag=True),
            event(5, "R", 4, area="Lichen", note="HOLD", flag=True),
            event(6, "R", 3, area="Lichen"),
            event(6, "B", 3, area="Lichen"),
        ]
        self.assertEqual(answer(51, 1, (rows,)), 2)

    def test_first_fixing_relative_to_first_tint(self):
        rows = [
            event(1, "X", when=1),
            event(1, "T"),
            event(2, "T", when=3),
            event(2, "X", area="Amber", when=3),
            event(2, "T"),
            event(3, "T"),
            event(3, "X", when=2),
            event(3, "X", when=-1),
            event(4, "T"),
            event(4, "X", when=4),
            event(5, "T"),
            event(5, "X"),
            event(6, "T"),
            event(7, "X"),
        ]
        self.assertEqual(answer(51, 2, (rows,)), 2)

    def test_distinct_daily_levels_and_cost_of_all_processes(self):
        rows = [
            event(1, "T", 4, 10),
            event(2, "T", 6, 20),
            event(3, "R", 1, -3),
            event(1, "T", 10, 5, when=1),
            event(1, "T", 9, 6, when=2),
            event(2, "T", 9, 7, when=3),
            event(4, "T", 8, 999, when=4),
            event(1, "B", 1, 999, when=5),
            event(5, "R", 1, 999, "Madder"),
            event(6, "T", -3, 8, "Madder", 4),
            event(7, "X", 1, 999, "Amber"),
        ]
        self.assertEqual(answer(51, 3, (rows,)), 10 + 20 - 3 + 5 + 6 + 7 + 8)

    def test_undocumented_charges_include_credits(self):
        rows = [
            event(1, "P", 30, 80, "Spindle", note=None, flag=True),
            event(1, "C", 119, -15, "Pulley", note=" \t", flag=True),
            event(1, "C", 29, 100, "Spindle", note="", flag=True),
            event(1, "Q", 120, 100, "Pulley", note="", flag=True),
            event(1, "K", 50, 100, "Piston", note=None, flag=True),
            event(1, "A", 30, 100, "Pulley", note="\n"),
        ]
        self.assertEqual(answer(52, 0, ([order(1)], rows)), 65)

    def test_paused_and_cancelled_minutes(self):
        parents = [order(i) for i in range(1, 7)]
        rows = [
            operation(1, "P", 3),
            operation(1, "K", 4),
            operation(1, "C", 6),
            operation(2, "P", 5),
            operation(2, "C", 3),
            operation(2, "C", 2),
            operation(2, "Q", 10),
            operation(3, "C", -1),
            operation(4, "P", 9),
            operation(5, "C", 0),
            operation(5, "K", 1),
            operation(6, "P", 1),
            operation(6, "C", 0),
        ]
        self.assertEqual(answer(52, 1, (parents, rows)), 3)

    def test_calendar_month_after_request(self):
        parents = [order(i) for i in range(1, 6)] + [order(6, 32), order(7)]
        rows = [
            operation(1, "C", when=2),
            operation(2, "C", when=33),
            operation(2, "C", when=32),
            operation(3, "C", when=2),
            operation(3, "C", when=1),
            operation(4, "C", when=33),
            operation(5, "C", when=368),
            operation(6, "Q", when=32),
            operation(6, "C", when=33),
            operation(7, "A", when=2),
        ]
        self.assertEqual(answer(52, 2, (parents, rows)), 3)

    def test_region_ranking_tiebreak_and_signed_budgets(self):
        parents = [
            order(4),
            order(1, authorised=50),
            order(3),
            order(2, authorised=100),
            order(5, authorised=-8, region="Heath"),
            order(6, region="Heath"),
        ]
        rows = [
            operation(1, "P", 6, 80),
            operation(1, "Q", 5, -10),
            operation(2, "A", 10, 70),
            operation(3, "C", 9, 15),
            operation(4, "C", 9, 999),
            operation(6, "K", 1, 7),
        ]
        self.assertEqual(answer(52, 3, (parents, rows)), 20 + 15 + 8 + 7)
        self.assertEqual(answer(52, 3, ([order(1, authorised=90)], rows[:2])), 0)

    def test_ridge_pass_adjustments_count_each_check(self):
        rows = [event(1, "V", cents=c, area="Ridge") for c in (-100, 99, 100, 100, 499, 500)] + [
            event(1, "D", cents=200, area="Ridge"),
            event(2, "V", cents=200, area="Dune"),
        ]
        self.assertEqual(answer(53, 0, (rows,)), 3)

    def test_fewer_leaks_but_more_readings(self):
        rows = [
            check(1, "W", 6, area="Dune"),
            check(1, "E", 2, area="Marsh"),
            check(1, "E", 3, area="Ridge"),
            check(1, "L", 70),
            check(2, "W", 6),
            check(2, "E", 5),
            check(3, "W", 6),
            check(3, "E", 3),
            check(3, "E", 3),
            check(4, "E", -3),
            check(5, "W", 10),
        ]
        self.assertEqual(answer(53, 1, (rows,)), 1)

    def test_prairie_month_ends_and_missing_periods(self):
        rows = [
            check(1, "E", 4, when="2023-02-22"),
            check(1, "L", 7, when="2024-02-07"),
            check(2, "V", 99, when="2024-02-22"),
            check(1, "W", 4, when="2024-02-23"),
            check(3, "D", 3, when="2024-02-29"),
            check(2, "V", 99, when="2024-04-08"),
            check(2, "E", 1, when="2024-04-24"),
            check(1, "V", 88, area="Marsh", when="2024-04-01"),
            check(1, "D", -2, when="2024-06-01"),
            check(3, "V", 50, when="2024-12-24"),
            check(4, "W", 2, when="2025-02-28"),
        ]
        self.assertEqual(answer(53, 2, (rows,)), 4)

    def test_failed_checks_rank_by_station_with_third_place_ties(self):
        rows = [
            event(1, "E", 6, 35, "Ridge"),
            event(1, "W", 4, -10, "Ridge"),
            event(2, "D", 10, 3, "Ridge"),
            event(3, "L", 9, 4, "Ridge"),
            event(4, "W", 9, 5, "Ridge"),
            event(5, "E", 8, 999, "Ridge"),
            event(5, "V", 99, 999, "Ridge"),
            event(1, "V", 1, 999, "Ridge"),
            event(5, "E", 0, -6, "Dune"),
            event(6, "V", 7, 999, "Prairie"),
        ]
        self.assertEqual(answer(53, 3, (rows,)), 35 - 10 + 3 + 4 + 5 - 6)
