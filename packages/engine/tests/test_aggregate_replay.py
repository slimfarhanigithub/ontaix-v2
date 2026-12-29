"""Audit one-figure eligibility without executing stored SQL or changing original votes."""

from __future__ import annotations

import hashlib
from collections import Counter

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from tests.test_native_engine import FakeModel
from tests.test_single_aggregate import proposal
from tests.test_verified_drafting import WithoutSamples
from trial import aggregate_holdout, market_factory
from trial import paired_benchmark as trial
from trial.evidence_json import read_object


def test_replay_archived_shapes_without_discarding_successful_answers() -> None:
    primary = trial.load()
    follow = read_object("follow-up", (trial.ROOT / "follow-up.json").read_text(encoding="utf-8"))
    machine = read_object("manufacturing", (trial.ROOT / "manufacturing.json").read_text(encoding="utf-8"))
    totals: Counter[str] = Counter()
    blocked = []
    for group in (
        primary,
        follow["guarded"],
        follow["final"],
        follow["default"],
        {"factory": machine["rows"]},
    ):
        for split, records in group.items():
            if split == "factory":
                release = Catalog.model_validate(machine["release"])
            else:
                release = trial.catalog(trial.SETS[split][2])
            for row in records:
                if "sql" not in row:
                    continue
                validation, tree = resolve_drafted_sql(row["sql"], release)
                if not validation.ok:
                    assert row["verdict"] == "out_of_scope"
                    totals["scope"] += 1
                elif not single_aggregate(tree):
                    assert row["verdict"] == "wrong_value"
                    blocked.append((split, row["arm"], row["id"]))
                else:
                    totals[row["verdict"]] += 1
    assert sorted(blocked) == [
        ("development", "native", "A14"),
        ("factory", "final", "A10"),
        ("factory", "langchain", "A09"),
    ]
    assert totals == {
        "scope": 24,
        "correct": 675,
        "wrong_value": 5,
        "execution_rejected": 2,
        "rejected_plan": 1,
    }


def test_fresh_comparison_and_prior_separate_repair() -> None:
    raw = (trial.ROOT / "aggregates.json").read_text(encoding="utf-8")
    assert (
        hashlib.sha256(raw.encode()).hexdigest()
        == "dce11eecee3df3c139416248cbdab1a08298989b53ded5d79059ac02d9bda76a"
    )
    data = read_object("aggregate", raw)
    prior = read_object("manufacturing", (trial.ROOT / "manufacturing.json").read_text(encoding="utf-8"))
    catalog = Catalog.model_validate(prior["release"])
    assert data["seeds"] == [6413, 7237, 8501]
    expected = [aggregate_holdout.expected(seed) for seed in data["seeds"]]
    remaining = {
        (arm, key) for arm in ("final", "langchain", "llamaindex") for key in aggregate_holdout.QUESTIONS
    }
    for r in data["rows"]:
        key = r["id"]
        remaining.remove((r["arm"], key))
        gap = aggregate_holdout.GAPS.get(key)
        wanted = [] if gap else [gold[key] for gold in expected]
        if "sql" in r:
            check, query = resolve_drafted_sql(r["sql"], catalog)
            if check.ok:
                assert single_aggregate(query)
            if r["verdict"] == "rejected_plan":
                assert check.ok and not r["answers"]
                assert r["arm"] in {"llamaindex", "langchain"} and key == "A09"
                continue
        assert trial._verdict(r, catalog, gap, wanted) == r["verdict"]
    assert not remaining
    for arm, correct in (("final", 12), ("langchain", 14), ("llamaindex", 13)):
        rows = [r for r in data["rows"] if r["arm"] == arm]
        assert trial.metrics(rows, aggregate_holdout.GAPS) == (correct, 4, 4)

    repair = data["repair"]
    assert repair["group"] == "prior" and repair["id"] == "A10"
    assert len(repair["requests"]) == 1
    original = next(r for r in prior["rows"] if r["arm"] == "final" and r["id"] == "A10")
    assert original["verdict"] == "wrong_value"
    assert [row[0] for row in repair["observed"]] == prior["seeds"] + data["seeds"]
    for seed, actual, target in repair["observed"]:
        assert type(actual) is int and actual == target == market_factory.expected(seed)["A10"]
    model = FakeModel([proposal(original["sql"]), proposal(repair["sql"])])
    source = WithoutSamples(list(catalog.tables), {})
    engine = create_engine(model, source, single_aggregate=True)
    suffix = read_object("prompts", (trial.ROOT / "prompts.json").read_text(encoding="utf-8"))[
        "common_suffix"
    ]
    result = engine.draft_query(market_factory.QUESTIONS["A10"] + " " + suffix, catalog)
    assert isinstance(result, DraftedQuery) and result.attempts == 2 and not result.executed_by_engine
    assert source.planned == [repair["sql"]]
