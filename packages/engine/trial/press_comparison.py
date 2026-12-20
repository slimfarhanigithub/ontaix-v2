"""Verify the repeated print-job trial against independent synthetic references."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from trial import paired_benchmark, press_holdout, press_release
from trial.evidence_json import read_object
from trial.release_replay import Score, replay

FILE = paired_benchmark.ROOT / "press.json"
DIGEST = "5e43620f8606303258b9aaa168e40c2ab56ade47fb02cbe98056db4e5b43d06f"
ARMS = press_release.ARMS
SEEDS = (*press_holdout.SEEDS, *press_holdout.BOUNDARY_SEEDS)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent press experiment.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(data: dict) -> None:
    path = press_holdout.__file__
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != data["fixture_sha256"]:
        raise ValueError("Print fixture changed.")
    _check(
        data["questions"] == press_holdout.QUESTIONS
        and data["gaps"] == {arm: press_release.gaps(arm) for arm in ARMS}
    )
    _check(data["definitions"] == [list(v) for v in press_holdout.MEASURES.values()])
    _check(data["catalogs"] == [c.model_dump(mode="json") for c in press_release.catalogs()])
    _check(len(data["populations"]) == len(SEEDS))
    for seed, record in zip(SEEDS, data["populations"], strict=True):
        facts = [press_release.facts(r) for r in press_holdout.rows(seed)]
        _check(record["seed"] == seed and record["n"] == len(facts))
        _check(record["counts"] == [sum(col) for col in zip(*facts, strict=True)])
        _check(record["view_body"] == _hash(press_release.view_body(seed)))


def audit(data: dict) -> dict[tuple[str, str], Score]:
    _inputs(data)
    catalogs = press_release.catalogs()
    gold = [press_holdout.expected(seed) for seed in SEEDS]
    scores = replay(
        data,
        ARMS,
        press_holdout.QUESTIONS,
        catalogs,
        press_release.release_index,
        press_release.gaps,
        press_release.REF,
        gold,
    )
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return scores


if __name__ == "__main__":
    for (arm, part), score in audit(load()).items():
        totals = score.totals
        missing = len(press_release.gaps(arm))
        supported = len(press_holdout.QUESTIONS) - missing
        print(
            f"{arm} {part} first {score.first}/{supported} repeat {score.repeat}/{supported} "
            f"both {score.stable}/{supported} wrong {totals.wrong} false refusals {totals.false_refusals} "
            f"blocked {totals.unavailable} named gaps {totals.terms}/{2 * missing} "
            f"median {totals.median_ms:.1f} ms EUR {totals.estimated_eur:.6f}"
        )
