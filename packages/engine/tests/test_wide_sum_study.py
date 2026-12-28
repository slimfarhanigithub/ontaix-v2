"""Every changed draft is registered, including changes outside the observed failures."""

from collections import Counter

from ontaix_engine.analytics.wide_sums import widen_sums
from trial.integer_requests import DOMAINS, binding
from trial.integer_transfer import attempts
from trial.wide_sum_study import fingerprint, plans, populations, versions


def test_all_accepted_proposals_and_vetoes():
    current = versions()
    assert len(current) == 84
    changed = Counter()
    for a in attempts():
        if not a.proposed:
            assert a.key not in current and a.status in {"blocked", "correct_gap"}
        elif current[a.key] != a.revised:
            assert plans(a.domain)[a.key] == (current[a.key], a.position)
            assert current[a.key] == widen_sums(a.proposed, binding(a.domain))
            assert current[a.key] == widen_sums(current[a.key], binding(a.domain))
            changed[a.key[:5]] += 1
    assert {k: changed[k] for k in ("40-01", "40-02", "40-05", "40-08")} == {
        "40-01": 6,
        "40-02": 3,
        "40-05": 3,
        "40-08": 3,
    }
    assert [len(plans(d)) for d in DOMAINS] == [4, 6, 18]
    assert sum(len(plans(d)) for d, s, f in populations()) == 1120
    assert len(fingerprint()) == 64
