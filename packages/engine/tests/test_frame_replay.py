"""An admitted proposal alone cannot pass the numerical screen."""

from copy import deepcopy

from trial import frame_replay as replay


def test_offline_results_match_the_registered_pass_rule():
    rows = replay.decisions()
    observed = replay.observations(rows)
    score = replay.evaluate(rows, observed)
    correct = set(observed["correct"])
    assert len(rows) == 33 and sum(not row["repeat"] for row in rows) == 30
    banks = []
    for offset in (0, 15):
        supported = [i for i in range(offset, offset + 15) if rows[i]["index"] < 4]
        gaps = [rows[i] for i in range(offset, offset + 15) if i not in supported]
        assert len(supported) == 12 and len(gaps) == 3
        banks.append(
            len(correct.intersection(supported)) >= 11
            and all(row["status"] == "correct_gap" and row["attempted"] is False for row in gaps)
        )
    expect = (
        all(banks)
        and {30, 31, 32} <= correct
        and all(c["verdict"] != "wrong_number" for c in observed["cells"])
    )
    assert score["advance"] is expect
    for pos, row in enumerate(rows):
        cells = [c for c in observed["cells"] if c["position"] == pos]
        if row["kind"] == "sql" and row["index"] < 4:
            assert len(cells) == 9
            assert {c["seed"] for c in cells} == {*range(8), 8 + int(row["variant"])}
        else:
            assert not cells
    bad = deepcopy(observed)
    bad["cells"][0]["verdict"] = "wrong_number"
    assert not replay.evaluate(rows, bad)["advance"]
    bad = deepcopy(observed)
    bad["correct"] = [pos for pos in correct if pos < 30]
    assert not replay.evaluate(rows, bad)["advance"]
    for result in (True, None):
        changed = deepcopy(rows)
        changed[4].update(attempted=result)
        assert not replay.evaluate(changed, observed)["advance"]
