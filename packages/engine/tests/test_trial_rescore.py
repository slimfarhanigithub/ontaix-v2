"""An offline T-001 replay must never attribute measurements to another run or question."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from trial import common, questions, rescore, run_drafting, truth


@pytest.fixture
def reference(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Exercise the question builder with small counts, plant totals and two missing concepts."""
    doc = {
        "generator": {"data_sha256": "a" * 64},
        "states": {
            "purchase_order": {"states": [{"state": "Confirmed", "records": 7}]},
            "inbound_delivery": {"states": [{"state": "Arrived", "records": 3}]},
        },
        "rules": [
            {"id": key, "as_of": {"matches": count}}
            for count, key in enumerate(("R01", "R07", "R08", "R09", "R11", "R12"))
        ],
        "metrics": [
            {
                "id": key,
                "values": [{"month": "2026-10", "plant": plant, "value": "3"} for plant in (None, "P300")],
            }
            for key in ("M01", "M03", "M04", "M08")
        ],
        "gaps": [{"concept": name, "why": "absent"} for name in ("Payment", "Penalty claim")],
    }
    monkeypatch.setattr(common, "RESULTS", tmp_path)
    monkeypatch.setattr(truth, "load", lambda: doc)
    return doc


def _drafting(reference: dict[str, Any], name: str = "drafting-native") -> dict[str, Any]:
    rows = [
        {
            "id": q.id,
            "question": q.text,
            "kind": q.kind,
            "origin": q.origin,
            "expected": "previous",
            "run_error": "No answer",
            "correct": False,
        }
        for q in questions.build(reference)
    ]
    rows[0].update(run_error=None, sql="SELECT COUNT(*) FROM orders", in_release_catalog=True, figure="7")
    return {
        "run": name,
        "engine": "native" if name.endswith("-native") else "nvidia-auto-ontology",
        "truth_data_sha256": reference["generator"]["data_sha256"],
        "questions": len(rows),
        "rows": rows,
    }


def _replay(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    monkeypatch.setattr(sys, "argv", ["trial.rescore", *names])
    rescore.main()


def test_same_data_replays_only_the_expected_side(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _drafting(reference)
    path = common.write_result("drafting-native", result)
    _replay(monkeypatch, "drafting-native")
    updated = json.loads(path.read_text(encoding="utf-8"))
    assert updated["truth_data_sha256"] == result["truth_data_sha256"]
    assert updated["correct"] == 1
    assert updated["rows"][0] == {**result["rows"][0], "expected": "7", "correct": True}
    assert updated["rescored"]


@pytest.mark.parametrize("name", ["drafting-native", "discovery-native"])
@pytest.mark.parametrize("digest", ["b" * 64, None, ""])
def test_a_different_or_missing_reference_fingerprint_preserves_the_original(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, name: str, digest: str | None
) -> None:
    result = _drafting(reference, name)
    result["truth_data_sha256"] = digest
    if name.startswith("discovery"):
        result["result"] = {"engine": "native"}
    path = common.write_result(name, result)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="fingerprint"):
        _replay(monkeypatch, name)
    assert path.read_bytes() == before


@pytest.mark.parametrize("key", ["question", "kind", "origin"])
def test_a_reused_id_does_not_transfer_an_answer_to_a_different_question(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    result = _drafting(reference)
    result["rows"][0][key] = "changed"
    path = common.write_result("drafting-native", result)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="Q01"):
        _replay(monkeypatch, "drafting-native")
    assert path.read_bytes() == before


@pytest.mark.parametrize("change", ["duplicate", "omitted", "unknown", "total", "engine", "run"])
def test_the_whole_batch_is_checked_before_any_score_is_written(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    first = common.write_result("drafting-native", _drafting(reference))
    second = _drafting(reference, "drafting-nvidia")
    if change == "duplicate":
        second["rows"][1] = second["rows"][0]
    elif change == "omitted":
        second["rows"].pop()
        second["questions"] -= 1
    elif change == "unknown":
        second["rows"][0]["id"] = "Q100"
    elif change == "total":
        second["questions"] += 1
    elif change == "engine":
        second["engine"] = "native"
    else:
        second["run"] = "discovery-nvidia"
    other = common.write_result("drafting-nvidia", second)
    before = [first.read_bytes(), other.read_bytes()]
    with pytest.raises(ValueError, match="drafting-nvidia"):
        _replay(monkeypatch, "drafting-native", "drafting-nvidia")
    assert [first.read_bytes(), other.read_bytes()] == before


def test_a_partial_run_cannot_replace_the_complete_drafting_report(
    reference: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(common, "REPO", tmp_path)
    full = _drafting(reference)
    canonical = common.write_result("drafting-native", full)
    before = canonical.read_bytes()
    sample = {**full, "questions": 1, "rows": full["rows"][:1]}
    partial = common.write_result("drafting-native", sample, partial=True)
    assert canonical.read_bytes() == before
    assert partial == tmp_path / ".engine" / "partial" / "drafting-native.json"
    assert json.loads(partial.read_text(encoding="utf-8")) == sample


def test_a_discovery_result_cannot_change_engines(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    result = {
        "run": "discovery-native",
        "engine": "native",
        "truth_data_sha256": reference["generator"]["data_sha256"],
        "result": {"engine": "nvidia-auto-ontology"},
    }
    path = common.write_result("discovery-native", result)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="discovery-native"):
        _replay(monkeypatch, "discovery-native")
    assert path.read_bytes() == before


def test_a_malformed_fingerprint_cannot_match_itself(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    reference["generator"]["data_sha256"] = "unavailable"
    path = common.write_result("drafting-native", _drafting(reference))
    before = path.read_bytes()
    with pytest.raises(ValueError, match="fingerprint"):
        _replay(monkeypatch, "drafting-native")
    assert path.read_bytes() == before


@pytest.mark.parametrize("engine", ["native", "nvidia"])
def test_a_partial_cli_run_has_its_own_log_and_evidence_label(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, engine: str
) -> None:
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", engine, "--only", "Q08"])
    args, label, _, planned = run_drafting.prepare_run()
    assert args.only == ["Q08"]
    assert [q.id for q in planned] == ["Q08"]
    assert label == f"drafting-{engine}-partial"
    assert (tmp_path / "run_label").read_text(encoding="utf-8").strip() == label


@pytest.mark.parametrize(
    "only,keep", [([], False), (["Q16"], False), (["Q01", "Q16"], False), (["Q01"], True)]
)
def test_invalid_partial_run_cannot_relabel_the_active_trial(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, only: list[str], keep: bool
) -> None:
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.setenv("T001_KEEP_LABEL", "1" if keep else "")
    marker = tmp_path / "run_label"
    marker.write_text("discovery-native", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", "native", "--only", *only])
    with pytest.raises(SystemExit) as exc:
        run_drafting.prepare_run()
    assert exc.value.code == 2
    assert marker.read_text(encoding="utf-8") == "discovery-native"


def test_a_complete_run_keeps_the_trial_label_and_all_questions(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", "native"])
    args, label, _, planned = run_drafting.prepare_run()
    assert args.only is None
    assert planned == questions.build(reference)
    assert label == "drafting-native"
    assert (tmp_path / "run_label").read_text(encoding="utf-8").strip() == label
