"""Raw input checks only. These tests do not score any questions."""

import unittest
from datetime import date
from typing import cast

from trial.kiln_stress_bank import population


class KilnInputs(unittest.TestCase):
    def test_release_contract(self):
        seen = set()
        for seed in range(130, 142):
            with self.subTest(seed=seed):
                parents, rows = population(seed)
                self.assertEqual(parents, [])
                self.assertIsInstance(rows, list)
                self.assertTrue(1 <= len(rows) <= 420)
                self.assertIn("Cobalt", {row[7] for row in rows})
                for row in rows:
                    self.assertIsInstance(row, tuple)
                    step, lot, day, stage, tiles, cents, log, kiln, blank = row
                    for field in (step, lot, tiles, cents):
                        self.assertIs(type(field), int)
                    self.assertGreater(step, 0)
                    self.assertNotIn(step, seen)
                    seen.add(step)
                    self.assertGreater(lot, 0)
                    self.assertEqual(day, date.fromisoformat(day).isoformat())
                    self.assertIn(stage, {"D", "F", "G", "R", "W"})
                    self.assertTrue(0 <= tiles <= 1000)
                    self.assertLessEqual(abs(cents), 99999)
                    self.assertIn(kiln, {"Alto", "Indigo", "Violet", "Snow", "Cobalt"})
                    self.assertTrue(log is None or isinstance(log, str))
                    self.assertIs(blank, log is None or all(c in " \t" for c in log))

    def test_independent_repeatable_calls(self):
        first = {s: population(s) for s in range(130, 142)}
        for seed in reversed(first):
            again = population(seed)
            self.assertEqual(first[seed], again)
            self.assertIsNot(first[seed][1], again[1])
        for bad in (129, 142, 131.0, "136"):
            with self.assertRaises(ValueError):
                # Pass a deliberately invalid runtime value without coercion.
                population(cast(int, bad))

    def test_input_diversity(self):
        visible = {
            seed: [row for row in population(seed)[1] if row[7] != "Cobalt"] for seed in range(130, 142)
        }
        self.assertFalse(visible[130])
        self.assertTrue(0 < len(visible[131]) < 6)
        self.assertGreater(len(visible[141]), 400)
        rows = [row for batch in visible.values() for row in batch]
        self.assertEqual({r[3] for r in rows}, {"D", "F", "G", "R", "W"})
        self.assertTrue({0, 1000} <= {r[4] for r in rows})
        self.assertTrue({-99999, 0, 99999} <= {r[5] for r in rows})
        self.assertTrue(
            {None, "", "\t", " \t", "\n", "\u00a0", "HOLD", "HOLD\n", "inspect\nHOLD\nclear"}
            <= {r[6] for r in rows}
        )
        self.assertTrue({"2024-02-29", "2024-03-01", "2024-03-06"} <= {r[2] for r in rows})
        paired = [(r[1], r[2]) for r in visible[133]]
        self.assertLess(len(set(paired)), len(paired))


if __name__ == "__main__":
    unittest.main()
