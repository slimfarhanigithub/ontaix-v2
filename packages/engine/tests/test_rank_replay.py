"""Independent exact references, including where the historic SQLite expression overflows."""

import json
from random import Random

from trial.integer_requests import release
from trial.rank_controls import AREA, PARENTS
from trial.rank_reference import expected as python
from trial.rank_sql_reference import expected as sqlite
from trial.rank_study import populations, references


def test_legacy_disagreements_are_preserved():
    results = []
    for bank, _, d, seed in populations():
        targets, differences = references(bank, d, seed)
        if differences:
            results.append((bank, d, seed, differences, targets[f"{d}-03"]))
    assert results == [
        ("ranking", 38, 5, {"38-03": [646, -848]}, -848),
        ("ranking", 40, 5, {"40-03": [-71, 353]}, 353),
    ]


def test_reference_agreement_across_filter_and_order_choices():
    rng = Random(970463)

    def subset(allowed):
        return rng.sample(allowed, rng.randrange(len(allowed) + 1))

    flags = ["any", "set", "clear"]
    measures = ["count", "quantity", "cents"]
    for _, make, d, seed in populations():
        rows = make(d, seed)[0]
        codes = [c for _, c in release(d).states]
        for j in range(40):
            scoring = subset(codes)
            filters = dict(score_codes=scoring, score_flag=rng.choice(flags), best=rng.choice(["max", "min"]))
            if d == 39 and j % 2 == 0:
                spec = dict(
                    PARENTS,
                    score=rng.choice(measures),
                    value=rng.choice(["count", "parent_cents"]),
                    **filters,
                )
            else:
                spec = dict(
                    AREA,
                    numerator=rng.choice(measures),
                    numerator_codes=subset(scoring or codes),
                    denominator=rng.choice(["count", "quantity"]),
                    tie=rng.choice(["first", "last"]),
                    value=rng.choice(measures),
                    value_codes=subset(codes),
                    value_flag=rng.choice(flags),
                    **filters,
                )
            exact = python(spec, rows)
            assert type(exact) is int and sqlite(spec, rows) == exact


def test_trino_archive_matches_every_expected_integer():
    from trial.rank_replay import ROOT, replay

    result = replay()
    assert result["events"] == 2047
    assert result["read_ms"]["count"] == 330
    assert {k: v["summary"] for k, v in result["banks"].items()} == {
        "ranking": {"correct": 90},
        "integer": {"correct": 90},
        "thresholds": {"correct": 150},
    }
    assert json.loads((ROOT / "results.json").read_text(encoding="utf-8")) == result
