"""Preserve first proposals and reproduce the trigger for each bounded correction."""

import hashlib

import pytest

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery
from tests.test_native_engine import FakeModel
from tests.test_verified_drafting import WithoutSamples
from trial import event_comparison, parcel_holdout
from trial import parcel_comparison as study


def test_retries_charge_both_calls_and_change_no_other_question() -> None:
    run = study.load()
    scores = study.audit(run)
    assert len(run["first"]) == 72 and len(run["retry"]) == 8
    for result in scores.values():
        assert result.total == 24 and result.terms == result.declined == 4
        assert result.false_refusals == 0
        assert result.exact + result.wrong + result.unavailable == 20
    first = [r for r in run["first"] if r["arm"] == "final"]
    for arm in ("events", "control"):
        second = [r for r in run["retry"] if r["arm"] == arm]
        combined = study.combine(first, second)
        assert len(combined) == 24
        assert sum(r["ms"] for r in combined) == sum(r["ms"] for r in first + second)
        assert scores[arm].estimated_eur == pytest.approx(
            scores["final"].estimated_eur
            + event_comparison.summarize(second, parcel_holdout.GAPS).estimated_eur
        )
        for one, two in zip(first, combined, strict=True):
            if not one.get("retryable"):
                assert one == two


@pytest.mark.parametrize("key", ["A13", "A14", "A15", "A18"])
def test_same_rejected_sql_and_same_feedback_for_both_variants(key: str) -> None:
    run = study.load()
    catalog = Catalog.model_validate(run["release"])
    source = WithoutSamples(list(catalog.tables), {})
    if key == "A14":
        source.plan_errors = ["simulated recorded plan rejection"]
    first = next(r for r in run["first"] if r["arm"] == "final" and r["id"] == key)
    retry = [r for r in run["retry"] if r["id"] == key]
    sql = next(r["sql"] for r in retry if r["arm"] == "events")
    model = FakeModel([first["feedback_source"], {"answerable": True, "sql": sql, "missing": []}])
    suffix = event_comparison.load()["suffix"]
    draft = create_engine(model, source, single_aggregate=True, max_attempts=2).draft_query(
        parcel_holdout.QUESTIONS[key] + " " + suffix, catalog
    )
    assert isinstance(draft, DraftedQuery) and draft.attempts == 2 and not draft.executed_by_engine
    assert {r["feedback_sha256"] for r in retry} == {hashlib.sha256(model.prompts[1].encode()).hexdigest()}
    assert source.planned == ([first["feedback_source"]["sql"], sql] if key == "A14" else [sql])


@pytest.mark.parametrize(
    "change",
    [
        "duplicate",
        "missing",
        "extra_retry",
        "switch",
        "feedback",
        "wrong_population",
        "injected_gap",
        "wrong_decline",
        "tamper",
        "usage",
        "protocol",
    ],
)
def test_changes_to_the_paired_experiment_are_detected(change: str) -> None:
    data = study.load()
    if change == "duplicate":
        data["first"][1] = data["first"][0]
    elif change == "missing":
        data["retry"].pop()
    elif change == "extra_retry":
        data["retry"].append(dict(data["retry"][0], id="A01"))
    elif change == "switch":
        data["retry"][0]["arm"] = "final"
    elif change == "feedback":
        data["retry"][0]["feedback_sha256"] = "0" * 64
    elif change == "wrong_population":
        data["seeds"][1] += 1
    elif change == "injected_gap":
        data["first"][0]["gap"] = ["capacity"]
    elif change == "wrong_decline":
        next(r for r in data["first"] if "gap" in r)["gap"] = ["an unrelated reason"]
    elif change == "tamper":
        next(r for r in data["first"] if r["answers"])["answers"][0] = True
    elif change == "usage":
        data["retry"][0]["ms"] = 0
    else:
        data["protocol"] += "change"
    with pytest.raises(ValueError):
        study.audit(data)


def test_preserve_first_scores_and_event_retry_regression() -> None:
    data = study.load()
    scores = study.audit(data)
    assert {arm: (r.exact, r.wrong, r.unavailable) for arm, r in scores.items()} == {
        "final": (16, 0, 4),
        "langchain": (20, 0, 0),
        "llamaindex": (18, 1, 1),
        "control": (18, 0, 2),
        "events": (19, 1, 0),
    }
    assert study.boundary(data) == (27, 27)
    assert data["excluded_dispatches"] == {"A13": ["final", "langchain", "llamaindex"]}
    failure = next(r for r in data["retry"] if r["arm"] == "events" and r["id"] == "A15")
    assert failure["answers"] == [43025, 37850, 41900] and failure["verdict"] == "wrong_value"
    assert [parcel_holdout.expected(seed)["A15"] for seed in study.SEEDS] == [46450, 34975, 61425]


def test_boundary_data_cannot_substitute_repeated_measurements() -> None:
    data = study.load()
    data["boundary"][1] = data["boundary"][0]
    with pytest.raises(ValueError):
        study.boundary(data)


@pytest.mark.parametrize("key", ["A05", "A19", "A20"])
def test_real_rounded_rates_pass_without_second_request(key: str) -> None:
    data = study.load()
    catalog = Catalog.model_validate(data["release"])
    source = WithoutSamples(list(catalog.tables), {})
    row = next(r for r in data["first"] if r["arm"] == "final" and r["id"] == key)
    sql = row["sql"]
    assert "FLOOR(" in sql.upper() and row["verdict"] == "correct"
    model = FakeModel([{"answerable": True, "sql": sql, "missing": []}])
    draft = create_engine(model, source, single_aggregate=True, max_attempts=1).draft_query(
        parcel_holdout.QUESTIONS[key], catalog
    )
    assert isinstance(draft, DraftedQuery) and draft.attempts == 1 and not draft.executed_by_engine
    assert source.planned == [sql] and len(model.prompts) == 1
