from collections import Counter

import pytest


@pytest.mark.parametrize("domain", [24, 25])
def test_blind_views_omit_orphans_and_reconcile_costs(domain):
    from trial.blind_data import SEEDS, inputs, sources
    from trial.typed_reference import is_flag
    from trial.typed_requests import release

    for seed in SEEDS:
        raw = sources(domain, seed)
        register, attempts = raw[:2]
        valid = {row[0] for row in register}
        active = {row[1] for row in attempts}
        assert active - valid and valid - active
        expected = {row[0] for row in attempts if row[1] in valid}
        rows = inputs(domain, seed)
        assert len(rows) == len(expected) and {r[0] for r in rows} == expected
        assert all(is_flag(row[6], release(domain).definition) == row[8] for row in rows)
        assert len({(row[1], row[2]) for row in rows}) < len(rows)
        if domain == 25:
            charges = Counter()
            for attempt, amount in raw[2]:
                charges[attempt] += amount
            assert expected - set(charges)
            assert len(charges) < len(raw[2])
            assert all(charges[r[0]] == r[5] for r in rows)
        else:
            assert all(dict(register)[r[1]] == r[7] for r in rows)


def test_blind_release_scope_excludes_physical_tables():
    from trial.typed_reader import permits
    from trial.typed_requests import release

    for d in (24, 25):
        assert permits(d, f"SELECT count(*) FROM {release(d).table}")
        assert not permits(d, "SELECT count(*) FROM memory.ops.underlying")
        assert not permits(d, f"SELECT count(*) FROM {release(49 - d).table}")


def test_blind_first_requests_are_identical_to_guided_engine():
    from ontaix_engine.analytics.routing import ask
    from trial.blind_requests import native, schedule
    from trial.typed_requests import release

    jobs = schedule()
    assert len(jobs) == 208
    assert len({j["question"] for j in jobs}) == 52
    for i in range(0, len(jobs), 4):
        group = jobs[i : i + 4]
        assert {j["arm"] for j in group} == {"native", "guided", "langchain", "llamaindex"}
        assert len({j["question"] for j in group}) == 1
        job = next(j for j in group if j["arm"] == "guided")

        def capture(body, j=job):
            assert body == native(j)
            return '{"missing":"unknown"}'

        result = ask(job["question"], release(job["domain"]), "trial", [], capture, guided=True)
        assert result.route == "missing" and result.calls == 1


def test_all_blind_references_agree_and_missing_questions_never_reach_planning():
    from trial.blind_requests import schedule
    from trial.blind_truth import answers
    from trial.typed_reader import evaluate
    from trial.typed_requests import release

    def forbidden(sql):
        pytest.fail("A known unavailable fact reached planning")

    missing = 0
    for job in schedule():
        result = answers(job)
        if isinstance(result, list):
            assert len(result) == 3 and all(type(value) is int for value in result)
            continue
        missing += 1
        sql = "SELECT COUNT(*) FROM " + release(job["domain"]).table
        if job["arm"] == "guided":
            proposal = {"selection": {"mode": "rows", "measure": "events"}}
        elif job["arm"] == "native":
            proposal = {"proposal": {"answerable": True, "sql": sql, "missing": []}}
        else:
            proposal = {"sql": sql}
        assert evaluate(job, proposal, True, forbidden) == {"failed": "unsupported"}
    assert missing == 48


def test_blind_replay_requires_both_references_all_questions_and_unique_audits():
    from trial.blind_score import replay, report

    scores, events = replay(peers=False)
    assert len(scores) == 208
    results = report(scores, events)
    assert len(results["paths"]) == 4
    for counts in results["paths"].values():
        assert counts["supported"] == 40
        assert counts["unsupported"] == 12
        assert sum(counts["verdicts"].values()) == 52
        assert counts["read_ms"]["count"] % 3 == 0


def test_additional_rows_witness_direction_grain_and_notes():
    from trial.blind_truth import compare

    stops = [
        (2, 1, "2024-06-01", "E", 4, -1, None, "Docks", True),
        (1, 1, "2024-06-01", "B", 3, 5, "ok", "Docks", False),
        (3, 2, "2024-06-01", "E", 6, 0, None, "Ridge", True),
        (4, 3, "2024-06-01", "E", 2, 1, None, "Orchard", True),
    ]
    values = compare(24, stops)
    assert values[5] == 6  # A credit must not be counted as a free stop.
    assert values[6] == 1  # Both constant-zero figures need a positive control.
    assert values[17] == 1  # The lower ID on the same day is the blocked event.
    boundaries = [
        (1, 1, "2024-07-01", "B", 3, 5, None, "Docks", True),
        (2, 1, "2024-07-08", "E", 6, 9, None, "Docks", True),
        (3, 2, "2024-07-01", "B", 7, 5, None, "Ridge", True),
        (4, 2, "2024-07-09", "E", 9, 6, None, "Ridge", True),
    ]
    assert compare(24, boundaries)[24] == 1
    assert compare(24, stops)[24] == 0
    attempts = [
        (1, 1, "2024-06-01", "A", 10, 55, "HOLD", "Silver", True),
        (2, 1, "2024-06-01", "R", 10, 0, "HOLD", "Silver", True),
        (3, 1, "2024-06-01", "A", 8, 20, None, "Amber", False),
        (4, 1, "2024-06-01", "R", 8, 30, None, "Amber", False),
        (5, 1, "2024-06-01", "R", 5, 10, "HOLD", "Jade", True),
    ]
    values = compare(25, attempts)
    assert values[4] == 1  # Three holds are present but only one has accepted status.
    assert values[16] == 1  # Two qualifying studios, one manuscript/day.
    assert values[24] == 1  # All studios in one month with no damage.
