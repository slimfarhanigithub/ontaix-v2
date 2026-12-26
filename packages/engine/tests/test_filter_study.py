"""Calendar and event-order targets are checked independently of Trino."""

import pytest

from trial.filter_inputs import SEEDS, fixture
from trial.filter_study import controls, targets


@pytest.mark.parametrize("d,s", [(d, s) for d, seeds in SEEDS.items() for s in seeds])
def test_two_references_for_every_input(d, s):
    data, _ = fixture(d, s)
    assert len(data) == 1
    truth = targets(d, s)
    assert len(truth) == 7 and all(type(n) is int for n in truth.values())
    if 40 <= s <= 43:
        assert truth["original"] == ({34: (0, 17, 0, 31), 36: (0, 12, 0, 32)}[d][s - 40])


def test_older_proposals_are_not_substituted():
    cases = controls(34)
    assert len(cases) == 10 and len(controls(36)) == 8
    assert "FILTER" in cases["langchain-before"][0]
    assert "CASE WHEN" in cases["langchain"][0] and "FILTER" not in cases["langchain"][0]
    assert "FILTER" in controls(36)["langchain"][0]
    assert "llamaindex" not in controls(36)
