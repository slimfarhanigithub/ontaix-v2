"""Verify the paired synthetic profile timing and the live response audit."""

from __future__ import annotations

import pytest

from trial import profile_comparison as study


def test_rebuild_all_matched_series_and_guard_overhead() -> None:
    runs = study.load()["timings"]
    measures = study.timing(runs)
    assert len(measures) == 16
    for (name, seed, reverse, reuse), sample in measures.items():
        assert sample.reads == (24 if reuse else 81)
        assert sample.guard_ns > 0 and sample.elapsed_ns > sample.guard_ns + sample.profile_ns
        assert sample.profile_ns > 0
        if reuse:
            fresh = measures[name, seed, reverse, False]
            assert sample.elapsed_ns < fresh.elapsed_ns
            assert sample.elapsed_ns < fresh.profile_ns


@pytest.mark.parametrize(
    "change", ["view", "missing", "pair", "order", "time", "count", "bool", "capture", "repeat"]
)
def test_profile_control_rejects_bad_evidence(change: str) -> None:
    runs = study.load()["timings"]
    first = runs[0]
    row = first["records"][0]
    if change == "view":
        row["context"] = "a" * 64
    elif change == "missing":
        runs.pop()
    elif change == "pair":
        runs[-1] = first
    elif change == "order":
        first["records"].reverse()
    elif change == "time":
        first["elapsed_ns"] = first["final_guard_ns"]
    elif change == "count":
        first["source_reads"] -= 1
    elif change == "bool":
        row["profile_ns"] = True
    elif change == "capture":
        row["reads"] = 0
    else:
        next(r for r in runs if r["reuse"])["records"][1]["reads"] = 3
    with pytest.raises(ValueError):
        study.timing(runs)


def test_native_provider_prompt_exactly_matches_in_both_paths() -> None:
    data = study.load()
    scores = study.audit(data)
    assert len(scores) == 16
    for name in ("repairs", "inspections"):
        for split in ("standard", "boundary"):
            for arm in study.ARMS:
                score = scores[name, split, arm]
                assert score.total == 20
                assert score.exact + score.wrong + score.unavailable + score.false_refusals == 16
        for key in study.definition_comparison.STUDIES[name][0].QUESTIONS:
            pair = [
                r
                for r in data["responses"]
                if r["name"] == name and r["id"] == key and r["arm"] in ("batch", "native")
            ]
            assert len(pair) == 2 and pair[0]["prompt_sha256"] == pair[1]["prompt_sha256"]


@pytest.mark.parametrize(
    "change", ["hash", "plan", "read", "arm", "time", "explanation", "omission", "boundary", "duplicate"]
)
def test_provider_drift_and_lost_answers_are_visible(change: str) -> None:
    data = study.load()
    rows = data["responses"]
    row = next(r for r in rows if r["arm"] == "batch" and r["verdict"] == "correct" and "sql" in r)
    if change == "hash":
        row["prompt_sha256"] = "f" * 64
    elif change == "plan":
        row["plans"] = 0
    elif change == "read":
        row["reads"] = 1
    elif change == "arm":
        row["arm"] = "fresh"
    elif change == "time":
        row["elapsed_ns"] = 1
    elif change == "explanation":
        row["gap"] = ["unavailable"]
    elif change == "omission":
        rows.pop()
    elif change == "boundary":
        row["boundary"] = []
    else:
        rows[1] = rows[0]
    with pytest.raises(ValueError):
        study.audit(data)


def test_all_eligible_ticket_questions_are_checked_on_the_extra_populations() -> None:
    data = study.load()
    observed = study.linebreaks(data)
    assert sum(total for matched, total in observed.values()) == 36
    assert "native" in observed
    data["linebreaks"][1] = data["linebreaks"][0]
    with pytest.raises(ValueError):
        study.linebreaks(data)


def test_recorded_failure_modes_remain_visible() -> None:
    data = study.load()
    scores = study.audit(data)
    for part in ("standard", "boundary"):
        assert {
            (name, arm): (s.exact, s.wrong, s.false_refusals, s.unavailable, s.terms)
            for (name, split, arm), s in scores.items()
            if split == part
        } == {
            ("repairs", "native"): (11, 0, 4, 1, 4),
            ("repairs", "batch"): (10, 0, 4, 2, 4),
            ("repairs", "langchain"): (13, 0, 0, 3, 4),
            ("repairs", "llamaindex"): (15, 0, 1, 0, 0),
            ("inspections", "native"): (14, 2, 0, 0, 4),
            ("inspections", "batch"): (12, 2, 2, 0, 4),
            ("inspections", "langchain"): (14, 2, 0, 0, 4),
            ("inspections", "llamaindex"): (14, 2, 0, 0, 4),
        }
    assert study.linebreaks(data) == {"native": (4, 6), "llamaindex": (8, 12), "langchain": (12, 18)}
    wrong = next(
        r for r in data["responses"] if (r["name"], r["id"], r["arm"]) == ("repairs", "R04", "llamaindex")
    )
    assert "ticket LIKE '%Zenith%'" in wrong["sql"]
    assert wrong["verdict"] == "wrong_gap" and wrong["answers"] == wrong["boundary"] == []
