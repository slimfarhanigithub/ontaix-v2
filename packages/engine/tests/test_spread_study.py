"""The original attempts stay separate from the authored control."""

import pytest

from trial import spread_study as study
from trial.holdout_truth import reference
from trial.transfer_reference import targets


def test_all_versions_and_inputs_are_included():
    data = list(study.populations())
    assert len(data) == len({(d, s) for d, s, _ in data}) == 43
    assert set(study.plans(36)) == {
        "36-19-native-first",
        "36-19-langchain-first",
        "36-19-llamaindex-first",
        "control",
    }


@pytest.mark.parametrize("s", [s for _, s, _ in study.populations()])
def test_python_and_sqlite_spreads_agree(s):
    expected = study.target(s)
    assert type(expected) is int and 0 <= expected < 2**63
    if s < 5:
        assert expected == reference(36, s)[19]
    elif s in (6, 7, 8):
        assert expected == targets(36, s)[19]
    elif s in study.calendar_study.SEEDS:
        assert expected == study.calendar_study.targets(36, s)[19]


def test_half_steps_with_unrounded_rational_rates():
    assert [study.target(s) for s in (92, 93, 94)] == [92, 93, 93]
    assert [study.target(s) for s in (95, 96, 97)] == [1, 2, 2]
    assert study.target(99) == 2**63 - 2
    assert [study.target(s) for s in (103, 104)] == [0, 1]


def test_control_is_scoped_to_the_three_depot_study():
    for d in (34, 35, 37):
        with pytest.raises(ValueError):
            study.plans(d)


@pytest.mark.parametrize("a,b,c,d", [(0, 1, 1, 200), (1, 200, 0, 1), (0, 1, -1, 200), (-1, 200, 0, 1)])
def test_reference_half_with_zero_whole_gap(a, b, c, d):
    from trial.holdout_requests import release
    from trial.transfer_reference import rounded_gap

    r = release(36)
    events = [
        (i, 1, "2026-03-01", r.states[0][1], minutes, cents, "observed", r.permitted_areas[i - 1], False)
        for i, (cents, minutes) in enumerate(((a, b), (c, d)), 1)
    ]
    assert rounded_gap(a, b, c, d) == study.REFS[36](events)[19] == 1
