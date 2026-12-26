"""Audit the new four-catalog run without contacting the provider or executing SQL."""

import hashlib
from copy import deepcopy

import pytest

from trial import native_repeat as study


def test_discovery_recovers_the_unlisted_mixed_type_join_without_credit_for_extra_findings() -> None:
    evidence = study.load()
    summary = study.discovery(evidence["discovery"], evidence["reference"])
    assert summary.concepts == 21 and summary.properties == 77 and summary.joins == 17
    assert summary.hits == summary.proposals == 98
    assert summary.exact == 6 and summary.meets_thresholds
    assert summary.ungraded == 109 and summary.other_tables == 97
    assert summary.unique_names == 96


@pytest.mark.parametrize(
    "change",
    [
        "engine",
        "scope",
        "truth",
        "supported",
        "precision",
        "targets",
        "planted",
        "wrong_parent",
        "unscored",
        "time",
    ],
)
def test_discovery_rejects_modified_identity_or_inconsistent_scores(change: str) -> None:
    evidence = study.load()
    d = evidence["discovery"]
    if change == "engine":
        d["result"]["engine"] = "other"
    elif change == "scope":
        d["scope_tables"] = 146
    elif change == "truth":
        d["truth_data_sha256"] = "0" * 64
    elif change == "supported":
        d["scores"]["supported"]["concepts"]["share"] = True
    elif change == "precision":
        d["scores"]["precision"]["concepts"]["proposed"] = 22
    elif change == "targets":
        link = next(f for f in d["result"]["defects"] if f["kind"] == "orphans" and f["count"] == 317)
        link["target"]["missing_targets"] = 317
    elif change == "planted":
        d["defects"][0]["reported_with_exact_count"] = 1
    elif change == "wrong_parent":
        d["result"]["properties"][0]["table"] = deepcopy(d["result"]["concepts"][-1]["table"])
        d["result"]["properties"][0]["column"] = "not_a_binding"
    elif change == "unscored":
        d["new_concepts_proposed"] -= 1
    else:
        d["seconds"] = -1
    with pytest.raises(ValueError):
        study.discovery(d, evidence["reference"])


def test_load_and_execution_evidence_agree_with_the_drafts() -> None:
    data = study.load()
    results = study.audit(data)
    assert set(results) == {"native", "langchain", "llamaindex"}
    assert all(r.total == 15 and r.correct + r.misses == 15 for r in results.values())
    assert all(r.calls >= r.total and r.eur > 0 and r.median_ms > 0 for r in results.values())
    assert results["native"].outside == 0
    assert all(r.calls == 15 for arm, r in results.items() if arm != "native")


@pytest.mark.parametrize(
    "change",
    [
        "context",
        "duplicate",
        "unplanned",
        "native_read",
        "false_pass",
        "missing",
        "wrong_amount",
        "cost",
        "foreign_catalog",
        "shape",
        "two_results",
    ],
)
def test_tampering_with_a_paired_trial_fails_closed(change: str) -> None:
    data = study.load()
    usage = data["usage"]
    statements = data["statements"]
    draft = data["drafting"]["rows"][0]
    if change == "context":
        next(r for r in usage if r["role"] == "llamaindex")["context_sha256"] = "a" * 64
    elif change == "duplicate":
        data["frameworks"].append(data["frameworks"][0])
    elif change == "unplanned":
        next(r for r in statements if r["action"] == "validate")["digest"] = "a" * 64
    elif change == "native_read":
        next(r for r in statements if r["user"] == "t001_check" and r["action"] == "read")["user"] = "native"
    elif change == "false_pass":
        draft["correct"] = 1
    elif change == "missing":
        data["frameworks"].pop()
    elif change == "wrong_amount":
        draft["figure"] = "999999999"
    elif change == "cost":
        usage[0]["eur"] = 0
    elif change == "foreign_catalog":
        statements[0]["catalogs"] = ["unreleased"]
    elif change == "shape":
        draft["sql"] = "SELECT * FROM erp.purchasing.po_header"
    else:
        statements.append(statements[0])
    with pytest.raises(ValueError):
        study.audit(data)


