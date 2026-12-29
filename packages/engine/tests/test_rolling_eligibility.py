"""Audit independent calendar rules on every scoped cohort."""

from trial.rolling_eligibility import DOMAINS, SEEDS, controls, fixture, policies, targets


def test_all_registered_answers_and_policy_contrasts():
    for d in DOMAINS:
        assert len(controls(d)) == 4
        contrasts = set()
        distinct = set()
        for seed in SEEDS:
            rows = fixture(d, seed)
            assert all(row[7] != "Hidden" for row in rows)
            expected = targets(d, seed)
            assert len(expected) == len(controls(d)) * len(policies)
            assert all(type(v) is int for v in expected.values())
            distinct.add(tuple(expected.values()))
            for name in controls(d):
                for left, right in [("observed", "events"), ("events", "positive")]:
                    if expected[name, left] != expected[name, right]:
                        contrasts.add((left, right))
        assert len(contrasts) == 2
        assert len(distinct) >= 9
