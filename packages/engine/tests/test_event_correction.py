"""A correction must follow a particular original native rejection."""

from __future__ import annotations

from collections import Counter

import pytest

from trial import event_correction as study
from trial.station_order import HINT


def test_identical_first_draft_and_feedback_in_every_pair() -> None:
    jobs = study.schedule()
    assert Counter(j["domain"] for j in jobs[::2]) == {"meters": 21, "stops": 8, "lockers": 15, "service": 12}
    assert len({(j["domain"], j["origin"]) for j in jobs}) == 56
    for i, (a, b) in enumerate(zip(jobs[::2], jobs[1::2], strict=True)):
        assert a["arm"] == ("ranked" if i % 2 else "native")
        assert dict(a, arm=b["arm"]) == b and a["arm"] != b["arm"]
        plain, ranked = sorted((a, b), key=lambda j: j["arm"])
        left, right = study.native_body(plain), study.native_body(ranked)
        assert left["messages"][0]["content"] + "\n\n" + HINT == right["messages"][0]["content"]
        user = left["messages"][1]["content"]
        assert user == right["messages"][1]["content"]
        assert plain["first"]["sql"].strip().rstrip(";") in user
        assert "is not an approved relationship" in user
        assert plain["id"] not in user and plain["id"].startswith("A")


def test_a_substituted_first_draft_or_question_cannot_trigger_a_correction() -> None:
    job = study.schedule()[0]
    with pytest.raises(ValueError):
        study.native_body(dict(job, question="Different question"))
    with pytest.raises(ValueError):
        study.native_body(
            dict(job, first={"answerable": True, "sql": "SELECT COUNT(*) FROM memory.ops.readings"})
        )


def test_another_blocked_link_cannot_be_planned_and_a_refusal_is_distinct() -> None:
    jobs = study.schedule()

    def no(sql: str) -> str:
        pytest.fail("No plan allowed.")

    for j in (jobs[0], jobs[-1]):
        draft = study.proposal(j, {"proposal": j["first"]}, no)
        assert draft == {"failed": "rejected"}
        refused = study.proposal(j, {"proposal": {"answerable": False, "missing": ["Technician"]}}, no)
        assert refused == {"gap": ["Technician"]}


@pytest.mark.parametrize("domain", ["meters", "stops", "lockers", "service"])
def test_stress_populations_have_new_ties_and_agree_on_both_references(domain: str) -> None:
    from trial import correction_data as data

    for seed, size in zip(data.EXTRA, (13, 127), strict=True):
        ref = next(iter(data.fields(domain)))
        records = data.rows(domain, seed)[ref]
        assert len({r[0] for r in records}) == len(records)
        assert any(r[4] == 0 for r in records)
        assert len({r[1] for r in records}) >= size - 2
        assert any(n > 1 for n in Counter((r[1], r[2]) for r in records).values())
        result = data.reference(domain, seed)
        assert all(type(v) is int for v in result.values())
        assert all(job["id"] in result for job in study.schedule() if job["domain"] == domain)


def test_physical_fixture_audit_pairs_and_stress_observations() -> None:
    from trial import correction_score as score

    seen: set[str] = set()
    score.verify_setup(seen)
    assert len(seen) == 302
    outcomes = score.replay()
    assert len(outcomes) == 112
    for offer in outcomes:
        assert len(offer["expected"]) == len(offer["answers"]) == 5
        assert offer["arm"] in {"native", "ranked"}
    assert len({c["prompt_sha256"] for c in score.events()[::2]}) == 92
    for split in ("primary", "stress"):
        assert Counter(o[split] for o in outcomes if o["arm"] == "native") == {
            "correct": 28,
            "wrong_number": 1,
            "rejected": 20,
            "planner": 2,
            "false_refusal": 5,
        }
        assert Counter(o[split] for o in outcomes if o["arm"] == "ranked") == {"correct": 56}
    assert [sum(len(o["read_ms"]) for o in outcomes if o["arm"] == arm) for arm in ("native", "ranked")] == [
        145,
        280,
    ]
    assert score.cost(outcomes, "metrics") == pytest.approx(0.299920686882)
    assert score.continue_testing(outcomes)
    assert all(len(score.changes(outcomes, k)["gains"]) == 28 for k in ("primary", "stress"))
    # A single lost answer or wrong value must block progression, even with a large net gain.
    for arm, status, split, failure in (
        ("native", "correct", "stress", "rejected"),
        ("native", "correct", "primary", "planner"),
        ("native", "rejected", "primary", "wrong_number"),
        ("native", "planner", "stress", "shape"),
    ):
        i = next(i for i, s in enumerate(outcomes) if s["arm"] == arm and s[split] == status)
        changed = list(outcomes)
        changed[i ^ 1] = dict(changed[i ^ 1], **{split: failure})
        assert not score.continue_testing(changed)
    # Check the precise lower bound and extra refusals without changing the historical sample.
    candidates = [
        i for i, s in enumerate(outcomes) if s["arm"] == "ranked" and outcomes[i ^ 1]["primary"] == "rejected"
    ]
    for gain in (4, 5):
        partial = list(outcomes)
        for i, s in enumerate(outcomes):
            if s["arm"] == "ranked" and i not in candidates[:gain]:
                partial[i] = dict(s, primary=outcomes[i ^ 1]["primary"])
        assert score.continue_testing(partial) == (gain == 5)
        partial[candidates[-1]] = dict(partial[candidates[-1]], primary="false_refusal")
        assert not score.continue_testing(partial)
    with pytest.raises(ValueError):
        score.continue_testing(outcomes[1:] + outcomes[:1])


def test_a_substituted_prior_or_seed_cannot_be_scored(monkeypatch: pytest.MonkeyPatch) -> None:
    from trial import correction_score as score

    events = score.events()
    events[0]["origin"] += 1
    with monkeypatch.context() as patch:
        patch.setattr(score, "events", lambda: events)
        with pytest.raises(ValueError):
            score.replay()
    setup = score.observations()[0]
    with pytest.raises(ValueError):
        score.confirm(setup, "meters", 31607, set(), False)
