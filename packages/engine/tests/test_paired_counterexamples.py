"""Hand-calculated witnesses supplement the task-independent primary populations."""

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import paired_counterexamples as witness
from trial.portable_fixtures import binding
from trial.typed_reference import is_flag


@pytest.mark.parametrize("d", [51, 52, 53])
def test_witness_scope_and_flags(d):
    source = binding(d)
    parents, details = witness.population(d)
    if isinstance(source, RelatedRelease):
        assert any(p[3] not in source.permitted_zones for p in parents)
        assert any(p[0] not in {r[1] for r in details} for p in parents)
        assert all(r[1] in {p[0] for p in parents} for r in details)
        event = source.detail
    else:
        assert not parents
        event = source
    assert len(details) == len({r[0] for r in details})
    assert any(r[7] not in event.permitted_areas for r in details)
    assert all(r[8] is is_flag(r[6], event.definition) for r in details)
    with pytest.raises(ValueError):
        witness.population(54)


@pytest.mark.parametrize(
    "d,expected",
    [
        (51, [20, 2, 2, 352]),
        (52, [39, 2, 3, 125]),
        (53, [2, 2, 2, 90]),
    ],
)
def test_two_independent_answers_agree_with_hand_calculation(d, expected):
    from trial import paired_python, paired_sqlite
    from trial.paired_inputs import population
    from trial.portable_truth import COUNTER

    visible, _ = population(d, COUNTER)
    for oracle in paired_python, paired_sqlite:
        assert [oracle.answer(d, i, visible) for i in range(4)] == expected
