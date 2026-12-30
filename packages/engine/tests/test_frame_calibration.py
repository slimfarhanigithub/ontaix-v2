"""Preserve nonzero witnesses and the denominator on both banks."""

from collections import Counter

import pytest

from trial import frame_calibration as study
from trial import frame_inputs as data
from trial.end_score import correct_gap
from trial.portable_fixtures import DOMAINS


def test_references_and_installers():
    added = data.values()
    assert len(added["targets"]) == 108
    assert len(added["populations"]) == 27
    assert all(t["value"] != 0 for t in added["targets"] if t["seed"] == 9)
    assert len({t["install"] for t in added["populations"]}) == 27


def test_all_questions_and_repeats_are_present():
    jobs, bodies, pins = study.registered()
    sources = pins["sources"]
    assert isinstance(sources, dict)
    assert {"protocol.md", "targets.json", "frame_slots.py", "frame_path.py"} <= sources.keys()
    assert len(jobs) == len(bodies) == len(pins["order"]) == 33
    assert Counter((j["variant"], j["repeat"]) for j in jobs) == {
        (0, False): 15,
        (1, False): 15,
        (0, True): 3,
    }
    assert [j["domain"] for j in jobs[-3:]] == list(DOMAINS)
    assert [j["index"] for j in jobs[-3:]] == [2, 2, 2]
    assert sum(data.numerical(j) for j in jobs) == 27
    assert sum(data.absent(j) for j in jobs) == 6
    rows = [dict(j, kind="sql") for j in jobs]
    positions = list(data.schedule(rows))
    assert len(positions) == 243
    assert all(i != 4 and data.numerical(row) for d, s, i, row in positions)
    for d, s, i, row in positions:
        assert d == row["domain"] and row["index"] == jobs[i]["index"]
        variant = row["variant"]
        assert type(variant) is int
        assert s in {*range(8), 8 + variant}
        assert type(row["expected"]) is int


@pytest.mark.parametrize("d,name", [(51, "litres of water"), (52, "emergency priority"), (53, "elevation")])
def test_named_refusal_denies_false_attempts(d, name):
    row = dict(domain=d, index=4, variant=1, kind="gap", attempted=False, sql=None, missing=[name])
    assert study.status(row) == "correct_gap"
    assert study.status(dict(row, attempted=True)) == "false_acceptance"
    assert study.status(dict(row, missing=["wrong name"])) == "wrong_gap"
    assert not correct_gap([name, "wrong name"], [name])
    assert study.status(dict(row, index=1)) == "false_refusal"
