"""An offline T-001 replay must never attribute measurements to another run or question."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.drafting_reference import reference_data
from trial import common, metric_context, questions, rescore, run_drafting, trino_source, truth


@pytest.fixture
def reference(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Exercise the question builder with small counts, plant totals and two missing concepts."""
    doc = reference_data()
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
    rows[0].update(
        run_error=None,
        sql="SELECT COUNT(*) FROM orders",
        in_release_catalog=True,
        executed_by_engine=False,
        figure="7",
    )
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


def _add_context(doc: dict[str, Any]) -> None:
    for m in doc["metrics"]:
        m.update(
            name=f"Business measure {m['id'][-1]}",
            definition="Quantity on receipt.",
            excludes="Rows with no target date.",
            unit="percent",
            query="SELECT hidden_field FROM withheld",
            uses=["withheld.hidden_field"],
        )


def _preview(
    engine: str, selected: list[str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> dict[str, Any]:
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", engine, "--preview-metric-context", *selected])
    with pytest.raises(SystemExit) as stopped:
        run_drafting.prepare_run()
    assert stopped.value.code == 0
    return json.loads(capsys.readouterr().out)


def test_preview_is_offline_and_both_engines_share_the_complete_input(
    reference: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _add_context(reference)
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    marker = tmp_path / "run_label"
    marker.write_text("before", encoding="utf-8")
    outputs = [_preview(engine, [], monkeypatch, capsys) for engine in ("native", "nvidia")]
    assert outputs[0] == outputs[1]
    assert marker.read_text(encoding="utf-8") == "before"
    preview = outputs[0]
    assert set(preview) == {"input_sha256", "questions"}
    assert len(preview["questions"]) == 15
    assert all(set(row) == {"id", "text"} for row in preview["questions"])
    digest = preview["input_sha256"]
    assert len(digest) == 64
    for engine in ("native", "nvidia"):
        monkeypatch.setattr(sys, "argv", ["trial.run_drafting", engine, "--metric-context", digest])
        args, label, _, planned = run_drafting.prepare_run()
        assert label == f"drafting-{engine}-metrics-{digest[:12]}"
        assert args.metric_context == digest
        assert marker.read_text(encoding="utf-8").strip() == label
        assert [{"id": q.id, "text": q.text} for q in planned] == preview["questions"]
        for raw, q in zip(questions.build(reference), planned, strict=True):
            assert q.id == raw.id and q.text.startswith(raw.text + "\n")
            assert (q.expected, q.kind, q.origin) == (raw.expected, raw.kind, raw.origin)
            assert "Rows with no target date." in q.text
            assert "hidden_field" not in q.text


@pytest.mark.parametrize(
    "change",
    ["metric", "selection", "data", "release", "label", "blank", "duplicate", "absent", "invalid", "scoring"],
)
def test_changed_input_does_not_start_or_relabel_a_context_run(
    reference: dict[str, Any],
    change: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _add_context(reference)
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    selection = ["--only", "Q04", "Q05"]
    preview = _preview("native", selection, monkeypatch, capsys)
    assert [row["id"] for row in preview["questions"]] == ["Q04", "Q05"]
    digest = preview["input_sha256"]
    if change == "metric":
        reference["metrics"][0]["excludes"] = "Another exclusion."
    elif change == "selection":
        selection.pop()
    elif change == "data":
        reference["generator"]["data_sha256"] = "b" * 64
    elif change == "release":
        reference["reference_model"]["concepts"][0]["key"] = ["another_key"]
    elif change == "label":
        monkeypatch.setenv("T001_KEEP_LABEL", "1")
    elif change == "blank":
        reference["metrics"][0]["definition"] = "  "
    elif change == "absent":
        reference["metrics"].pop()
    elif change == "scoring":
        reference["metrics"][0]["values"][0]["value"] = "34.5"
    elif change == "invalid":
        reference["metrics"][0]["definition"] = ["forbidden"]
    elif change == "duplicate":
        reference["metrics"].append(dict(reference["metrics"][0]))
    marker = tmp_path / "run_label"
    marker.write_text("another-run", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", "nvidia", "--metric-context", digest, *selection])
    with pytest.raises(SystemExit) as stopped:
        run_drafting.prepare_run()
    assert stopped.value.code == 2
    assert marker.read_text(encoding="utf-8") == "another-run"


@pytest.mark.parametrize("engine", ["native", "nvidia"])
def test_full_context_run_preserves_the_original_report_even_when_the_provider_fails(
    reference: dict[str, Any],
    engine: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _add_context(reference)
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.setattr(common, "REPO", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    saved = common.write_result(f"drafting-{engine}", _drafting(reference, f"drafting-{engine}"))
    original = saved.read_bytes()
    digest = _preview(engine, [], monkeypatch, capsys)["input_sha256"]
    label = f"drafting-{engine}-metrics-{digest[:12]}"
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", engine, "--metric-context", digest])

    def unavailable(client: httpx.Client, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        raise httpx.ConnectError("unavailable", request=request)

    monkeypatch.setattr(trino_source.TrinoMetadataSource, "tables", lambda self, refs: [])
    monkeypatch.setattr(httpx.Client, "send", unavailable)
    run_drafting.main()
    assert saved.read_bytes() == original
    report = json.loads((tmp_path / ".engine" / "partial" / f"{label}.json").read_text(encoding="utf-8"))
    assert report["run"] == label
    assert report["input_sha256"] == digest
    assert report["questions"] == len(report["rows"]) == 15
    assert report["correct"] == 0
    assert all(row["run_error"] and "Rows with no target date." in row["question"] for row in report["rows"])


def test_preview_keeps_the_scoring_key_private_and_detects_changes(reference: dict[str, Any]) -> None:
    _add_context(reference)
    question = questions.build(reference)[3]
    original, digest = metric_context.prepare(reference, [question])
    for changed in (
        replace(question, origin="not_for_the_engine"),
        replace(question, kind="count"),
        replace(question, expected=Decimal("93712.45")),
    ):
        planned, new_digest = metric_context.prepare(reference, [changed])
        assert new_digest != digest
        assert (
            metric_context.preview(planned, new_digest)["questions"]
            == metric_context.preview(original, digest)["questions"]
        )


@pytest.mark.parametrize("value", [None, Decimal("NaN"), Decimal("-Infinity"), Decimal("Infinity")])
def test_bad_expected_numbers_do_not_produce_a_comparison_fingerprint(
    reference: dict[str, Any], value: Decimal | None
) -> None:
    _add_context(reference)
    question = questions.build(reference)[3]
    with pytest.raises(ValueError):
        metric_context.prepare(reference, [replace(question, expected=value)])
    with pytest.raises(ValueError):
        metric_context.prepare(reference, [replace(question, kind="refuse")])


def test_missing_trial_file_stops_the_preview_with_setup_instructions(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unavailable() -> dict[str, Any]:
        raise FileNotFoundError("sensitive path")

    monkeypatch.setattr(truth, "load", unavailable)
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", "native", "--preview-metric-context"])
    with pytest.raises(SystemExit) as stopped:
        run_drafting.main()
    assert stopped.value.code == 2
    error = capsys.readouterr().err
    assert ".engine/refdata-out/truth.json" in error and "sensitive path" not in error


def test_a_historical_join_without_a_target_cannot_be_rescored_in_place(
    reference: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    name = "discovery-native"
    payload = {
        "run": name,
        "engine": "native",
        "truth_data_sha256": reference["generator"]["data_sha256"],
        "result": {
            "engine": "native",
            "defects": [
                {
                    "kind": "orphans",
                    "count": 7,
                    "table": {"source": "fin", "schema_name": "dbo", "table": "invoice_line"},
                    "column": "invoice_id",
                    "detail": "some records refer to no invoice",
                }
            ],
        },
    }
    path = common.write_result(name, payload)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="join target"):
        _replay(monkeypatch, name)
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    "extra",
    [
        '"executed_by_engine": true, "figure": "7"',
        '"figure": "17", "figure": "7"',
        '"figure": 6.99999999999999999',
        '"figure": 1e500',
        '"figure": NaN',
    ],
)
def test_ambiguous_stored_evidence_stops_the_entire_batch_before_writing(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, extra: str
) -> None:
    first = common.write_result("drafting-native", _drafting(reference))
    other = common.write_result("drafting-nvidia", _drafting(reference, "drafting-nvidia"))
    text = other.read_text(encoding="utf-8")
    assert text.count('"figure": "7"') == 1
    other.write_text(text.replace('"figure": "7"', extra), encoding="utf-8")
    before = [first.read_bytes(), other.read_bytes()]
    with pytest.raises(ValueError, match="drafting-nvidia"):
        _replay(monkeypatch, "drafting-native", "drafting-nvidia")
    assert [first.read_bytes(), other.read_bytes()] == before


@pytest.mark.parametrize("section", ["states", "rules", "metrics", "slices", "gaps"])
def test_ambiguous_reference_cannot_silently_change_the_scoring_key(
    reference: dict[str, Any], section: str
) -> None:
    if section == "states":
        rows = reference["states"]["purchase_order"]["states"]
    elif section == "slices":
        rows = reference["metrics"][0]["values"]
    else:
        rows = reference[section]
    rows.append(dict(rows[0]))
    with pytest.raises(ValueError):
        questions.build(reference)


@pytest.mark.parametrize(
    ("section", "invalid"),
    [
        ("states", True),
        ("rules", -2),
        ("rates", "NaN"),
        ("rates", "1_2.5"),
        ("rates", "100.01"),
        ("rates", "95.45"),
        ("counts", "3.5"),
        ("amounts", "Infinity"),
    ],
)
def test_malformed_reference_does_not_authorize_an_answer(
    reference: dict[str, Any], section: str, invalid: object
) -> None:
    if section == "states":
        reference["states"]["purchase_order"]["states"][0]["records"] = invalid
    elif section == "rules":
        reference["rules"][0]["as_of"]["matches"] = invalid
    else:
        index = {"rates": 0, "amounts": 1, "counts": 2}[section]
        reference["metrics"][index]["values"][0]["value"] = invalid
    with pytest.raises(ValueError):
        questions.build(reference)


@pytest.mark.parametrize(
    "sql", ["SELECT count(*) FROM withheld", "SELECT count(*) FROM orders JOIN deliveries ON true"]
)
def test_rescore_checks_the_catalog_before_writing_either_report(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, sql: str
) -> None:
    first = common.write_result("drafting-native", _drafting(reference))
    second = _drafting(reference, "drafting-nvidia")
    second["rows"][0]["sql"] = sql
    other = common.write_result("drafting-nvidia", second)
    before = first.read_bytes(), other.read_bytes()
    with pytest.raises(ValueError, match="Q01") as error:
        _replay(monkeypatch, "drafting-native", "drafting-nvidia")
    assert "SELECT" not in str(error.value) and "withheld" not in str(error.value)
    assert (first.read_bytes(), other.read_bytes()) == before


@pytest.mark.parametrize(
    "change",
    [
        {"in_release_catalog": 1},
        {"catalog_errors": ["outside"]},
        {"drafts_outside_release_catalog": 1},
        {"drafts_outside_release_catalog": False},
    ],
)
def test_rescore_does_not_transfer_conflicting_catalog_evidence(
    reference: dict[str, Any], monkeypatch: pytest.MonkeyPatch, change: dict[str, Any]
) -> None:
    payload = _drafting(reference)
    if "drafts_outside_release_catalog" in change:
        payload.update(change)
    else:
        payload["rows"][0].update(change)
    path = common.write_result("drafting-native", payload)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        _replay(monkeypatch, "drafting-native")
    assert path.read_bytes() == before


@pytest.mark.parametrize("engine", ["native", "nvidia"])
@pytest.mark.parametrize("preview", [False, True])
@pytest.mark.parametrize(
    ("source", "table"),
    [("unlisted", "purchasing.private_marker"), ("erp", "unlisted.private_marker"), ("fin", "logistics.box")],
)
def test_a_fresh_run_checks_every_binding_before_changing_the_label_or_contacting_an_engine(
    reference: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    engine: str,
    preview: bool,
    source: str,
    table: str,
) -> None:
    _add_context(reference)
    bindings = reference["reference_model"]["concepts"]
    bindings.append(dict(bindings[0], concept="Other", source=source, table=table))
    marker = tmp_path / "run_label"
    marker.write_text("before", encoding="utf-8")
    monkeypatch.setattr(common, "LOGS", tmp_path)
    monkeypatch.delenv("T001_KEEP_LABEL", raising=False)
    args = ["--preview-metric-context"] if preview else []
    monkeypatch.setattr(sys, "argv", ["trial.run_drafting", engine, *args])
    monkeypatch.setattr(common, "native_engine", lambda source: pytest.fail("contacted native"))
    monkeypatch.setattr(common, "nvidia_engine", lambda: pytest.fail("contacted NVIDIA"))
    with pytest.raises(SystemExit) as stopped:
        run_drafting.main()
    output = capsys.readouterr()
    assert stopped.value.code == 2 and not output.out
    assert "private_marker" not in output.err and "release" in output.err
    assert marker.read_text(encoding="utf-8") == "before"
