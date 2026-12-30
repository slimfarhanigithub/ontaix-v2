"""An unseen manufacturing challenge, scored after the draft instructions were frozen."""

import hashlib

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native import prompts
from ontaix_engine.validation import validate_drafted_sql
from trial import market_factory, paired_benchmark
from trial.evidence_json import read_object


def test_separate_manufacturing_comparison() -> None:
    raw = (paired_benchmark.ROOT / "manufacturing.json").read_text(encoding="utf-8")
    assert (
        hashlib.sha256(raw.encode()).hexdigest()
        == "48504a9b9dc39d0de0d780e4cb5d39ef79a027660681fd7baec4e22e20b8e184"
    )
    data = read_object("manufacturing", raw)
    assert hashlib.sha256(prompts.DRAFT_QUERY.encode()).hexdigest() == data["prompt_sha256"]
    release = Catalog.model_validate(data["release"])
    assert data["seeds"] == [3253, 4567, 5743]
    gold = [market_factory.expected(seed) for seed in data["seeds"]]
    remaining = {
        (a, q) for a in ("final", "native", "langchain", "llamaindex") for q in market_factory.QUESTIONS
    }
    for r in data["rows"]:
        key = r["id"]
        remaining.remove((r["arm"], key))
        gap = market_factory.GAPS.get(key)
        expected = [] if gap else [ref[key] for ref in gold]
        if r["verdict"] == "rejected_plan":
            assert (r["arm"], key) == ("langchain", "A11")
            assert validate_drafted_sql(r["sql"], release).ok and r["answers"] == []
            continue
        assert paired_benchmark._verdict(r, release, gap, expected) == r["verdict"]
    assert not remaining
    for arm, exact, without in (
        ("native", 15, 15),
        ("final", 16, 15),
        ("langchain", 14, 14),
        ("llamaindex", 16, 15),
    ):
        group = [r for r in data["rows"] if r["arm"] == arm]
        assert paired_benchmark.metrics(group, market_factory.GAPS) == (exact, 6, 6)
        unambiguous = [r for r in group if r["id"] != "A18"]
        assert paired_benchmark.metrics(unambiguous, market_factory.GAPS)[0] == without
