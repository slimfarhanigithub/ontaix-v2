"""Cover the entire selection, including vetoed approaches and in-range cancellations."""

from collections import Counter

from trial.sum_boundary_study import DOMAINS, SEEDS, attempts, fixture, plans, populations, targets


def test_all_arms_and_independent_inputs():
    assert Counter(a.status for a in attempts()) == {"sql": 12, "blocked": 3}
    assert [len(plans(d)) for d in DOMAINS] == [10, 2, 3, 4]
    assert sum(len(plans(d)) for d, s, f in populations()) == 228
    for d in DOMAINS:
        assert not fixture(d, 150)[0][-1]
        assert len(fixture(d, 161)[0][-1]) > 300
        assert all(x == 2**53 + 1 for x in targets(d, 154).values())
        assert all(x == 2**63 - 1 for x in targets(d, 155).values())
        assert all(x == 2**63 for x in targets(d, 156).values())


def test_large_signed_intermediate_with_small_final_result():
    for d, i in ((34, 11), (35, 17), (36, 0), (37, 8)):
        assert targets(d, 157)[i] == 17 and abs(targets(d, 158)[i]) == 19
    assert min(targets(35, s)[17] for s in SEEDS) < -(2**63)
