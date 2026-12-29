"""Offline checks for the registered typed analytics trial."""

import unittest

from trial.typed_stats import intervals, metrics


def _score(domain, index, arm, verdict):
    return {
        "domain": domain,
        "id": str(index),
        "arm": arm,
        "supported": index < 25,
        "verdict": verdict,
        "metrics": {"ns": 1_000_000, "input": 26, "cached": 5, "output": 1},
        "read_ms": [],
        "family": "count",
        "strict": verdict == "correct" if arm == "typed" else None,
    }


class MetricsTests(unittest.TestCase):
    def test_denominators_reasons_and_cost_across_all_calls(self):
        rows = [
            _score(0, 0, "typed", "correct"),
            _score(0, 1, "typed", "correct"),
            _score(1, 0, "typed", "false_refusal"),
            _score(1, 1, "typed", "unusable"),
            _score(1, 25, "typed", "correct_gap"),
            _score(1, 26, "typed", "wrong_gap"),
            _score(1, 27, "typed", "false_acceptance"),
            _score(1, 28, "typed", "unusable"),
            _score(0, 0, "native", "wrong_number"),
        ]
        rows[1].update(strict=False, family="sum", read_ms=[3, 5, 1])
        for i, row in enumerate(rows):
            row["metrics"]["ns"] *= i + 1
        stats = metrics(rows, "typed")
        self.assertEqual(stats["correct"], 2)
        self.assertEqual(stats["supported"], 4)
        self.assertEqual(stats["accuracy"], 0.5)
        self.assertEqual(stats["strict"], 1)
        self.assertEqual(stats["unsupported"], 4)
        self.assertEqual(stats["refusals"], 2)
        self.assertEqual(stats["correct_gap"], 1)
        self.assertEqual(stats["false_acceptance"], 1)
        self.assertEqual(stats["verdicts"]["unusable"], 2)
        self.assertEqual(stats["domains"][1]["accuracy"], 0)
        self.assertEqual(stats["families"]["count"]["accuracy"], 1 / 3)
        self.assertEqual(stats["provider_ms"]["median"], 4.5)
        self.assertEqual(stats["provider_ms"]["p95"], 8)
        self.assertEqual(stats["read_ms"]["median"], 3)
        self.assertEqual(stats["read_ms"]["p95"], 5)
        self.assertEqual(stats["tokens"], {"input": 208, "cached": 40, "output": 8})
        self.assertAlmostEqual(stats["eur_per_exact"], 0.000231894624, places=12)
        self.assertAlmostEqual(stats["eur"], 2 * stats["eur_per_exact"], places=12)

    def test_no_read_or_exact_answer(self):
        stats = metrics([_score(0, 0, "native", "blocked")], "native")
        self.assertIsNone(stats["read_ms"]["median"])
        self.assertIsNone(stats["eur_per_exact"])
        self.assertIsNone(stats["strict"])
        self.assertEqual(stats["accuracy"], 0)


class BootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = []
        for domain in range(20):
            hits = {
                "typed": domain + 1,
                "native": domain,
                "langchain": 20 - domain,
                "llamaindex": 25,
            }
            for arm, correct in hits.items():
                for index in range(30):
                    verdict = "correct" if index < correct else "wrong_number"
                    if index >= 25:
                        verdict = "correct_gap"
                    cls.rows.append(_score(domain, index, arm, verdict))

    def test_domain_draws_and_paired_differences(self):
        # The 250th and 9750th ordered sums of 20 sampled domain IDs are 139 and 242.
        bounds = intervals(self.rows[::-1])
        self.assertEqual(bounds["typed"], [159 / 500, 262 / 500])
        self.assertEqual(bounds["native"], [139 / 500, 242 / 500])
        self.assertEqual(bounds["langchain"], [158 / 500, 261 / 500])
        self.assertEqual(bounds["llamaindex"], [1, 1])
        self.assertEqual(bounds["typed_minus_native"], [0.04, 0.04])
        self.assertEqual(bounds["typed_minus_langchain"], [-102 / 500, 104 / 500])
        self.assertEqual(bounds["typed_minus_llamaindex"], [-341 / 500, -238 / 500])

    def test_reject_incomplete_or_unpaired_scores_before_resampling(self):
        for replacement in [
            [],
            [self.rows[1]],
            [dict(self.rows[0], id="different")],
            [dict(self.rows[0], family="different")],
            [dict(self.rows[0], supported=False)],
            [dict(self.rows[0], arm="other")],
            [dict(self.rows[0], domain=20)],
        ]:
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                intervals(replacement + self.rows[1:])
        for index in (0, 29):
            with self.subTest(missing=index), self.assertRaises(ValueError):
                intervals([row for row in self.rows if row["id"] != str(index)])
