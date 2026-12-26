"""A selector must account for unsupported or absent facts without fabricating a read."""

import pytest

from trial import term_study as study
from trial.framework_compare import payload


def test_released_keys_only_and_one_exact_proposal():
    q = "How many bikes had work at two or more stations?"

    def choose(body):
        assert "after" not in body["schema"]["properties"]["choice"]["enum"]
        return dict(reply=payload('{"choice":"places"}'), elapsed_ns=1)

    result = study.interpret(40, q, choose)
    assert result["choice"] == "places" and result["kind"] == "sql"
    study.check(40, q, result)
    for change in (dict(choice="peak"), dict(request="x"), dict(sql="SELECT 0"), dict(error="invalid")):
        with pytest.raises(ValueError):
            study.check(40, q, result | change)


def test_missing_unit_stops_before_the_model_and_no_query_is_created():
    q = "How many cartons were unloaded?"
    result = study.interpret(39, q, lambda body: pytest.fail())
    assert result["kind"] == "missing" and result["subject"] == "cartons"
    assert result["sql"] is None and result["request"] is None


def test_a_malformed_reply_does_not_count_as_a_deliberate_skip():
    q = "How many consignments had no manifest entries?"
    for raw, kind in [
        ('{"choice":"skip"}', "skip"),
        ('{"choice":"key"}', "error"),
        ('{"choice":"empty","sql":"SELECT 0"}', "error"),
    ]:
        result = study.interpret(39, q, lambda body, value=raw: dict(elapsed_ns=1, reply=payload(value)))
        assert result["kind"] == kind and not result["sql"]


def test_verification_rejects_impossible_failed_timing():
    q = "How many bikes had work at two or more stations?"
    row = study.interpret(40, q, lambda body: dict(error="invalid", elapsed_ns=1))
    with pytest.raises(ValueError):
        study.check(40, q, dict(row, elapsed_ns=-1))


def test_every_registered_outcome_is_independently_reproduced():
    results = study.audit()
    assert len(results["results"]) == 12
    assert sum(r["status"] == "correct" for r in results["results"]) == 2
    assert sum(len(c["cells"]) for c in results["results"]) == 22
    assert all(len(c["cells"]) == 11 for c in results["results"] if c["status"] == "correct")
