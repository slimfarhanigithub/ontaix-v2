"""No credit for a plausible draft, a blocked attempt or a partial population match."""

import pytest

from trial.end_score import classify, correct_gap, rollup


def test_authorized_terminology_without_second_assertions():
    names = ["packing time", "pack duration"]
    for s in (
        "packing_time",
        "Packing Time",
        "missing packing time",
        "pack duration is not available",
        "packing time column",
    ):
        assert correct_gap([s], names)
    for s in (
        "",
        "time",
        "packing time or weight",
        "not missing packing time",
        "packing time 5",
        "packing time. Total is four",
        "packing time was zero",
        "estimated packing time",
    ):
        assert not correct_gap([s], names)
    assert not correct_gap(["packing time", "unknown"], names)
    assert not correct_gap([], names)


def test_refusals_are_not_free_points_and_blocked_attempts_count():
    raw = dict(
        domain=38,
        index=4,
        repeat=False,
        arm="native",
        kind="gap",
        attempted=False,
        missing=["packing time"],
        sql=None,
    )

    def score(**kw):
        return classify(dict(raw, **kw), ["packing time"])["status"]

    assert score() == "correct_gap"
    assert score(attempted=True) == "false_acceptance"
    assert score(kind="blocked", attempted=True, missing=[]) == "false_acceptance"
    assert score(kind="incomplete", missing=[]) == "incomplete"
    assert score(index=1) == "false_refusal"
    assert score(missing=["unspecified"]) == "wrong_gap"


def test_every_numeric_cell_must_match():
    cells = [dict(status="correct", seed=i) for i in range(6)]
    assert rollup(cells) == "correct"
    for status in (
        "wrong_number",
        "read",
        "plan",
        "timeout",
        "null",
        "shape",
        "blocked",
        "reference_mismatch",
    ):
        assert rollup(cells[:-1] + [dict(status=status, seed=5)]) == status
    with pytest.raises(ValueError):
        rollup(cells[:-1])
    with pytest.raises(ValueError):
        rollup(cells[:-1] + [cells[0]])
