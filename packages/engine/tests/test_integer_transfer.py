"""Cross-check all references, registered opportunities and compiled statements."""

from collections import Counter

import pytest

from trial.candidate_study import entries
from trial.integer_requests import DOMAINS
from trial.integer_transfer import attempts, fingerprint, plans, populations, targets
from trial.integer_truth import GAPS, sqlite_answers


def test_all_registered_opportunities_and_earlier_compilations():
    known = {item.key: item.sql for item in entries()}
    jobs = attempts()
    assert len({a.key for a in jobs}) == len(jobs) == 108
    assert Counter(j.status for j in jobs) == {"correct_gap": 18, "blocked": 6, "sql": 84}
    assert sum(a.repeat for a in jobs) == 9
    for a in jobs:
        assert (a.status == "correct_gap") == ((a.domain, a.position) in GAPS)
        if a.status == "sql":
            assert a.revised == known[a.key]
            assert a.proposed == known.get(a.key + "-prior", known[a.key])
        else:
            assert a.proposed is a.revised is None
    assert sum(len(plans(d)) for d in DOMAINS) == 98
    assert len(fingerprint()) == 64


def test_every_scoped_target_and_earlier_sqlite_limits():
    import sqlite3

    overflow = []
    count = 0
    for d, s, fn in populations():
        ref = targets(d, s)
        assert len(ref) == 11 and all(type(n) is int for n in ref[:9])
        assert ref[9:] == (GAPS[d, 9][0], GAPS[d, 10][0])
        count += 9
        if d == 40:
            try:
                legacy = sqlite_answers(d, fn(d, s)[0])
            except sqlite3.OperationalError as exc:
                assert "integer overflow" in str(exc)
                overflow.append(s)
            else:
                assert tuple(legacy) == ref[:9]
    assert count == 639
    assert overflow == [116, 121, 122, 123, 124, 125]
    assert targets(40, 122)[1] == 2**64 - 1


@pytest.mark.parametrize("d,s", [(38, 116), (39, 10), (40, 119), (37, 50)])
def test_bad_input_is_never_an_empty_result(d, s):
    with pytest.raises(ValueError):
        targets(d, s)
