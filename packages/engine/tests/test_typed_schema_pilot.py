"""Audit both frozen schema studies independently of the generation and execution software."""

import json
from pathlib import Path

from ontaix_engine.analytics.business_query import Selection
from trial.holdout_requests import verified
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact
from trial.typed_local import check_record, evaluate, keyset, pair

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/typed-schema"
RESULT = "0eed64f706871d3a2b7096b37c3d16d2498faca8824f9c02f03ec3306f155a80"


def test_report_preserves_intent_and_all_denominators():
    result = json.loads(verified("results.json", RESULT, folder=ROOT))
    questions = {
        q.casefold().strip().rstrip("?.!") for q, _ in keyset(ROOT.parent / "typed-local/questions.json")
    }
    assert set(result) == {"first", "second"}
    for bank, value in result.items():
        keys = list(keyset(ROOT / (bank + ".json"), value["questions_sha256"]))
        rows = list(
            map(json.loads, verified(bank + ".jsonl", value["captures_sha256"], folder=ROOT).splitlines())
        )
        assert value["questions"] == len(rows) == len(keys) == 12
        correct = 0
        for i, ((question, want), r, c) in enumerate(zip(keys, rows, value["cases"], strict=True)):
            questions.add(question.casefold().strip().rstrip("?.!"))
            assert i == r["index"] == c["index"] and r["question"] == _sha(question)
            check_record(question, r)
            assert "schema" in r
            raw = evaluate(want, r)
            if raw == "matched":
                assert c["reads"] == 32
                raw = "wrong_value" if c["wrong"] else "correct"
            assert c["status"] == raw
            if r["kind"] == "proposal":
                sql, dax = pair(Selection.model_validate_json(compact(r["selection"])))
                assert sql.statement_hash == c["sql"] and dax.statement_hash == c["dax"]
                assert c["reads"] == (0 if want is None else 32)
            else:
                assert c["reads"] == 0 and not c["wrong"]
            correct += raw in ("correct", "correct_gap")
        assert correct == value["correct"]
        assert value["live_dax"] == 0
        assert sum(c["reads"] for c in value["cases"]) == value["reads"]
        assert sum(len(c["wrong"]) for c in value["cases"]) == value["mismatches"]
    assert len(questions) == 36
