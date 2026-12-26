"""Cross-catalog event selection, with no network or database access during replay."""

from __future__ import annotations

from collections import Counter

import pytest

from trial import service_catalogs as study
from trial.meter_order import COMMON

JOIN = (
    "SELECT count(*) FROM memory.ops.visits v JOIN assets.ops.units u ON v.unit_id = u.unit_id "
    "WHERE u.region = 'Hill'"
)


def test_same_release_one_paragraph_and_no_rule_or_sample_values() -> None:
    jobs = study.schedule()
    assert len(jobs) == 128
    assert [dict(j, order="reverse") for j in reversed(jobs[:64])] == jobs[64:]
    context = study.context()
    assert "memory.ops.visits.unit_id = assets.ops.units.unit_id" in context
    for i in range(0, 64, 4):
        block = {j["arm"]: j for j in jobs[i : i + 4]}
        assert set(block) == set(study.ARMS)
        assert len({j["question"] for j in block.values()}) == 1
        a, b = (study.native_body(block[k]) for k in ("native", "ranked"))
        assert a["messages"][1] == b["messages"][1]
        assert a["messages"][0]["content"] + "\n\n" + study.HINT == b["messages"][0]["content"]
        for arm, j in block.items():
            if arm in {"native", "ranked"}:
                study.validate(j, study.native_body(j))
            else:
                peer = study.peer_job(j)
                assert peer["context"] == context
                assert peer["question"].startswith(j["question"] + " " + COMMON)
            assert j["id"] not in j["question"] and j["question"] not in context


def test_separated_populations_and_both_kinds_of_missing_relationships() -> None:
    sizes = set()
    for seed in study.SEEDS:
        units, visits = study.rows(seed)
        assert (units, visits) == study.rows(seed)
        sizes.add((len(units), len(visits)))
        ids = {u[0] for u in units}
        link = {v[1] for v in visits}
        assert len(ids) == len(units) and len({v[0] for v in visits}) == len(visits)
        assert ids - link and link - ids
        assert {v[3] for v in visits} == {"Passed", "Failed", "Pending"}
        assert min(v[4] for v in visits) == 0
        for region in ("Hill", "Coast"):
            group = {u[0] for u in units if u[1] == region}
            assert group - link
            counts = [Counter(v[2] for v in visits if v[1] == key) for key in group & link]
            assert any(len(c) == 1 and sum(c.values()) > 1 for c in counts)
            assert any(len(c) > 1 and c[min(c)] >= 2 and c[max(c)] >= 2 for c in counts)
    assert len(sizes) == 3


@pytest.mark.parametrize(
    "sql",
    [
        JOIN.replace("memory.ops", "ops"),
        JOIN.replace("assets.ops", "memory.ops"),
        JOIN.replace("assets.ops.units", "assets.ops.units_21089"),
        JOIN.replace("v.unit_id", "v.visit_id"),
        JOIN.replace("count(*)", "sum(v.duration)"),
        JOIN + "; SELECT 1",
        "DELETE FROM memory.ops.visits",
        JOIN.replace("u.unit_id", "u.unit_id + 0"),
    ],
)
def test_unapproved_sources_and_relationships_never_reach_planning(sql: str) -> None:
    assert not study.allowed(sql)
    job = dict(id="A01", arm="langchain")
    assert study.proposal(job, {"sql": sql}, lambda _: pytest.fail("unexpected plan")) == {"failed": "scope"}


def test_withhold_unsupported_even_when_the_sql_is_valid() -> None:
    assert study.allowed(JOIN)
    assert study.allowed("SELECT count(*) FROM assets.ops.units")
    for arm in study.ARMS:
        job = next(j for j in study.schedule() if j["arm"] == arm and j["id"] == "U01")
        reply = {"sql": JOIN}
        if arm in {"native", "ranked"}:
            reply = {"proposal": {"answerable": True, "sql": JOIN}}
        result = study.proposal(job, reply, lambda _: pytest.fail("withheld"))
        assert result == {"failed": "unsupported_sql"}


