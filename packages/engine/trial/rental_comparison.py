"""Verify the repeated rental comparison against immutable synthetic inputs, offline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from trial import paired_benchmark, rental_holdout, rental_release
from trial.evidence_json import read_object
from trial.release_replay import Score, replay

FILE = paired_benchmark.ROOT / "rentals.json"
DIGEST = "20547d9bd1254e9def1c66d13623fee9d6c81933ff46d6c36bebc674e7d6bdad"
ENGINES = ("native", "langchain", "llamaindex")
ARMS = (*ENGINES, *(a + "_bound" for a in ENGINES))
SEEDS = (*rental_holdout.SEEDS, *rental_holdout.BOUNDARY_SEEDS)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent rental experiment.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(data: dict) -> None:
    path = rental_holdout.__file__
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != data["fixture_sha256"]:
        raise ValueError("Rental fixture changed.")
    _check(data["questions"] == rental_holdout.QUESTIONS and data["gaps"] == rental_holdout.GAPS)
    _check(data["definitions"] == [list(v) for v in rental_holdout.MEASURES.values()])
    _check(data["catalogs"] == [c.model_dump(mode="json") for c in rental_release.catalogs()])
    _check(len(data["populations"]) == len(SEEDS))
    for seed, record in zip(SEEDS, data["populations"], strict=True):
        facts = [rental_release.facts(r) for r in rental_holdout.rows(seed)]
        _check(record["seed"] == seed and record["n"] == len(facts))
        _check(record["counts"] == [sum(col) for col in zip(*facts, strict=True)])
        _check(record["view_body"] == _hash(rental_release.view_body(seed)))


def audit(data: dict) -> dict[tuple[str, str], Score]:
    _inputs(data)
    catalogs = rental_release.catalogs()
    gold = [rental_holdout.expected(seed) for seed in SEEDS]
    scores = replay(
        data,
        ARMS,
        rental_holdout.QUESTIONS,
        catalogs,
        lambda arm: int(arm.endswith("_bound")),
        lambda _: rental_holdout.GAPS,
        rental_release.REF,
        gold,
    )
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return scores


if __name__ == "__main__":
    for (arm, part), score in audit(load()).items():
        totals = score.totals
        print(
            f"{arm} {part} first {score.first}/16 repeat {score.repeat}/16 both {score.stable}/16 "
            f"wrong {totals.wrong} false refusals {totals.false_refusals} blocked {totals.unavailable} "
            f"named gaps {totals.terms}/12 median {totals.median_ms:.1f} ms EUR {totals.estimated_eur:.6f}"
        )
