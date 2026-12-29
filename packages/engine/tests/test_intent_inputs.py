"""Hand-calculated witnesses and independent references for the sealed business questions."""

import pytest

from trial import intent_inputs as inputs
from trial import intent_python, intent_sqlite
from trial.portable_truth import COUNTER


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        # Signed amounts 7+11-5-3, two winning batches, two turnarounds,
        # and positive balances 4, 6 and 5 across two qualifying batches.
        (51, (10, 2, 2, 15)),
        # 48-11, orders 1 and 4, orders 1 and 3, Basin 15 plus Orchard 23.
        (52, (37, 2, 2, 38)),
        # 50+50+60+72+90, three plus two checks, January and December,
        # and excesses of 60 and 41 after the 100-cent deductibles.
        (53, (322, 5, 2, 101)),
    ],
)
def test_nonzero_witnesses_include_negative_boundaries_and_empty_groups(domain, expected):
    visible, _ = inputs.population(domain, COUNTER)
    for reference in (intent_python, intent_sqlite):
        assert tuple(reference.answer(domain, i, visible) for i in range(4)) == expected


def test_references_agree_on_all_primary_and_diagnostic_installations():
    values = inputs.values()
    assert len(values["targets"]) == 108
    assert len({r["source"] for r in values["populations"]}) == 27


def test_false_agreement_or_missing_witness_cannot_register(monkeypatch):
    monkeypatch.setattr(intent_python, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()
    monkeypatch.setattr(intent_sqlite, "answer", lambda *_: 0)
    with pytest.raises(ValueError):
        inputs.values()
