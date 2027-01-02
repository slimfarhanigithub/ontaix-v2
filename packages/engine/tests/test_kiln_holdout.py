"""Checks on the independent kiln comparison, without model or database services."""

from __future__ import annotations

from collections import Counter

import pytest

from trial import kiln_holdout as kiln
from trial.kiln_data import SEEDS, SIZES, rows
from trial.station_order import HINT


def test_new_data_include_ties_zeroes_and_uneven_histories() -> None:
    ids: set[int] = set()
    for seed, n in zip(SEEDS, SIZES, strict=True):
        data = rows(seed)
        assert not ids.intersection(r[0] for r in data)
        assert len({r[0] for r in data}) == len(data)
        ids.update(r[0] for r in data)
        counts = Counter(r[1] for r in data)
        assert len(counts) == n and min(counts.values()) == 1 and max(counts.values()) > 2
        assert any(n > 1 for n in Counter((r[1], r[2]) for r in data).values())
        assert any(r[4] == 0 for r in data) and any(r[5] == 0 for r in data)
        assert len(kiln.inputs(seed, kiln.REF)) == len(data)


def test_questions_are_rotated_in_both_orders_without_rules_or_answers() -> None:
    jobs = kiln.schedule()
    assert len(jobs) == 144
    for i, item in enumerate(jobs[:72]):
        assert item == dict(jobs[-1 - i], order="forward")
        assert item["arm"] == kiln.ARMS[(i // 4 + i % 4) % 4]
    for i in range(0, 72, 4):
        group = jobs[i : i + 4]
        assert len({g["question"] for g in group}) == 1
        left, right = [
            kiln.native_body(next(g for g in group if g["arm"] == arm)) for arm in ("native", "ranked")
        ]
        assert left["messages"][1] == right["messages"][1]
        assert left["messages"][0]["content"] + "\n\n" + HINT == right["messages"][0]["content"]
        for job in group:
            assert job["id"] not in left["messages"][1]["content"]


def test_unsupported_select_is_withheld_before_planning() -> None:
    def never(sql: str):
        pytest.fail("Unsupported questions must not be planned.")

    for j in kiln.schedule():
        if j["id"] != "U01":
            continue
        sql = "SELECT COUNT(*) FROM memory.ops.firings"
        reply = (
            {"proposal": {"answerable": True, "sql": sql}}
            if j["arm"] in {"native", "ranked"}
            else {"sql": sql}
        )
        assert kiln.proposal(j, reply, never) == {"failed": "unsupported_sql"}


def test_independent_references_detect_all_flipped_ids_and_dropped_rows() -> None:
    from trial.kiln_reference import coincidences, python_answers, reference, sqlite_answers, terms

    assert terms() == {"U01": "temperature", "U02": "duration", "U03": "operator", "U04": "model"}
    assert len(reference()) == 14
    assert coincidences() == {"id": [], "collapse": []}
    for seed in SEEDS:
        data = rows(seed)
        assert python_answers(list(reversed(data))) == sqlite_answers(data)


def test_same_rejection_and_question_only_second_instruction_differs() -> None:
    from trial import kiln_retry as retry

    jobs = retry.schedule()
    for i, (left, right) in enumerate(zip(jobs[::2], jobs[1::2], strict=True)):
        assert left["arm"] == ("native" if i % 2 == 0 else "ranked")
        assert left == dict(right, arm=left["arm"])
        assert left["id"].startswith("A")
        assert not kiln.allowed(left["first"]["sql"])
        a, b = [retry.native_body(j)["messages"] for j in sorted([left, right], key=lambda j: j["arm"])]
        assert a[1] == b[1]
        assert a[0]["content"] + "\n\n" + HINT == b[0]["content"]
        with pytest.raises(ValueError):
            retry.native_body(dict(left, first={"sql": "SELECT 1"}))
        with pytest.raises(ValueError):
            retry.native_body(dict(left, prompt="f" * 64))


@pytest.mark.parametrize(
    "table", ["assets.ops.firings", "memory.ops.firings_12473", "firings", "memory.ops.other"]
)
def test_resolve_only_the_exact_view(table: str) -> None:
    assert not kiln.allowed(f"SELECT count(*) FROM {table}")
    assert kiln.allowed("SELECT count(*) FROM memory.ops.firings")


def test_only_first_question_gains_in_both_passes_pass_the_first_gate() -> None:
    from trial.kiln_score import qualify

    sample = [
        dict(arm=arm, id=key, order=order, verdict="correct" if arm == "ranked" else "rejected")
        for key in ["A01", "A10"]
        for order in ["forward", "reverse"]
        for arm in ["native", "ranked"]
    ]
    assert qualify(sample, correction=False)
    assert qualify(sample, correction=True)
    sample[1]["verdict"] = "rejected"
    assert not qualify(sample, correction=False)
    assert qualify(sample, correction=True)
    sample[1]["verdict"] = "wrong_number"
    assert not qualify(sample, correction=True)
    sample[1]["verdict"] = "false_refusal"
    assert not qualify(sample, correction=True)
    sample[1]["verdict"] = "shape"
    assert not qualify(sample, correction=True)
    sample[0]["verdict"] = "correct"
    sample[1]["verdict"] = "rejected"
    assert not qualify(sample, correction=True)


def test_tampered_telemetry_and_extra_events_are_rejected() -> None:
    from copy import deepcopy

    from trial import kiln_score as score

    records = score.series("observed.jsonl", score.OBSERVED)
    calls = score.series("events.jsonl", score.retry.EVENTS)
    rec = next(r for r in records if "sql" in r.get("draft", {}))
    i = rec["index"]
    job = kiln.schedule()[i]
    reply = calls[i * 2 + 1]["reply"]
    score.verify_read(rec, job, reply, set(), False)
    for index, key, value in [
        (0, "sql", "a" * 64),
        (1, "user", "t001_setup"),
        (2, "inputs", []),
        (1, "id", rec["audit"][0]["id"]),
    ]:
        other = deepcopy(rec)
        other["audit"][index][key] = value
        with pytest.raises(ValueError):
            score.verify_read(other, job, reply, set(), False)
    with pytest.raises(ValueError):
        score.verify_read(dict(rec, audit=rec["audit"] * 2), job, reply, set(), False)
    with pytest.raises(ValueError):
        kiln.verified("events.jsonl", "0" * 64)


def test_all_kiln_outcomes_and_registered_decisions() -> None:
    from trial.kiln_score import metrics, paired, qualify, replay

    first, second, unique = replay()
    assert len(first) == 144 and len(second) == 34 and unique == 1009
    for arm, correct, kind in [
        ("native", 11, "rejected"),
        ("ranked", 23, "rejected"),
        ("langchain", 22, "scope"),
        ("llamaindex", 22, "scope"),
    ]:
        result = metrics(first, arm)
        assert result["counts"] == {"correct_gap": 8, "correct": correct, kind: 28 - correct}
        assert result["reads"] == 3 * correct
    assert paired(first)["loss"] == ["A10 reverse"]
    assert not qualify(first, correction=False)
    assert metrics(second, "native")["counts"] == {"correct": 9, "false_refusal": 6, "rejected": 2}
    assert metrics(second, "ranked")["counts"] == {"correct": 15, "false_refusal": 2}
    assert len(paired(second)["gain"]) == 6 and qualify(second, correction=True)
    assert {s["id"] for s in second if s["arm"] == "ranked" and s["verdict"] != "correct"} == {"A14"}
    assert {s["origin"] for s in second} == {
        i for i, s in enumerate(first) if s["arm"] == "native" and s["verdict"] == "rejected"
    }
