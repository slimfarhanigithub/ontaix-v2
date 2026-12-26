"""Distinguish model abstentions, bad syntax, weak permissions and incorrect selections."""

import pytest

from ontaix_engine.analytics.business_query import Filter, Selection
from trial.typed_local import evaluate, match, pair, request


class Response:
    calls = 0

    def __init__(self, result):
        self.result = result

    def complete_json(self, system, user):
        self.calls += 1
        assert "DENIED" not in user and "warehouse" not in user and "Net Sales" not in user
        return self.result


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ({}, "abstain"),
        ({"metric": "net", "sql": "SELECT 0"}, "invalid"),
        ({"metric": "discount"}, "invalid"),
        ({"metric": "net", "filters": [dict(key="region", members=["DENIED"])]}, "invalid"),
        ({"metric": "net", "group_by": ["region"]}, "proposal"),
        ({"metric": "units", "top": 4}, "invalid"),
    ],
)
def test_one_question_one_call(reply, expected):
    model = Response(reply)
    row = request("which metric?", model)
    assert model.calls == 1 and row["kind"] == expected
    if row["kind"] == "proposal":
        sql, dax = pair(Selection.model_validate(row["selection"]))
        assert sql.selection_hash == dax.selection_hash


def test_order_independent_filters_but_not_grouping():
    a = Filter(key="region", members=("EAST", "WEST"))
    b = Filter(key="shop", members=("A",))
    s = Selection(metric="net", group_by=("region", "shop"), filters=(a, b))
    assert match(s, s.model_copy(update={"filters": (b, Filter(key="region", members=("WEST", "EAST")))}))
    assert not match(s, s.model_copy(update={"group_by": ("shop", "region")}))


def test_false_acceptance_and_bad_refusal_are_both_misses():
    assert evaluate(None, dict(kind="invalid", selection=None)) == "invalid"
    assert evaluate(None, dict(kind="abstain", selection=None)) == "correct_gap"
    assert evaluate(None, request("no", Response({"metric": "net"}))) == "false_acceptance"
    net = Selection(metric="net")
    assert evaluate(net, request("unavailable", Response({}))) == "false_refusal"
    assert evaluate(net, request("net", Response({"metric": "units"}))) == "wrong_selection"


def test_invalid_transport_never_becomes_a_good_refusal():
    from trial.framework_compare import payload
    from trial.typed_local import Local, check_record

    def run(finish, cached):
        response = payload("{}")
        response["choices"][0]["finish_reason"] = finish
        response["usage"] = dict(
            completion_tokens=1,
            prompt_tokens=50,
            total_tokens=51,
            prompt_tokens_details=dict(cached_tokens=cached),
        )
        return Local(lambda messages: (response, 1300))

    model = run("stop", 0)
    row = {**request("abc", model), **model.record}
    check_record("abc", row)
    for k, v in (("digest", None), ("finish", "length"), ("request", "bad")):
        with pytest.raises(ValueError):
            check_record("abc", dict(row, **{k: v}))
    for model in (run("length", 0), run("stop", 1)):
        with pytest.raises(RuntimeError):
            request("abc", model)
        assert model.record["elapsed_ns"] == 1300


def test_initial_typed_study_remains_closed():
    import json
    from pathlib import Path

    from trial.postgres_load import _sha
    from trial.typed_local import check_record, keyset

    root = Path(__file__).resolve().parents[3] / "docs/trials/T-001/typed-local"
    inputs = keyset(root / "questions.json")
    rows = list(map(json.loads, (root / "captures.jsonl").read_text(encoding="utf-8").splitlines()))
    assert len(rows) == 12
    for (q, want), r in zip(inputs, rows, strict=True):
        assert r["question"] == _sha(q) and "schema" not in r
        check_record(q, r)
        assert evaluate(want, r) == "invalid"
