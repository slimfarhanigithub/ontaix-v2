"""Recheck both complete proposal banks and the independent populations."""

from collections import Counter

from trial.derived_sum_study import attempts, fingerprint, plans, populations


def test_all_earlier_opportunities_and_only_changed_statements():
    items = attempts()
    assert len(items) == len({a.key for a in items}) == 372
    assert sum(bool(a.proposed) for a in items) == 221
    changed = {a.key for a in items if a.proposed != a.revised}
    assert changed == {
        "34-00-langchain-first",
        "34-11-langchain-first",
        "36-00-native-first",
        "37-08-llamaindex-first",
        "37-08-langchain-first",
    }
    cases = list(populations())
    assert len(cases) == len({(d, s) for d, s, _ in cases}) == 117
    assert Counter(d for d, _, _ in cases) == {34: 39, 36: 39, 37: 39}
    assert sum(len(plans(d)) for d, _, _ in cases) == 390
    assert len(fingerprint()) == 64
