"""Preserve the distinction between observed, active and positive periods."""

from trial.rolling_policy_study import fingerprint, plans, populations


def test_all_registered_controls():
    groups = list(populations())
    assert len(groups) == len({(d, s) for d, s, _ in groups}) == 63
    assert sum(len(plans(d, s)) for d, s, _ in groups) == 513
    assert len(fingerprint()) == 64