def test_preserve_first_measurement_and_report_rechecked_proposals_separately() -> None:
    data = study.load()
    summary = study.audit(data)
    assert {a: r.correct for a, r in summary.items()} == {"native": 12, "langchain": 12, "llamaindex": 13}
    assert {a: r.median_ms for a, r in summary.items()} == {
        "native": 2406,
        "langchain": 1688,
        "llamaindex": 1734,
    }
    assert len(data["executed"]) == len(data["recheck"]) == 37
    before = next(r for r in data["drafting"]["rows"] if r["id"] == "Q13")
    assert before["figure"] == "2959" and before["correct"] is False
    assert "CAST('1.02' AS DECIMAL)" in data["executed"]["native/Q13"]
    replay = data["recheck"]["native/Q13"]
    assert replay["figure"] == "1380" and replay["correct"] is True
    assert replay["sent"] == before["sql"] and "DECIMAL '1.02'" in replay["sent"]
    assert {k: v["value"] for k, v in data["diagnostics"].items()} == {
        "typed": 1380,
        "literal": 1380,
        "reserialized": 2959,
        "integer": 1380,
    }


@pytest.mark.parametrize("change", ["swap", "rounded", "wrong_score", "outside", "no_plan"])
def test_a_replay_cannot_replace_the_actual_checked_statement_or_judgment(change: str) -> None:
    data = study.load()
    replay = data["recheck"]["native/Q13"]
    if change == "swap":
        data["executed"]["native/Q13"] = replay["sent"]
    elif change == "rounded":
        replay["sent"] = data["executed"]["native/Q13"]
    elif change == "wrong_score":
        replay["correct"] = False
    elif change == "outside":
        replay["sent"] = "SELECT COUNT(*) FROM hidden.sales"
    else:
        replay["plan_validated"] = False
    with pytest.raises(ValueError):
        study.audit(data)


def test_workshop_does_not_decide_whether_white_space_counts_as_missing() -> None:
    evidence = study.load()
    assert study.receipt_checks(evidence) == (6, 0)
    assert len(evidence["receipts"]["before"]["population"]) == 12
    assert len(evidence["receipts"]["before"]["probes"]) == 4
    assert len(evidence["receipts"]["after"]["probes"]) == 3
    assert len(evidence["usage"]) == 84 and len(evidence["receipts"]["usage"]) == 6
    assert sum(study.price(r) for r in evidence["usage"]) == pytest.approx(0.409532454863)
    assert sum(study.price(r) for r in evidence["receipts"]["usage"]) == pytest.approx(0.041749781349)


def test_failed_plan_or_unrelated_predicate_cannot_earn_credit() -> None:
    data = study.load()
    data["receipts"]["after"]["probes"][1]["predicate"] = "true"
    with pytest.raises(ValueError):
        study.receipt_checks(data)


@pytest.mark.parametrize(
    "bad",
    [
        "native_result",
        "unrelated_plan",
        "empty_hash",
        "wall_bool",
        "wall_mismatch",
        "extra_plan",
        "unknown_source",
    ],
)
def test_profile_traffic_cannot_hide_a_draft_read_or_an_unrelated_validation(bad: str) -> None:
    data = study.load()
    rows = data["statements"]
    draft = next(r for r in data["drafting"]["rows"] if r["id"] == "Q13")
    digest = hashlib.sha256(draft["sql"].encode()).hexdigest()
    assert digest != hashlib.sha256(data["executed"]["native/Q13"].encode()).hexdigest()
    assert rows[0]["action"] == "validate" and rows[1]["action"] == "read"
    if bad == "native_result":
        rows[0]["digest"] = rows[1]["digest"] = digest
    elif bad == "unrelated_plan":
        next(r for r in rows if r["digest"] == digest and r["user"] == "native")["digest"] = "f" * 64
    elif bad == "empty_hash":
        rows[0]["digest"] = rows[1]["digest"] = ""
    elif bad == "wall_bool":
        rows[0]["wall_s"] = True
    elif bad == "wall_mismatch":
        rows[0]["wall_s"] = 0.0
    elif bad == "extra_plan":
        rows[1]["action"] = "validate"
    else:
        rows[1]["catalogs"] = []
    with pytest.raises(ValueError):
        study.audit(data)
