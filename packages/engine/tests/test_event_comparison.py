"""Audit event-ordering experiments without access to the model or any database."""

from datetime import date

import pytest

from trial import event_comparison as study
from trial import visit_holdout


def test_recorded_experiment_is_complete_and_preserves_every_miss() -> None:
    result = study.audit(study.load())
    assert len(result) == 10
    assert sum(r.total for r in result.values()) == 200
    for result_row in result.values():
        assert result_row.total == 20
        assert result_row.exact + result_row.wrong + result_row.unavailable + result_row.false_refusals == 16
        assert 0 <= result_row.terms <= result_row.declined <= 4


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "duplicate",
        "cross_set",
        "wrong_arm",
        "wrong_model",
        "wrong_value",
        "bad_count",
        "bool_value",
        "wrong_label",
        "mixed_reply",
        "extra_response",
        "foreign_sql",
        "missing_sql",
        "spoofed_plan",
        "bad_release",
        "wrong_prompt",
        "zero_tokens",
        "missing_gap",
    ],
)
def test_changed_observation_or_identity_cannot_inflate_the_report(change: str) -> None:
    run = study.load()
    rows = run["visits"]["rows"]
    row = next(r for r in rows if r["answers"] and r["verdict"] == "correct")
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[0] = rows[1].copy()
    elif change == "cross_set":
        run["machines"]["rows"] = rows
    elif change == "wrong_arm":
        row["arm"] = "outsider"
    elif change == "wrong_model":
        row["model"] = "unrecorded"
    elif change == "wrong_value":
        row["answers"][1] += 1
    elif change == "bad_count":
        row["answers"].pop()
    elif change == "bool_value":
        row["answers"][0] = True
    elif change == "wrong_label":
        row["verdict"] = "wrong_value"
    elif change == "mixed_reply":
        row["gap"] = ["missing"]
    elif change == "extra_response":
        row["unknown"] = "extra"
    elif change == "foreign_sql":
        row["sql"] = "SELECT COUNT(*) FROM memory.ops.machines"
    elif change == "missing_sql":
        del row["sql"]
    elif change == "spoofed_plan":
        row.update(answers=[], verdict="rejected_plan")
    elif change == "bad_release":
        run["visits"]["release"] = run["machines"]["release"]
    elif change == "wrong_prompt":
        run["candidate"] += "changed"
    elif change == "zero_tokens":
        row["output"] = 0
    elif change == "missing_gap":
        next(r for r in rows if "gap" in r)["gap"] = []
    with pytest.raises(ValueError):
        study.audit(run)


def test_outcomes_are_separate_for_each_pass_and_engine() -> None:
    result = study.audit(study.load())
    assert {pair: (r.exact, r.wrong, r.unavailable) for pair, r in result.items()} == {
        ("machines", "final"): (12, 1, 3),
        ("machines", "events"): (15, 0, 1),
        ("visits", "final"): (13, 0, 3),
        ("visits", "events"): (14, 0, 2),
        ("visits", "langchain"): (12, 2, 2),
        ("visits", "llamaindex"): (10, 3, 3),
        ("repeat", "final"): (13, 0, 3),
        ("repeat", "events"): (14, 0, 2),
        ("repeat", "langchain"): (10, 3, 3),
        ("repeat", "llamaindex"): (10, 4, 2),
    }
    assert all(r.terms == r.declined == 4 and not r.false_refusals for r in result.values())


def test_unmatched_missed_visit_exposes_a_coincidental_match(monkeypatch: pytest.MonkeyPatch) -> None:
    data = study.load()
    assert len(data["stress"]) == 19
    assert study.stress(data) == ["visits/langchain/A11"]
    assert data["stress"]["visits/langchain/A11"] == [42, 24, 31]
    seeds = study.SPLITS["visits"][1]
    truth = [visit_holdout.expected(seed) for seed in seeds]
    assert [gold["A11"] for gold in truth] == [41, 23, 30]
    base = visit_holdout.rows

    def with_unmatched_visit(seed: int) -> tuple[list[tuple], list[tuple]]:
        sites, visits = base(seed)
        assert all(r[0] != 88001 for r in sites)
        assert all(v[1] != 88001 for v in visits)
        visits.append((10001 + len(visits), 88001, date(2025, 1, 1), "M"))
        return sites, visits

    monkeypatch.setattr(visit_holdout, "rows", with_unmatched_visit)
    assert truth == [visit_holdout.expected(seed) for seed in seeds]
    assert study.stress(data) == ["visits/langchain/A11"]


def test_replay_does_not_accept_missing_or_relabelled_stress_values() -> None:
    data = study.load()
    data["stress"].pop("visits/langchain/A11")
    with pytest.raises(ValueError):
        study.stress(data)
    data["stress"]["visits/langchain/A11"] = [41, 23, 30]
    with pytest.raises(ValueError):
        study.audit(data)
