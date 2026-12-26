"""Structural checks only. No reference answers or query implementations."""

import unittest
from datetime import date

from trial.district_cases import population

DISTRICTS = {"Canal", "Delta", "North Shore", "Upland"}
QUAYS = {"Sable", "Spruce", "Thistle"}
SEEDS = range(130, 142)


def visible(seed):
    parents, entries = population(seed)
    days = {p[0]: date.fromisoformat(p[1]) for p in parents if p[3] in DISTRICTS}
    return days, [e for e in entries if e[1] in days and e[7] in QUAYS]


class DistrictCasesTest(unittest.TestCase):
    def test_reproducibility_and_row_types(self):
        used = set()
        for seed in SEEDS:
            with self.subTest(seed=seed):
                parents, entries = population(seed)
                self.assertEqual((parents, entries), population(seed))
                self.assertLessEqual(len(entries), 420)
                for row in parents + entries:
                    self.assertIsInstance(row, tuple)
                    self.assertIs(type(row[0]), int)
                    self.assertGreater(row[0], 0)
                    self.assertNotIn(row[0], used)
                    used.add(row[0])
                for _, day, cents, region in parents:
                    self.assertEqual(day, date.fromisoformat(day).isoformat())
                    self.assertIs(type(cents), int)
                    self.assertLessEqual(abs(cents), 99_999)
                    self.assertIn(region, DISTRICTS | {"Western"})
                for _, key, day, state, qty, cents, note, quay, flag in entries:
                    self.assertIs(type(key), int)
                    self.assertGreater(key, 0)
                    self.assertEqual(day, date.fromisoformat(day).isoformat())
                    self.assertIn(state, {"A", "I", "L", "R"})
                    self.assertIs(type(qty), int)
                    self.assertIn(qty, range(1001))
                    self.assertIs(type(cents), int)
                    self.assertLessEqual(abs(cents), 99_999)
                    self.assertIsInstance(note, (str, type(None)))
                    self.assertIn(quay, QUAYS | {"Calder"})
                    self.assertIs(flag, "\nHOLD\n" in f"\n{note or ''}\n")

    def test_projection_witnesses(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                parents, entries = population(seed)
                approved, _ = visible(seed)
                hidden = {p[0] for p in parents if p[3] == "Western"}
                visible_quay = {e[1] for e in entries if e[7] in QUAYS}
                self.assertTrue(hidden & visible_quay)
                self.assertTrue(visible_quay - approved.keys() - hidden)
                self.assertTrue(any(e[1] in approved and e[7] == "Calder" and e[3] == "L" for e in entries))
                self.assertTrue(approved.keys() - {e[1] for e in entries})
                self.assertTrue(DISTRICTS - {p[3] for p in parents})
                self.assertGreaterEqual(len(set(approved.values())), 3)

    def test_activity_profiles(self):
        self.assertFalse(visible(130)[1])
        days, sparse = visible(131)
        self.assertTrue(0 < len(sparse) <= 5)
        self.assertTrue(all(date.fromisoformat(e[2]) < days[e[1]] for e in sparse))
        self.assertEqual({e[3] for e in visible(132)[1]}, {"I"})
        self.assertNotIn("I", {e[3] for e in visible(133)[1]})
        self.assertGreater(len(visible(141)[1]), 300)

    def test_boundaries_and_same_day_ties(self):
        for seed in range(134, 142):
            with self.subTest(seed=seed):
                days, rows = visible(seed)
                lags = {(date.fromisoformat(e[2]) - days[e[1]]).days for e in rows}
                self.assertTrue({-7, 0, 6, 7} <= lags)
                self.assertTrue({-1, 0, 1} <= {(e[5] > 0) - (e[5] < 0) for e in rows})
                self.assertTrue({None, "HOLD\nHOLD", "HOLD\r\nclear", "HOLD "} <= {e[6] for e in rows})
                groups = {}
                for row in sorted(rows):
                    groups.setdefault((row[1], row[2], row[4]), []).append(row[3])
                self.assertIn(["R", "I"], groups.values())
                self.assertIn(["I", "L"], groups.values())


if __name__ == "__main__":
    unittest.main()