def test_question_packet_and_both_reference_calculations() -> None:
    from trial.service_score import reference, rules, select, sqlite_answers

    assert len(rules()) == 16
    for seed in study.SEEDS:
        values = reference(seed)
        assert len(values) == 14 and all(type(value) is int and value > 0 for value in values.values())
        units, visits = study.rows(seed)
        assert sqlite_answers(units[::-1], visits[::-1]) == values
        assert all(
            select(units[::-1], visits[::-1], rules()[key]) == amount for key, amount in values.items()
        )


def test_physical_load_audit_and_registered_join_counts() -> None:
    from trial.service_score import verify_setup

    seen: set[str] = set()
    verify_setup(seen)
    assert len(seen) == 101


def test_replay_rejects_an_incomplete_catalog_list() -> None:
    from trial.meter_score import verify_event
    from trial.postgres_load import _sha

    event = {
        "id": "a" * 64,
        "inputs": ["memory"],
        "sql": _sha(JOIN),
        "user": "native",
        "client": "t001-native",
        "group": ["trial"],
        "ns": 1,
        "state": "FINISHED",
        "error": None,
    }
    with pytest.raises(ValueError):
        verify_event(event, set(), JOIN, catalogs=("assets", "memory"))


def test_all_calls_match_the_frozen_release_after_installation() -> None:
    from trial.service_score import replay

    scores = replay()
    assert len(scores) == 128
    assert {s["arm"] for s in scores} == set(study.ARMS)
    for score in scores:
        assert len(score["answers"]) == 3
        assert len(score["expected"]) == (0 if score["id"].startswith("U") else 3)

    from trial.service_score import summary

    report = {arm: summary(scores, arm) for arm in study.ARMS}
    assert sum(r["reads"] for r in report.values()) == 294
    from trial.service_score import observations

    records = observations()
    for i, score in enumerate(scores):
        if score["verdict"] == "correct":
            for rec in records[i + 1 :: 129]:
                assert rec["audit"][-1]["inputs"] == ["assets", "memory"]
    assert sum(r["euros"] for r in report.values()) == pytest.approx(0.257704928636)
    for arm, r in report.items():
        assert r["verdicts"]["correct_gap"] == 4
        assert r["ordered"] == ([1, 1] if arm == "native" else [8, 8])
        assert r["verdicts"]["correct"] == (14 if arm == "native" else 28)


def test_tampered_inputs_or_question_pairing_cannot_change_a_score(monkeypatch: pytest.MonkeyPatch) -> None:
    from trial import service_score as score

    records = score.observations()
    call = next(r for r in records if "sql" in r.get("draft", {}))
    assert call["audit"][-1]["inputs"] == ["assets", "memory"]
    call["audit"][-1]["inputs"] = ["memory"]
    with monkeypatch.context() as patch:
        patch.setattr(score, "observations", lambda: records)
        with pytest.raises(ValueError):
            score.replay()
    calls = score.events()
    calls[0]["id"] = "U02"
    monkeypatch.setattr(score, "events", lambda: calls)
    with pytest.raises(ValueError):
        score.replay()


def test_reference_does_not_count_orphans_or_multiple_visits_as_multiple_units() -> None:
    from datetime import date

    from trial.service_score import rules, select, sqlite_answers

    day = date(2025, 9, 3)
    units = [(1, "Coast"), (2, "Hill"), (3, "Coast"), (4, "Hill")]
    visits = [
        (22, 1, day, "Failed", 70),
        (12, 1, day, "Passed", 2),
        (33, 2, day, "Pending", 99),
        (66, 5, day, "Pending", 9),
    ]
    expected = sqlite_answers(units, visits)
    assert [expected[f"A{i:02}"] for i in range(1, 15)] == [0, 1, 0, 1, 70, 99, 2, 0, 0, 0, 99, 0, 1, 2]
    assert expected == {k: select(units, visits, rule) for k, rule in rules().items() if k.startswith("A")}
