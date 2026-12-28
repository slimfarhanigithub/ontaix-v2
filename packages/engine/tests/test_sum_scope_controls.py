"""Check raw population contracts without evaluating any business question."""

import re
import unittest
from datetime import date

from trial.sum_scope_controls import population

_MAX = 2**63 - 1
_CODES = {34: "LCIR", 35: "PMEB", 36: "SAR", 37: "CREW"}
_ALLOWED = {
    34: {"River Gate", "Oriole", "Hazel", "Beacon"},
    35: {"Iris", "Jade", "Silver Hall"},
    36: {"Heather", "Moss", "Flint"},
    37: {"Elm", "Coral", "Fir", "Granite"},
}
_FORBIDDEN = {34: "Summit", 35: "Willow", 36: "Slate", 37: "Sand"}
_REGIONS = {35: {"City", "Lake", "Forest", "Old Town"}, 37: {"Main", "Rural", "Industrial"}}
_HIDDEN = {35: "Northern", 37: "Rail"}


def _verified(d, note):
    if note is None:
        return d in (35, 37)
    if d == 34:
        return re.search("^HOLD$", note, re.MULTILINE) is not None
    if d == 35:
        return all(ch in {" ", "\t"} for ch in note)
    return d == 36 and note == "HOLD"


class PopulationTests(unittest.TestCase):
    def check_int(self, value, minimum):
        self.assertIs(type(value), int)
        self.assertGreaterEqual(value, minimum)
        self.assertLessEqual(value, _MAX)

    def test_release_contract(self):
        for d in _CODES:
            for s in range(150, 162):
                with self.subTest(domain=d, seed=s):
                    parents, rows = population(d, s)
                    self.assertIsInstance(rows, list)
                    self.assertIsInstance(parents, list)
                    self.assertTrue(rows)
                    self.assertLessEqual(len(rows), 420)
                    self.assertEqual(len(parents), len({p[0] for p in parents}))
                    self.assertEqual(len(rows), len({r[0] for r in rows}))
                    if d not in _REGIONS:
                        self.assertEqual([], parents)
                    for parent in parents:
                        self.assertIsInstance(parent, tuple)
                        key, day, cents, region = parent
                        self.check_int(key, 1)
                        self.assertEqual(day, date.fromisoformat(day).isoformat())
                        self.check_int(cents, -_MAX)
                        self.assertIn(region, _REGIONS[d] | {_HIDDEN[d]})
                    for row in rows:
                        self.assertIsInstance(row, tuple)
                        key, entity, day, code, units, cents, note, location, flag = row
                        self.check_int(key, 1)
                        self.check_int(entity, 1)
                        self.assertEqual(day, date.fromisoformat(day).isoformat())
                        self.assertIn(code, set(_CODES[d]))
                        self.check_int(units, 0)
                        self.check_int(cents, -_MAX)
                        self.assertTrue(note is None or isinstance(note, str))
                        self.assertIn(location, _ALLOWED[d] | {_FORBIDDEN[d]})
                        self.assertIs(flag, _verified(d, note))

    def test_scope_and_activity(self):
        for d in _CODES:
            for s in range(150, 162):
                with self.subTest(domain=d, seed=s):
                    parents, rows = population(d, s)
                    self.assertTrue(any(r[7] == _FORBIDDEN[d] for r in rows))
                    active = [r for r in rows if r[7] in _ALLOWED[d]]
                    if d in _REGIONS:
                        valid = {p[0] for p in parents if p[3] in _REGIONS[d]}
                        excluded = {p[0] for p in parents if p[3] == _HIDDEN[d]}
                        linked = {r[1] for r in active}
                        self.assertTrue(excluded & linked)
                        self.assertTrue(linked - excluded - valid)
                        self.assertTrue(valid - {r[1] for r in rows})
                        self.assertTrue(any(r[1] in valid and r[7] == _FORBIDDEN[d] for r in rows))
                        active = [r for r in active if r[1] in valid]
                    self.assertEqual(bool(active), s != 150)
                    if s == 151:
                        self.assertLess(len(active), 6)
                    if s == 152:
                        self.assertLess(len({(r[1], r[2]) for r in active}), len(active))
                    if s in (153, 161):
                        self.assertGreater(len(active), 300)
                        self.assertEqual({r[3] for r in active}, set(_CODES[d]))
                        self.assertEqual({r[7] for r in active}, _ALLOWED[d])
                        self.assertEqual({r[8] for r in active}, {True, False})
                        self.assertGreater(len({r[2] for r in active}), 5)
                        self.assertTrue(
                            {None, "", "HOLD", "HOLD\r\n", " \t ", "\n"} <= {r[6] for r in active}
                        )

    def test_boundary_inputs(self):
        for d in _CODES:
            for s in (157, 158):
                with self.subTest(domain=d, seed=s):
                    _, rows = population(d, s)
                    amounts = [r[5] for r in rows]
                    if d == 37:
                        self.assertTrue(any(r[4] == _MAX and r[3] == "C" for r in rows))
                        self.assertTrue(any(r[4] == _MAX and r[3] in {"R", "W"} for r in rows))
                    else:
                        self.assertGreaterEqual(amounts.count(_MAX), 2)
                        self.assertGreaterEqual(amounts.count(-_MAX), 2)
                    if d == 34:
                        self.assertTrue(any(r[4] == _MAX for r in rows))

    def test_deterministic_fresh_lists(self):
        for d in _CODES:
            for s in range(150, 162):
                with self.subTest(domain=d, seed=s):
                    a, b = population(d, s), population(d, s)
                    self.assertEqual(a, b)
                    self.assertIsNot(a[0], b[0])
                    self.assertIsNot(a[1], b[1])


if __name__ == "__main__":
    unittest.main()
