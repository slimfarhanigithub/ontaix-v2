"""Verify the stored judgments without running or overwriting either engine's trial."""

import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.drafting_reference import reference_data
from trial import check_drafting, common, questions, truth


@pytest.fixture
def saved(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    doc = reference_data()
    monkeypatch.setattr(common, "RESULTS", tmp_path)
    monkeypatch.setattr(truth, "load", lambda: doc)
    for provider, engine in (("native", "native"), ("nvidia", "nvidia-auto-ontology")):
        name = f"drafting-{provider}"
        rows = [
            {
                "id": q.id,
                "question": q.text,
                "kind": q.kind,
                "origin": q.origin,
                "expected": str(q.expected) if q.expected is not None else "refusal",
                "run_error": "No answer",
                "correct": False,
            }
            for q in questions.build(doc)
        ]
        rows[0].update(
            sql="SELECT COUNT(*) FROM orders",
            figure="7",
            correct=True,
            run_error=None,
            in_release_catalog=True,
            executed_by_engine=provider == "nvidia",
        )
        common.write_result(
            name,
            {
                "run": name,
                "engine": engine,
                "truth_data_sha256": "a" * 64,
                "questions": 15,
                "correct": 1,
                "drafts_outside_release_catalog": 0,
                "rows": rows,
            },
        )
    monkeypatch.setattr(common, "write_result", lambda *a, **kw: pytest.fail("tried to write a result"))
    monkeypatch.setattr(sys, "argv", ["trial.check_drafting"])
    return doc


def _contents() -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in common.RESULTS.iterdir()}


@pytest.mark.parametrize("stream", [True, False])
def test_check_compares_every_judgment_without_writing(
    stream: bool, saved: dict[str, Any], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    if stream:
        monkeypatch.setattr(sys, "argv", ["trial.check_drafting", "--stdin"])
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(saved)))
        monkeypatch.setattr(truth, "load", lambda: pytest.fail("expected the supplied reference"))
    before = _contents()
    check_drafting.main()
    output = capsys.readouterr().out
    assert "drafting-native" in output and "drafting-nvidia" in output
    assert output.count("1/15") == 2 and "SELECT" not in output
    assert _contents() == before


@pytest.mark.parametrize(
    "change",
    [
        "expected",
        "figure",
        "judgment",
        "same-total",
        "identity",
        "fingerprint",
        "correct",
        "drafts_outside_release_catalog",
        "questions",
        "invalid-row",
        "question-count-type",
    ],
)
def test_a_mismatch_stops_both_reports_even_if_totals_match(
    saved: dict[str, Any], change: str, capsys: pytest.CaptureFixture[str]
) -> None:
    path = common.RESULTS / "drafting-nvidia.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    row = payload["rows"][0]
    if change in {"expected", "figure"}:
        row[change] = "8"
    elif change == "judgment":
        row["correct"] = 1
    elif change == "same-total":
        row["correct"] = False
        payload["rows"][1]["correct"] = True
    elif change == "identity":
        row["id"] = "private-marker"
    elif change == "fingerprint":
        payload["truth_data_sha256"] = "b" * 64
    elif change == "invalid-row":
        payload["rows"][0] = "private-marker"
    elif change == "question-count-type":
        payload["questions"] = 15.0
    else:
        payload[change] = True
    path.write_text(json.dumps(payload), encoding="utf-8")
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    result = capsys.readouterr()
    assert stopped.value.code and not result.out and "private-marker" not in result.err
    assert _contents() == before


@pytest.mark.parametrize("corrupt", ["duplicate", "changed", "missing", "incomplete"])
def test_verify_rejects_bad_reference_before_reporting_success(
    saved: dict[str, Any], corrupt: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    raw = json.dumps(saved)
    if corrupt == "duplicate":
        raw = raw.replace('"records": 7', '"records": 8, "records": 7')
    elif corrupt == "changed":
        raw = raw.replace('"records": 7', '"records": 8')
    elif corrupt == "missing":
        raw = "{}"
    else:
        raw = raw[:-3]
    before = _contents()
    monkeypatch.setattr(sys, "argv", ["trial.check_drafting", "--stdin"])
    monkeypatch.setattr(sys, "stdin", io.StringIO(raw))
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    assert stopped.value.code and not capsys.readouterr().out
    assert _contents() == before


@pytest.mark.parametrize(
    "change",
    [
        {"in_release_catalog": None},
        {"in_release_catalog": "false"},
        {"in_release_catalog": 0},
        {"in_release_catalog": True, "catalog_errors": ["outside"]},
        {"executed_by_engine": None},
        {"executed_by_engine": 1},
    ],
)
def test_an_incorrect_answer_still_requires_a_valid_catalog_and_execution_record(
    saved: dict[str, Any], change: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    path = common.RESULTS / "drafting-native.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    row = dict(payload["rows"][0], figure="1", correct=False)
    payload["rows"][0] = {**row, **change}
    payload["correct"] = 0
    path.write_text(json.dumps(payload), encoding="utf-8")
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    assert stopped.value.code and not capsys.readouterr().out
    assert _contents() == before
