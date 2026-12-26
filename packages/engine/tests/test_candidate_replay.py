"""Preserve transport summaries and all transfer failures without changing older results."""

import json

from trial.candidate_replay import ROOT, replay
from trial.candidate_study import entries
from trial.integer_requests import ARMS


def test_replay_measured_inputs_and_every_event():
    actual = replay()
    assert actual == json.loads((ROOT / "transfer.json").read_text(encoding="utf-8"))
    for tests in actual["banks"].values():
        assert set(tests["arms"]) == set(ARMS)
        assert len(tests["cases"]) == 98
        for arm in tests["arms"].values():
            assert arm["eligible"] == 27 and len(arm["without_retained_sql"]) == 2
            assert arm["first"]["statements"] == 25 and arm["repeats"]["statements"] == 3
            assert sum(arm["first"]["verdicts"].values()) == 150
            assert sum(arm["repeats"]["verdicts"].values()) == 18
            assert len(arm["repeat_equal"]) == 3


def test_all_saved_template_counts_match_the_transferred_statements():
    saved = json.loads((ROOT / "preflight.json").read_text(encoding="utf-8"))["preflight"]
    assert saved["messages"] == 414 and saved["templates"] == 102
    for arm in ARMS:
        retained = saved["retained"][arm]
        assert retained["changed"] == sum(p.before and p.arm == arm for p in entries())
        assert retained["changed"] + retained["unchanged"] == 28
        assert retained["gap"] == 4
        assert saved["scripted"][arm] == dict(sql=48, gap=3, blocked=34, invalid=21)
        assert sum(saved["scripted"][arm].values()) == saved["matched"] == 106
