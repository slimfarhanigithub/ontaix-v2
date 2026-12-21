"""Structural checks only. These tests do not evaluate any trial question."""

import random
import unittest
from datetime import date
from typing import cast

from trial.bicycle_stress_bank import population

SEEDS = range(130, 142)
STATIONS = {"Atrium", "Forum", "Market", "Old Mill", "Park"}


def _visible(seed):
    return [row for row in population(seed)[1] if row[7] != "Museum"]


class BicycleStressBankTests(unittest.TestCase):
    def test_release_contract(self):
        ids = set()
        for seed in SEEDS:
            with self.subTest(seed=seed):
                parents, rows = population(seed)
                self.assertEqual(parents, [])
                self.assertIsInstance(rows, list)
                self.assertLessEqual(len(rows), 420)
                self.assertTrue(any(row[7] == "Museum" for row in rows))
                for row in rows:
                    self.assertIsInstance(row, tuple)
                    event, bike, day, code, minutes, cents, note, station, marker = row
                    for number in (event, bike, minutes, cents):
                        self.assertIs(type(number), int)
                    self.assertGreater(event, 0)
                    self.assertNotIn(event, ids)
                    ids.add(event)
                    self.assertEqual(date.fromisoformat(day).isoformat(), day)
                    self.assertIn(code, {"H", "S", "R", "T"})
                    self.assertIn(minutes, range(1001))
                    self.assertLessEqual(abs(cents), 99999)
                    self.assertTrue(note is None or isinstance(note, str))
                    self.assertIn(station, STATIONS | {"Museum"})
                    self.assertIs(marker, note == "HOLD")

    def test_reproducibility_and_independence(self):
        state = random.getstate()
        for seed in SEEDS:
            with self.subTest(seed=seed):
                first = population(seed)
                second = population(seed)
                self.assertEqual(first, second)
                first[0].append(())
                first[1].clear()
                self.assertEqual(second, population(seed))
        self.assertEqual(state, random.getstate())

    def test_coverage(self):
        self.assertFalse(_visible(130))
        self.assertEqual(len(_visible(131)), 1)
        self.assertGreater(len(_visible(141)), 400)
        for seed in range(139, 142):
            with self.subTest(seed=seed):
                rows = _visible(seed)
                self.assertEqual({row[7] for row in rows}, STATIONS)
                self.assertEqual({row[3] for row in rows}, {"H", "S", "R", "T"})
                self.assertTrue(any(row[5] < 0 for row in rows))
                self.assertTrue(any(row[5] > 0 for row in rows))
                self.assertTrue(any(row[4] == 0 and row[5] for row in rows))
                self.assertTrue(any(row[8] for row in rows))
                self.assertNotEqual(rows, sorted(rows, key=lambda row: (row[2], row[0])))

    def test_boundary_inputs(self):
        days = {row[2] for row in _visible(133)}
        self.assertTrue({"2024-02-20", "2024-02-21", "2024-02-27", "2024-02-28", "2024-03-05"} <= days)
        notes = {row[6] for row in _visible(136)}
        self.assertTrue({"HOLD", " HOLD", "HOLD\n", "paid\nHOLD", "HOLD\t", "hold"} <= notes)
        self.assertTrue(any(row[4] == 1000 for row in _visible(138)))
        self.assertTrue({-99999, 99999} <= {row[5] for row in _visible(138)})

    def test_invalid_seeds(self):
        for seed in (129, 142, "130", 130.0, False):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                # Pass a deliberately invalid runtime value without coercion.
                population(cast(int, seed))


if __name__ == "__main__":
    unittest.main()
