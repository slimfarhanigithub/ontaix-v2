"""Coverage, scoped projections and agreement on the independent supplement."""

from trial.integer_requests import DOMAINS
from trial.integer_supplement import SEEDS, fingerprint, populations, targets
from trial.integer_transfer import plans


def test_separate_business_populations():
    groups = list(populations())
    assert len(set((d, s) for d, s, f in groups)) == len(groups) == 36
    assert sum(len(plans(d)) for d, s, f in groups) == 1176
    assert len(fingerprint()) == 64
    for d in DOMAINS:
        answers = [targets(d, s) for s in SEEDS]
        assert all(len(target) == 11 for target in answers)
        assert all(len({row[i] for row in answers}) > 1 for i in range(9))
        # A constant answer on 39-01 passed the earlier stress inputs.
        if d == 39:
            assert sum(row[1] != 0 for row in answers) >= 2
