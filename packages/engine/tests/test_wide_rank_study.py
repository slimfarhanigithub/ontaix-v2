"""Audit ranking input selection independently of the live read results."""

from collections import Counter

from trial.rank_replay import INPUTS
from trial.rank_study import fingerprint as previous
from trial.wide_rank_study import controls, fingerprint, plans, populations, targets


def test_all_registered_area_plans_keep_their_bindings():
    assert previous() == INPUTS
    for d, count in [(38, 5), (39, 1), (40, 5)]:
        group = controls(d)
        assert len(group) == count and all(x["kind"] == "area_rate" for x in group.values())
        assert len(plans(d)) == count * 2
        for key in group:
            assert plans(d)[key + "-archived"][1] == plans(d)[key + "-candidate"][1] == key


def test_all_old_and_new_populations_including_ranges_beyond_bigint():
    items = list(populations())
    assert len(items) == len({t[:3] for t in items}) == 209
    assert Counter(t[0] for t in items) == dict(
        integer=18, ranking=18, thresholds=30, transfer=71, bounded=36, wide=36
    )
    tallies = Counter()
    for bank, d, s, fn in items:
        expected = targets(bank, d, s)
        assert set(expected) == set(controls(d))
        assert all(type(v) is int and abs(v) < 10**38 for v in expected.values())
        if bank == "wide":
            parents = fn(d, s)[0]
            assert len(parents) == 1 + (d == 39)
            assert all(row[1] not in {801, 999} for row in parents[-1])
            tallies[d] += sum(abs(v) >= 2**63 for v in expected.values())
    assert all(tallies[d] > 0 for d in (38, 39, 40))
    assert len(fingerprint()) == 64
