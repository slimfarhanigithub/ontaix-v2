"""Synthetic, independent boundary cases for all numerical contrasts."""

import unittest

from trial.clause_sqlite import answer


def detail(
    entity, code, qty=0, cents=0, area="Amber", day="2024-01-01", flag=False, note: str | None = "recorded"
):
    return entity, day, code, qty, cents, note, area, flag


def evaluate(d, i, *rows, parents=None):
    details = [(n, *row) for n, row in enumerate(rows, start=1)]
    if d == 52:
        if parents is None:
            parents = [(k, "2024-01-01", 0, "Basin") for k in {r[0] for r in rows}]
        return answer(d, i, (parents, details))
    return answer(d, i, (details,))


class ClauseSQLiteTests(unittest.TestCase):
    def test_empty_and_unknown(self):
        for d in (51, 52, 53):
            for i in range(5):
                with self.subTest(d=d, i=i):
                    self.assertEqual(evaluate(d, i), 0)
        for d, i in ((50, 0), (52, -1), (51, 5), (53, 7)):
            with self.assertRaises(ValueError):
                answer(d, i, ())

    def test_bleach_exact_rates(self):
        self.assertEqual(
            evaluate(
                51,
                0,
                detail(1, "B", 3, 3),
                detail(1, "B", 3, 4),
                detail(1, "B", 3, 4),
                detail(2, "B", 7, 28, "Lichen"),
                detail(2, "B", 7, 29),
                detail(3, "B", 0, 0),
                detail(4, "B", -2, -5),
                detail(5, "T", 10, 20),
                detail(6, "B", 10, 20, "Flax"),
            ),
            13,
        )

    def test_held_share_positive_only(self):
        large = 3_000_000_000_000_000_000
        self.assertEqual(
            evaluate(
                51,
                1,
                detail(1, "R", large, flag=True, note="first\nHOLD"),
                detail(2, "S", large, flag=True, note="HOLD"),
                detail(3, "X", large + 1, note=" HOLD"),
                detail(4, "B", 0),
                detail(4, "S", -3),
                detail(5, "B", 2, area="Flax", flag=True, note="HOLD"),
                detail(6, "T", 2, area="Flax"),
                detail(7, "S", -1, area="Madder"),
            ),
            1,
        )

    def test_rinse_fix_extremes(self):
        self.assertEqual(
            evaluate(
                51,
                2,
                detail(1, "R", day="2024-02-28"),
                detail(1, "X", day="2024-03-01"),
                detail(2, "R"),
                detail(2, "X", day="2024-01-06"),
                detail(3, "R"),
                detail(3, "R", day="2024-01-04"),
                detail(3, "X", day="2024-01-05"),
                detail(4, "R"),
                detail(4, "X", day="2024-01-02"),
                detail(4, "X", day="2024-01-04"),
                detail(5, "X"),
            ),
            2,
        )

    def test_peak_bleach_house_day_costs(self):
        self.assertEqual(
            evaluate(
                51,
                3,
                detail(1, "B", 2, 1),
                detail(1, "B", 3, 2),
                detail(2, "S", 0, -6),
                detail(3, "B", 5, 10, day="2024-01-02"),
                detail(4, "B", 4, 100, day="2024-01-03"),
                detail(5, "T", 12, 1000, "Flax"),
                detail(6, "B", -1, 4, "Lichen"),
                detail(7, "T", 1, 500, "Lichen", "2024-01-02"),
            ),
            11,
        )

    def test_strict_opposite_comparisons(self):
        for d, i, left, right, area, other in (
            (51, 4, "S", "R", "Amber", "Flax"),
            (53, 1, "L", "D", "Dune", "Marsh"),
        ):
            with self.subTest(d=d):
                self.assertEqual(
                    evaluate(
                        d,
                        i,
                        detail(1, left, 5, area=area),
                        detail(1, right, 2, area=other),
                        detail(1, right, 2, area=area),
                        detail(2, left, 4, area=area),
                        detail(2, right, 2, area=area),
                        detail(2, right, 2, area=area),
                        detail(3, left, 5, area=area),
                        detail(3, right, 2, area=area),
                        detail(4, right, -1, area=area),
                    ),
                    1,
                )

    def test_undocumented_signed_charges(self):
        self.assertEqual(
            evaluate(
                52,
                0,
                detail(1, "A", 15, 50, "Piston", flag=True, note=""),
                detail(1, "Q", 16, -12, "Piston", flag=True, note=" \t"),
                detail(2, "C", 90, 5, "Pulley", flag=True, note=None),
                detail(3, "P", 91, 500, "Pulley", flag=True, note=None),
                detail(4, "K", 40, 1000, "Spindle", flag=True, note=""),
                detail(5, "P", 40, 50, "Piston", note="\n"),
            ),
            -7,
        )

    def test_cancelled_vs_combined(self):
        self.assertEqual(
            evaluate(
                52,
                1,
                detail(1, "Q", 3),
                detail(1, "A", 2),
                detail(1, "K", 5),
                detail(2, "A", 3),
                detail(2, "K", 4),
                detail(2, "C", 100),
                detail(3, "K", 100),
                detail(4, "Q", -2),
            ),
            1,
        )

    def test_last_completion_year_and_month(self):
        self.assertEqual(
            evaluate(
                52,
                2,
                detail(1, "C"),
                detail(1, "P", day="2025-01-01"),
                detail(2, "C"),
                detail(2, "C", day="2025-01-02"),
                detail(3, "C", day="2024-02-01"),
                detail(4, "Q"),
            ),
            1,
        )

    def test_overspend_per_parent(self):
        self.assertEqual(
            evaluate(
                52,
                3,
                detail(1, "A", 5, 500),
                detail(2, "K", 5, 1),
                detail(3, "C", 3, 18),
                detail(3, "C", 3, -2),
                parents=[
                    (1, "2024-01-01", 0, "Basin"),
                    (2, "2024-01-01", 12, "Basin"),
                    (3, "2024-01-01", 7, "Basin"),
                    (4, "2024-01-01", -2, "Heath"),
                ],
            ),
            11,
        )

    def test_month_windows_with_leap_day_and_missing_periods(self):
        for d, i, code, area, other, opening_end, closing_start in (
            (52, 4, "Q", "Spindle", "Pulley", "05", "25"),
            (53, 2, "D", "Marsh", "Ridge", "03", "27"),
        ):
            with self.subTest(d=d):
                self.assertEqual(
                    evaluate(
                        d,
                        i,
                        detail(1, code, 4, area=area, day="2024-02-" + opening_end),
                        detail(1, code, 6, area=area, day="2024-02-" + closing_start),
                        detail(1, code, 9, area=area, day="2024-02-06"),
                        detail(1, code, 1, area=area, day="2023-02-01"),
                        detail(2, code, 5, area=other, day="2023-02-27"),
                        detail(3, code, 3, area=area, day="2024-03-01"),
                        detail(3, code, 9, area=area, day="2024-03-26"),
                        detail(4, code, -2, area=area, day="2024-04-30"),
                        detail(5, code, 1, area=area, day="2020-02-01"),
                        detail(5, code, 2, area=area, day=f"2020-02-{int(closing_start) - 1}"),
                    ),
                    4,
                )

    def test_dune_drift_check_boundaries(self):
        self.assertEqual(
            evaluate(
                53,
                0,
                *(detail(1, "D", n, area="Dune") for n in (2, 3, 3, 39, 40)),
                detail(1, "W", 30, area="Dune"),
                detail(1, "D", 10, area="Ridge"),
            ),
            3,
        )

    def test_leaks_with_ties_at_first_and_second(self):
        self.assertEqual(
            evaluate(
                53,
                3,
                detail(1, "W", 8, 1, "Dune"),
                detail(2, "W", 8, 2, "Dune"),
                detail(3, "W", 7, 100, "Dune"),
                detail(1, "W", 2, 200, "Ridge"),
                detail(1, "D", 500, 300, "Ridge"),
                detail(4, "W", 3, 10, "Ridge"),
                detail(4, "W", 4, -2, "Ridge"),
                detail(5, "W", 5, 3, "Ridge"),
                detail(6, "W", 5, 4, "Ridge"),
                detail(7, "W", 1, -3, "Marsh"),
            ),
            15,
        )

    def test_first_fault_last_pass(self):
        self.assertEqual(
            evaluate(
                53,
                4,
                detail(1, "E", area="Dune"),
                detail(1, "V", area="Ridge", day="2024-01-02"),
                detail(2, "E"),
                detail(2, "V", day="2024-01-06"),
                detail(3, "E"),
                detail(3, "E", day="2024-01-03"),
                detail(3, "V", day="2024-01-07"),
                detail(4, "E"),
                detail(4, "V", day="2024-01-02"),
                detail(4, "V", day="2024-01-07"),
                detail(5, "E"),
                detail(5, "V"),
            ),
            2,
        )
