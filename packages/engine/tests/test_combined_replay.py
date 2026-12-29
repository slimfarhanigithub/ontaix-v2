"""The registered comparison must keep every input and isolated supplement separate."""

import pytest

from trial import combined_replay as compare
from trial.end_to_end import schedule


def test_transfer_inputs_match_registered_jobs_and_all_independent_answers():
    bank, gaps = compare.inputs()
    assert len(schedule(bank)) == 90
    assert set(gaps) == {"38", "39", "40"}
    scored = compare.targets(False)
    extra = compare.targets(True)
    assert len(scored) == 72 and len(extra) == 60
    assert all(type(a) is int and a == b for a, b in (scored | extra).values())
    assert len({(d, s) for d, _, s in extra}) == 15
    for d, expected in [(38, [12, 2, 1, 3]), (39, [27, 68, 3, 46]), (40, [23, 1, 2, 47])]:
        assert [extra[d, i, 10][0] for i in range(4)] == expected


def test_forged_hash_rejected_even_for_a_failed_dispatch():
    bank, _ = compare.inputs()
    jobs = schedule(bank)
    pins = compare.manifest()
    failed = [
        {k: j[k] for k in ("arm", "domain", "repeat", "index")}
        | dict(
            job=compare._sha(compare.compact(j)),
            request=h,
            kind="error",
            attempted=None,
            error="lost_in_flight",
            missing=[],
            sql=None,
            route="general",
        )
        for j, h in zip(jobs, pins["order"], strict=True)
    ]
    compare.verify_requests(bank, failed)
    failed[0]["request"] = "0" * 64
    with pytest.raises(ValueError):
        compare.verify_requests(bank, failed)


def test_question_level_pairs_keep_both_wrong_separate_from_both_right():
    from trial.end_replay import audit

    scored, _ = audit()
    result = compare.pairs(scored["cases"])
    assert result["langchain"] == dict(native_only=2, peer_only=3, both=3, neither=7)
    assert result["llamaindex"] == dict(native_only=1, peer_only=3, both=4, neither=7)
    assert result["haystack"] == result["pydantic_ai"] == dict(native_only=0, peer_only=2, both=5, neither=8)
    with pytest.raises(ValueError):
        compare.pairs(scored["cases"] + [scored["cases"][0]])
    with pytest.raises(ValueError):
        compare.pairs(scored["cases"][1:])


def test_audit_includes_every_first_attempt_and_all_separate_supplements():
    primary, extra = compare.audit()
    cases = primary["cases"]
    assert len(cases) == 90 and sum(not row["repeat"] for row in cases) == 75
    assert len(compare.pairs(cases)) == 4
    first = [r for r in cases if r["index"] != 4 and not r["repeat"] and r["kind"] == "sql"]
    assert len(extra["cells"]) == 5 * len(first)
    assert {r["seed"] for r in extra["cells"]} == {6, 7, 8, 9, 10}
    assert primary["events"] > primary["actual_reads"] * 3 and extra["events"] > 0


def test_reordered_or_reused_observations_cannot_change_results():
    import json

    from trial.end_score import replay

    events = list(map(json.loads, (compare.ROOT / "controls.jsonl").read_text(encoding="utf-8").splitlines()))
    records = list(
        map(json.loads, (compare.ROOT / "decisions.jsonl").read_text(encoding="utf-8").splitlines())
    )
    bank, gaps = compare.inputs()
    answers = compare.targets(False)
    primary = events[: compare.PRIMARY_END]
    for changed in ([primary[0], primary[1], primary[3], primary[2], *primary[4:]], [*primary, primary[-1]]):
        with pytest.raises((ValueError, StopIteration, KeyError)):
            replay(bank, records, gaps, answers, changed)
