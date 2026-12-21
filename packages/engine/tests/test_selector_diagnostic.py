"""A withheld selector proposal and a correct business operation have different meanings."""

from trial.framework_compare import payload
from trial.selector_diagnostic import diagnose, evaluate, jobs
from trial.suggestion_catalog import compact


def test_withholding_everything_earns_no_numerical_credit():
    def decline(body):
        return dict(elapsed_ns=1, reply=payload(compact({"choice": "skip"})))

    records = [diagnose(j["domain"], j["question"], decline) for j in jobs()]
    results = evaluate(records)
    assert sum(r["status"] == "unanswered" for r in results) == 8
    assert sum(r["status"] == "withheld" for r in results) == 2
    assert all(r["sql"] is None for r in results)


def test_wrong_operation_never_matches_the_requested_meaning():
    def wrong(body):
        return dict(elapsed_ns=1, reply=payload(compact({"choice": "peak"})))

    records = [diagnose(j["domain"], j["question"], wrong) for j in jobs()]
    results = evaluate(records)
    assert [r["choice"] for r in results if r["status"] == "matched"] == ["peak"]


def test_mislabeled_skip_or_missing_dispatch_cannot_be_credited():
    import pytest

    def choose(body):
        return dict(elapsed_ns=1, reply=payload(' { "choice" : "peak" } '))

    records = [diagnose(j["domain"], j["question"], choose) for j in jobs()]
    assert evaluate(records)[6]["status"] == "matched"
    for change in (
        dict(model_choice="skip"),
        dict(request=None),
        dict(error="invalid"),
        dict(elapsed_ns=None),
        dict(reply="0" * 64),
        dict(sql="0" * 64),
    ):
        changed = records.copy()
        changed[6] = records[6] | change
        with pytest.raises(ValueError):
            evaluate(changed)


def test_failed_calls_never_become_deliberate_abstentions():
    def failed(body):
        return dict(elapsed_ns=None, error="lost_in_flight")

    records = [diagnose(j["domain"], j["question"], failed) for j in jobs()]
    for r in evaluate(records):
        if r["request"] is not None:
            assert r["outcome"] == "error" and r["status"] == "error"
        else:
            assert r["outcome"] == "preflight"


def test_separate_selector_snapshot_has_no_unverified_matches():
    from trial.selector_diagnostic import audit_selections

    results = audit_selections()
    assert len(results) == 10
    assert all(
        r["status"] != "matched"
        or (r["choice"] == r["model_choice"] and r["request"] and r["sql"] and r["error"] is None)
        for r in results
    )
