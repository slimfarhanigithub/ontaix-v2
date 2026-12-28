"""Every retained numerical proposal and both boundaries enter the transfer test."""

from collections import Counter

from trial.candidate_study import BANKS, entries, fingerprint, targets
from trial.integer_requests import ARMS, DOMAINS


def test_all_eligible_statements_repeats_and_changed_baselines():
    plans = entries()
    counts = Counter((q.arm, q.repeat, q.before) for q in plans)
    assert len(plans) == len({q.key for q in plans}) == 98
    for arm in ARMS:
        assert counts[arm, False, False] == 25
        assert counts[arm, True, False] == 3
    for q in plans:
        assert 0 <= q.position < 9 and q.domain in DOMAINS
        if q.before:
            assert any(r.key == q.key.removesuffix("-prior") and r.sql != q.sql for r in plans)


def test_targets_agree_and_match_pin():
    assert set(BANKS) == {"fresh", "ranking"}
    for bank in BANKS:
        for d in DOMAINS:
            for seed in range(6):
                answers = targets(bank, d, seed)
                assert len(answers) == 9 and all(type(value) is int for value in answers)
    assert fingerprint() == "9285163a8d62109edcfe572bea410293749659bf83efd79f325f99ba9fc98e1e"
