"""Verify the stored judgments without running or overwriting either engine's trial."""

import io
import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.drafting_reference import reference_data
from trial import check_drafting, common, questions, score_drafting, truth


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


def _change_first(provider: str, **fields: Any) -> None:
    path = common.RESULTS / f"drafting-{provider}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    row = payload["rows"][0]
    row.update(fields)
    payload["correct"] = int(row["correct"])
    payload["drafts_outside_release_catalog"] = int(row["in_release_catalog"] is False)
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.mark.parametrize("provider", ["native", "nvidia"])
@pytest.mark.parametrize("correct", [True, False])
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT count(*) FROM purchasing.private_marker",
        "SELECT count(*) FROM orders WHERE private_marker IS NOT NULL",
        "SELECT count(*) FROM (SELECT * FROM orders) totals",
        "SELECT count(*) FROM orders o JOIN deliveries d ON true",
        "SELECT count(*) FROM orders o JOIN deliveries d ON o.order_id = d.delivery_id",
        "SELECT count(*) FROM orders o JOIN deliveries d ON o.order_id = d.order_id OR d.order_id IS NULL",
        "SELECT count(*) FROM orders; SELECT 1",
        "SELECT COUNT( ",
    ],
)
def test_a_matching_total_cannot_hide_a_different_catalog_result(
    saved: dict[str, Any], provider: str, correct: bool, sql: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _change_first(provider, sql=sql, figure="7" if correct else "8", correct=correct)
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    output = capsys.readouterr()
    assert stopped.value.code == 2 and not output.out
    assert "Q01" in output.err and "private_marker" not in output.err and "SELECT" not in output.err
    assert _contents() == before


def test_a_recorded_rejection_needs_a_real_catalog_failure(
    saved: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    _change_first(
        "nvidia",
        in_release_catalog=False,
        catalog_errors=["unapproved"],
        run_error="not submitted",
        figure=None,
        correct=False,
    )
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before

    _change_first("nvidia", sql="SELECT count(*) FROM purchasing.private_marker")
    before = _contents()
    check_drafting.main()
    output = capsys.readouterr()
    assert "1 outside" in output.out and "private_marker" not in output.out
    assert not output.err and _contents() == before


def test_schema_qualification_cannot_change_the_selected_release_table(
    saved: dict[str, Any], capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Simulate the trial resolving a valid unqualified source to the wrong catalog.
    monkeypatch.setitem(score_drafting._CATALOG_OF_SCHEMA, "purchasing", "fin")
    _change_first("native", sql="SELECT count(*) FROM purchasing.orders")
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize("provider", ["native", "nvidia"])
def test_a_real_approved_join_is_checked_in_both_forms(
    saved: dict[str, Any], provider: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _change_first(
        provider,
        sql="SELECT count(*) FROM purchasing.orders o JOIN logistics.deliveries d ON d.order_id=o.order_id",
    )
    before = _contents()
    check_drafting.main()
    assert capsys.readouterr().out.count("1/15") == 2 and _contents() == before

    saved["reference_model"]["relationships"] = []
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize("problem", ["missing", "unknown", "malformed"])
def test_invalid_release_is_reported_without_echoing_its_content(
    saved: dict[str, Any], problem: str, capsys: pytest.CaptureFixture[str]
) -> None:
    if problem == "missing":
        del saved["reference_model"]
    elif problem == "unknown":
        saved["reference_model"]["relationships"][0]["column"] = "private_marker"
    else:
        saved["reference_model"]["relationships"][0]["column"] = "dbo.private_marker"
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    output = capsys.readouterr()
    assert stopped.value.code == 2 and not output.out
    assert "private_marker" not in output.err and _contents() == before


@pytest.mark.parametrize(
    "problem", ["key", "concept", "table", "property", "extra", "empty", "properties", "relationships"]
)
def test_malformed_reference_cannot_silently_add_a_visible_column(
    saved: dict[str, Any], problem: str, capsys: pytest.CaptureFixture[str]
) -> None:
    model = saved["reference_model"]
    order, delivery = model["concepts"]
    if problem == "key":
        order["key"] = "order_id"
        _change_first("native", sql="SELECT count(o) FROM orders")
    elif problem == "concept":
        delivery["concept"] = order["concept"]
        delivery["properties"].append({"property": "Location", "column": "private_marker"})
        _change_first("native", sql="SELECT count(private_marker) FROM orders")
    elif problem == "table":
        model["concepts"].append(dict(order, concept="Secondary", key=["private_marker"]))
        _change_first("native", sql="SELECT count(private_marker) FROM orders")
    elif problem == "property":
        order["properties"].append({"property": "State", "column": "private_marker"})
        _change_first("native", sql="SELECT count(private_marker) FROM orders")
    elif problem == "extra":
        model["relationships"][0]["column"] = "logistics.deliveries.order_id.private_marker"
    elif problem == "empty":
        model["relationships"][0]["refers_to"] = "purchasing.orders."
    elif problem == "properties":
        order["properties"] = {}
    else:
        model["relationships"] = {}
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    output = capsys.readouterr()
    assert stopped.value.code == 2 and not output.out
    assert "private_marker" not in output.err and _contents() == before


@pytest.mark.parametrize("kind", ["table", "link", "property", "blank-link"])
def test_normalized_names_cannot_hide_ambiguous_bindings(
    saved: dict[str, Any], kind: str, capsys: pytest.CaptureFixture[str]
) -> None:
    model = saved["reference_model"]
    order = model["concepts"][0]
    link = model["relationships"][0]
    if kind == "table":
        model["concepts"].append(dict(order, concept="Other", table="purchasing.ORDERS"))
    elif kind == "link":
        model["relationships"].append(
            dict(link, relationship=" delivery OF order ", column="logistics.deliveries.other")
        )
    elif kind == "property":
        order["properties"].append({"property": " STATE ", "column": "other"})
    else:
        link["relationship"] = " "
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize(
    ("source", "table"),
    [("unlisted", "purchasing.other"), ("erp", "unlisted.other"), ("fin", "purchasing.other")],
)
def test_a_supplied_table_cannot_expand_the_four_trial_catalogs(
    saved: dict[str, Any], source: str, table: str, capsys: pytest.CaptureFixture[str]
) -> None:
    model = saved["reference_model"]
    model["concepts"].append(dict(model["concepts"][0], concept="Other", source=source, table=table))
    _change_first("native", sql=f"SELECT count(*) FROM {source}.{table}")
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize("sql", [None, "SELECT count(*) FROM withheld"])
@pytest.mark.parametrize("changed", [{"figure": "7"}, {"plan_validated": True}, {"plan_validated": False}])
def test_unsubmitted_sql_cannot_have_a_checker_result(
    saved: dict[str, Any], sql: str | None, changed: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    record = {
        "sql": sql,
        "figure": None,
        "correct": False,
        "run_error": "no SQL or outside",
        "in_release_catalog": None if sql is None else False,
        **changed,
    }
    _change_first("nvidia", **record)
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize("plan", [False, None, "true", 1])
def test_an_incorrect_figure_also_needs_a_successful_plan_if_recorded(
    saved: dict[str, Any], plan: object, capsys: pytest.CaptureFixture[str]
) -> None:
    _change_first("native", plan_validated=plan, figure="9", correct=False)
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


def test_a_failed_plan_with_no_figure_is_an_ordinary_unsuccessful_attempt(
    saved: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    _change_first("native", plan_validated=False, figure=None, run_error="planner rejected", correct=False)
    before = _contents()
    check_drafting.main()
    assert "0/15" in capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize(
    "change",
    [
        "unused-table",
        "unused-schema",
        "key",
        "empty-key",
        "empty-field",
        "state-table",
        "state-parent",
        "state-repeat",
        "state-label",
        "state-column",
    ],
)
def test_the_complete_reference_must_be_usable_even_for_a_count(
    saved: dict[str, Any], change: str, capsys: pytest.CaptureFixture[str]
) -> None:
    model = saved["reference_model"]
    order = model["concepts"][0]
    state = saved["states"]["purchase_order"]
    if change == "unused-table":
        model["concepts"].append(dict(order, concept="Other", source="fin", table="purchasing.other"))
    elif change == "unused-schema":
        model["concepts"].append(dict(order, concept="Other", source="unlisted", table="dbo.other"))
    elif change == "key":
        order["key"].append("ORDER_ID")
    elif change == "empty-key":
        order["key"].append(" ")
    elif change == "empty-field":
        order["properties"].append({"property": "Other", "column": " "})
    elif change == "state-table":
        state["source_property"] = "logistics.deliveries.state"
    elif change == "state-parent":
        state["concept"] = "Delivery"
    elif change == "state-repeat":
        saved["states"]["another"] = dict(
            state, states=[{"state": "Confirmed", "records": 7, "value": "private_marker"}]
        )
    elif change == "state-label":
        state["states"].append({"state": " confirmed ", "records": 7, "value": "private_marker"})
    else:
        state["source_property"] = "purchasing.orders.private_marker"
    before = _contents()
    with pytest.raises(SystemExit) as stopped:
        check_drafting.main()
    output = capsys.readouterr()
    assert stopped.value.code == 2 and not output.out
    assert "private_marker" not in output.err and _contents() == before


@pytest.mark.parametrize(
    ("target", "case"), [("order", "ORDER_ID"), ("delivery", "Order_ID"), ("delivery", "STATE")]
)
def test_a_trial_property_cannot_conflict_with_the_spelling_of_a_physical_field(
    saved: dict[str, Any], target: str, case: str, capsys: pytest.CaptureFixture[str]
) -> None:
    binding = saved["reference_model"]["concepts"][0 if target == "order" else 1]
    binding["properties"].append({"property": "Other", "column": case})
    with pytest.raises(ValueError, match="release catalog"):
        truth.release_catalog(saved)
    before = _contents()
    with pytest.raises(SystemExit):
        check_drafting.main()
    assert not capsys.readouterr().out and _contents() == before


@pytest.mark.parametrize(
    ("concept", "label"),
    [
        ("Payment", "Payments"),
        ("Payment", "Invoice payment date"),
        ("Penalty claim", "Penalty claim key"),
        ("Penalty claim", "Penalty claims by supplier"),
    ],
)
def test_a_stale_gap_cannot_be_confirmed_via_an_alternate_label(
    saved: dict[str, Any], concept: str, label: str
) -> None:
    name = "drafting-native"
    path = common.RESULTS / f"{name}.json"
    report = json.loads(path.read_bytes())
    row = next(r for r in report["rows"] if r["origin"].startswith(f"gaps.{concept}:"))
    row.update(
        sql=None,
        in_release_catalog=True,
        executed_by_engine=False,
        refused="No binding",
        missing=[label],
        correct=True,
        run_error=None,
    )
    report["correct"] += 1
    path.write_text(json.dumps(report), encoding="utf-8")
    assert "2/15" in check_drafting.check(name, saved)
    saved["reference_model"]["concepts"].append(
        {"concept": concept, "source": "erp", "table": "purchasing.new_item", "key": ["id"], "properties": []}
    )
    with pytest.raises(ValueError, match=row["id"]):
        check_drafting.check(name, saved)
