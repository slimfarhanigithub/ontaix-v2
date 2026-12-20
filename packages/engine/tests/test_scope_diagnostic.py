"""Technical failure evidence retains coarse stage names, never failed text."""

import pytest

from ontaix_engine.models.draft import DraftRefused
from trial import scope_diagnostic as probe
from trial import scope_release as release


@pytest.mark.parametrize(
    ("candidate", "sent", "stage"),
    [
        (None, False, "response"),
        ("SELECT hidden FROM memory.ops.depot", False, "release"),
        ("SELECT p.note FROM memory.ops.depot p", False, "shape"),
        ("SELECT count(*) FROM depot", False, "physical"),
        ("SELECT count(*) FROM memory.ops.depot", True, "plan"),
    ],
)
@pytest.mark.parametrize("reason", ["no valid query after 1 attempt", "no valid query after 1 attempts"])
def test_failure_reason_does_not_expose_sql_or_diagnostics(
    candidate: str | None, sent: bool, stage: str, reason: str
) -> None:
    refused = DraftRefused(engine="native", reason=reason, failed=True)
    assert probe.classify(refused, candidate, release.catalogs("depot")[0], sent) == stage


def test_a_failed_planner_does_not_identify_a_business_gap() -> None:
    refused = DraftRefused(engine="native", reason="the query plan could not be validated", failed=True)
    catalog = release.catalogs("depot")[0]
    assert probe.classify(refused, "SELECT count(*) FROM memory.ops.depot", catalog, True) == "plan failure"
    assert (
        probe.classify(
            refused.model_copy(update={"reason": "unusable drafting response"}), None, catalog, False
        )
        == "response"
    )
    with pytest.raises(ValueError):
        probe.classify(refused.model_copy(update={"failed": False}), None, catalog, False)


def test_repeat_observations_are_separate_and_fully_scored() -> None:
    data = probe.load()
    summary = probe.audit(data)
    assert len(data["observations"]) == 36
    assert summary["native"] == {"correct": 17, "shape": 1}
    assert summary["native_candidate"] == {"correct": 15, "plan": 3}
    assert sum(len(row["times"]) for row in data["observations"]) == 192
    assert sum(len(row["extra"]) for row in data["observations"]) == 113


@pytest.mark.parametrize(
    "change", ["order", "prompt", "stage", "text", "read", "extra", "type", "plan", "value", "rule"]
)
def test_failed_text_and_unsupported_measurements_cannot_enter_the_probe(change: str) -> None:
    data = probe.load()
    rows = data["observations"]
    failed = next(r for r in rows if "stage" in r)
    ok = next(r for r in rows if r["extra"])
    if change == "order":
        rows.reverse()
    elif change == "prompt":
        ok["prompt_sha256"] = "0" * 64
    elif change == "stage":
        failed["stage"] = "unreviewed details"
    elif change == "text":
        failed["sql"] = "SELECT 1"
    elif change == "read":
        failed["times"] = [[1, 0]]
    elif change == "extra":
        ok["extra"].pop()
    elif change == "type":
        ok["answers"][0] = False
    elif change == "plan":
        ok["times"][0][0] = 0
    elif change == "value":
        ok["answers"][0] = -1
    else:
        data["protocol"].pop()
    with pytest.raises(ValueError):
        probe.audit(data)
