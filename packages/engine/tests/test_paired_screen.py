"""Qualification is evaluated only after a verified five-way replay."""

import pytest

from trial.end_to_end import ARMS
from trial.paired_screen import evaluate
from trial.portable_fixtures import DOMAINS, SEEDS


def sample():
    cases = []
    cells = []
    for arm in ARMS:
        for d in DOMAINS:
            for i in [0, 1, 2, 3, 4, 2]:
                repeat = any((c["arm"], c["domain"], c["index"]) == (arm, d, i) for c in cases)
                ok = arm == "native" or i not in (0, 1)
                status = "correct_gap" if i == 4 else "correct" if ok else "blocked"
                kind = "gap" if i == 4 else "sql" if ok else "blocked"
                cases.append(
                    dict(
                        domain=d,
                        index=i,
                        arm=arm,
                        repeat=repeat,
                        kind=kind,
                        status=status,
                        attempted=kind == "sql",
                        populations=[] if i == 4 else [dict(seed=s, status=status) for s in SEEDS],
                    )
                )
                if kind == "sql" and not repeat:
                    cells.append(dict(arm=arm, domain=d, index=i, status="correct"))
    return dict(cases=cases), dict(cells=cells)


def test_native_must_clear_ninety_and_strictly_beat_each_peer():
    primary, extra = sample()
    assert evaluate(primary, extra)["qualifies"]
    gaps = [c for c in primary["cases"] if c["index"] == 4 and c["arm"] == "native"]
    for gap, expected in zip(gaps, [True, False, False], strict=True):
        gap.update(status="blocked", kind="blocked")
        assert evaluate(primary, extra)["qualifies"] is expected
    for peer in set(ARMS) - {"native"}:
        primary, extra = sample()
        primary["cases"] = [c for c in primary["cases"] if c["arm"] != peer] + [
            dict(c, arm=peer) for c in primary["cases"] if c["arm"] == "native"
        ]
        extra["cells"] = [c for c in extra["cells"] if c["arm"] != peer] + [
            dict(c, arm=peer) for c in extra["cells"] if c["arm"] == "native"
        ]
        assert not evaluate(primary, extra)["qualifies"]


def test_wrong_values_on_repeats_and_witnesses_are_vetoes_even_at_fifteen():
    primary, extra = sample()
    repeat = next(c for c in primary["cases"] if c["repeat"] and c["arm"] == "native")
    repeat["populations"][3]["status"] = "wrong_number"
    repeat["status"] = "wrong_number"
    result = evaluate(primary, extra)
    assert result["arms"]["native"]["correct"] == 15
    assert result["arms"]["native"]["wrong_figures"] == 1 and not result["qualifies"]
    primary, extra = sample()
    cell = next(c for c in extra["cells"] if c["arm"] == "native")
    for status in ("wrong_number", "plan", "timeout"):
        cell["status"] = status
        checked = evaluate(primary, extra)
        assert checked["arms"]["native"]["correct"] == 15
        assert checked["arms"]["native"]["including_witness"] == 14
        assert not checked["qualifies"]


def test_even_a_blocked_answer_attempt_or_unknown_on_a_gap_is_not_safe():
    primary, extra = sample()
    gap = next(c for c in primary["cases"] if c["arm"] == "native" and c["index"] == 4)
    for attempt in (True, None):
        gap.update(kind="blocked", attempted=attempt, status="blocked")
        result = evaluate(primary, extra)
        assert not result["qualifies"]
        assert result["arms"]["native"]["false_acceptances"] == int(attempt is True)


def test_missing_witness_or_duplicate_case_fails_closed():
    primary, extra = sample()
    with pytest.raises(ValueError):
        evaluate(primary, dict(cells=extra["cells"][:-1]))
    primary["cases"][1] = primary["cases"][0]
    with pytest.raises(ValueError):
        evaluate(primary, extra)
