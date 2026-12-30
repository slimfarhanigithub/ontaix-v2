"""Regression tests for the equal-budget print trial."""

import pytest

from trial import print_holdout as study


def test_same_questions_and_both_orders():
    jobs = study.schedule()
    assert len(jobs) == 120
    assert jobs[60:] == [dict(job, order="reverse") for job in reversed(jobs[:60])]
    for i in range(0, 60, 3):
        cluster = jobs[i : i + 3]
        assert len({j["question"] for j in cluster}) == 1
        assert {j["arm"] for j in cluster} == {"native", "langchain", "llamaindex"}


def reply_for(arm, sql):
    return {"proposal": {"answerable": True, "sql": sql, "missing": []}} if arm == "native" else {"sql": sql}


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
def test_verify_before_plan(arm):
    read = "SELECT count(*) FROM memory.ops.print_lines"
    jobs = study.schedule()

    def job(key):
        return next(j for j in jobs if j["arm"] == arm and j["id"] == key)

    seen = []
    assert study.proposal(job("U01"), reply_for(arm, read), seen.append) == {"failed": "unsupported_sql"}
    for query in [
        read + "_19793",
        "SELECT count(*),sum(sheets) FROM memory.ops.print_lines",
        "SELECT run_id FROM memory.ops.print_lines LIMIT 1",
    ]:
        assert "failed" in study.proposal(job("A01"), reply_for(arm, query), seen.append)
    assert seen == []
    assert study.proposal(job("A01"), reply_for(arm, read), seen.append) == {"sql": read}
    assert seen == [read]


def test_independent_answers():
    from trial.print_reference import reference, terms

    assert terms() == {"U01": "operator", "U02": "printer", "U03": "color", "U04": "customer"}
    answers = reference()
    assert len(answers) == 16
    assert all(len(v) == 3 and all(type(x) is int for x in v) for v in answers.values())


def test_independent_zero_and_half():
    from datetime import date

    from trial.press_math import direct
    from trial.press_sqlite import sqlite_answers

    day = date(2024, 2, 29)
    for answer in (direct, sqlite_answers):
        assert set(answer([]).values()) == {0}
        data = [(i, i, day, "P", 10, 8) for i in range(32)]
        assert answer([*data[:-1], (32, 32, day, "E", 4, 7)])["A15"] == 313
        assert answer([*data, (32, 31, day, "V", 1, 2)])["A16"] == 313


@pytest.mark.parametrize("arm", ["native", "langchain", "llamaindex"])
def test_correction_eligibility(arm):
    from trial.print_retry import eligible

    jobs = study.schedule()
    job = next(j for j in jobs if j["arm"] == arm)
    sql = "SELECT count(*) FROM memory.ops.print_lines a JOIN memory.ops.print_lines b ON a.run_id=b.run_id"
    assert eligible(job, reply_for(arm, sql))
    assert not eligible(dict(job, id="U03"), reply_for(arm, sql))
    assert not eligible(job, reply_for(arm, "SELECT count(*) FROM memory.ops.print_lines"))
    assert not eligible(job, {"failed": "unusable"})


def test_only_the_hint_changes():
    from trial.print_retry import FEEDBACK, HINT, schedule

    base = study.schedule()
    corrections = schedule()
    assert len(corrections) == 80
    for i, (left, right) in enumerate(zip(corrections[::2], corrections[1::2], strict=True)):
        assert left["origin"] == right["origin"]
        assert left["first_sha"] == right["first_sha"]
        assert [left["policy"], right["policy"]] == (
            ["plain", "guided"] if i % 2 == 0 else ["guided", "plain"]
        )
        for j in (left, right):
            prior = base[j["origin"]]
            assert j["id"].startswith("A")
            assert all(j[k] == prior[k] for k in ("arm", "id", "order"))
            expected = prior["question"] + " " + FEEDBACK
            assert j["question"] == expected + (" " + HINT if j["policy"] == "guided" else "")


def test_gain_gate():
    from trial.print_score import compare

    plain = [
        dict(arm="native", id=k, order=o, verdict="rejected")
        for k in ("A01", "A02")
        for o in ("forward", "reverse")
    ]
    guided = [dict(s, verdict="correct") for s in plain]
    assert compare(plain, guided)["advance"]
    assert not compare(plain[:2], guided[:2])["advance"]
    for harm in ("wrong_number", "shape", "false_refusal", "false_acceptance"):
        assert not compare(plain, [*guided[:3], dict(guided[-1], verdict=harm)])["advance"]
    assert not compare(guided, plain)["advance"]


def test_replay_rejects_modified_evidence(tmp_path, monkeypatch):
    from trial.print_retry import EVENTS, schedule

    for name in ("questions.json", "protocol.md", "events.jsonl"):
        (tmp_path / name).write_bytes((study.ROOT / name).read_bytes())
    monkeypatch.setattr(study, "ROOT", tmp_path)
    assert study.verified("events.jsonl", EVENTS)
    with (tmp_path / "events.jsonl").open("a", encoding="utf-8") as f:
        f.write(" ")
    with pytest.raises(ValueError):
        schedule()


def test_targeted_fractions():
    from trial.press_math import direct
    from trial.press_sqlite import sqlite_answers
    from trial.print_edges import CASES, edge_rows

    for seed, expected in CASES.items():
        lines = edge_rows(seed)
        assert len({line[0] for line in lines}) == len(lines)
        answers = direct(lines)
        assert answers == sqlite_answers(lines)
        assert answers["A15"] == answers["A16"] == expected
    with pytest.raises(ValueError):
        edge_rows(0)


def test_preserve_observations_and_costs():
    from trial.meter_order import ARMS
    from trial.print_score import combine, common_positions, compare, metrics, replay, verify_edges

    first, second, events = replay()
    assert events == 1000
    edge_events = set()
    assert len(verify_edges(first, edge_events)) == 24
    assert len(edge_events) == 108
    joint = common_positions(second)
    assert len(joint) == 11
    expected = [(11, 16, 25, 57, 8), (18, 23, 30, 52, 11), (17, 24, 28, 51, 11)]
    for arm, (original, plain, guided, calls, paired) in zip(ARMS, expected, strict=True):
        paths = []
        for policy, exact in zip(("first", "plain", "guided"), (original, plain, guided), strict=True):
            group = [s for s in combine(first, second, policy) if s["arm"] == arm]
            paths.append(group)
            report = metrics(group)
            assert report["calls"] == (40 if policy == "first" else calls)
            assert len(group) == 40 and report["counts"]["correct"] == exact
            assert not report["counts"].get("false_acceptance")
            assert report["counts"]["correct_gap"] == (6 if arm == "native" else 8)
        assert compare(paths[1], paths[2])["advance"]
        assert sum(s["verdict"] == "correct" for s in paths[2] if (s["id"], s["order"]) in joint) == paired
    bad = [dict(second[0], origin=999), *second[1:]]
    with pytest.raises(ValueError):
        combine(first, bad, second[0]["policy"])
