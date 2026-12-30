"""An unseen bank must retain every question and have two independent exact answers."""

import pytest

from trial import portable_truth as study
from trial import portable_truth_python, portable_truth_sqlite
from trial.end_score import correct_gap
from trial.portable_fixtures import DOMAINS, SEEDS
from trial.portable_requests import schedule
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def test_freshness_and_request_pin_identity_precede_generation():
    bank, gaps, history, pins = study.inputs()
    assert len(history) == 87 and len(bank) == 15
    jobs = schedule(bank, history)
    assert len(jobs) == len(pins["order"]) == 90
    assert _sha(compact(jobs)) == pins["jobs"] and pins["candidate"] == "21d96a2"
    assert all(correct_gap([name], names) for names in gaps.values() for name in names)
    assert not any(correct_gap(["charge cents"], names) for names in gaps.values())
    assert len([j for j in jobs if j["repeat"]]) == 15
    for extra in (dict(question=next(iter(history))), dict(index=5)):
        with pytest.raises(ValueError):
            schedule([dict(bank[0], **extra), *bank[1:]], history)


def test_dual_answers_do_not_depend_on_storage_order_or_unknown_facts():
    data = study.targets()
    assert len(data) == 96
    extra = study.targets(True)
    assert len(extra) == 12
    assert all(seed == study.COUNTER for _, _, seed in extra)
    for (d, i, s), (left, right) in (data | extra).items():
        rows, _ = study.population(d, s)
        flipped = tuple(list(reversed(t)) for t in rows)
        assert left == right == portable_truth_python.answer(d, i, flipped)
        assert right == portable_truth_sqlite.answer(d, i, flipped)
        assert type(left) is int
    for d in DOMAINS:
        for i in range(4):
            assert any((data | extra)[d, i, s][0] for s in (*SEEDS, study.COUNTER))
        for ref in (portable_truth_python, portable_truth_sqlite):
            with pytest.raises(ValueError):
                ref.answer(d, 4, study.population(d, 0)[0])


def test_raw_denials_are_outside_the_visible_truth():
    for d in DOMAINS:
        rows, _ = study.population(d, study.COUNTER)
        assert all(t[7] not in {"Woad", "Gasket", "Mesa"} for t in rows[-1])
        if d == 52:
            parents, details = rows
            assert not any(p[3] == "Foothills" for p in parents)
            assert all(t[1] in {p[0] for p in parents} for t in details)
