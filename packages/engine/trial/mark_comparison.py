"""Verify the repeated packaging trial against independent synthetic references."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from trial import mark_holdout, mark_release, paired_benchmark
from trial.evidence_json import read_object
from trial.release_replay import ERRORS, Score, replay

FILE = paired_benchmark.ROOT / "marks.json"
DIGEST = "4d86c599c77fdf772db8ee248facc9abe1c216633b4db7d8904aa2da59c6978b"
ARMS = mark_release.ARMS
SEEDS = (*mark_holdout.SEEDS, *mark_holdout.BOUNDARY_SEEDS)


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent packaging experiment.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


def _inputs(data: dict) -> None:
    _check(data["instructions"] == {arm: mark_release.instruction(arm) for arm in ARMS})
    _check(data["glossary_prefix"].startswith(mark_release.SUM_RULE))
    _check(data["protocol"][2] == mark_release.HINT)
    _check(data["addendum"].endswith(mark_release.SUM_RULE.strip()))
    _check(
        _hash("\n".join(data["protocol"]))
        == "52b6cf2e48328b89ae4fdcf801b34578e43ed1a04f5d09863406dba1a0788b6a"
    )
    _check(_hash(data["addendum"]) == "ddcb44c8575e3edeeda6f1fae8d011d840588ae105fdc0b63910af9f4fa81405")
    _check(
        _hash(data["calendar"]["plan"]) == "827a7889734498c62993942de132ec42531fd1ef6b09b811e7f952caae7c93b8"
    )
    path = mark_holdout.__file__
    if path is None or _hash(Path(path).read_text(encoding="utf-8")) != data["fixture_sha256"]:
        raise ValueError("Packaging fixture changed.")
    _check(
        data["questions"] == mark_holdout.QUESTIONS
        and data["gaps"] == {arm: mark_release.gaps(arm) for arm in ARMS}
    )
    _check(data["definitions"] == [list(v) for v in mark_holdout.MEASURES.values()])
    _check(data["catalogs"] == [c.model_dump(mode="json") for c in mark_release.catalogs()])
    _check(len(data["populations"]) == len(SEEDS))
    for seed, record in zip(SEEDS, data["populations"], strict=True):
        facts = [mark_release.facts(r) for r in mark_holdout.rows(seed)]
        _check(record["seed"] == seed and record["n"] == len(facts))
        _check(record["counts"] == [sum(col) for col in zip(*facts, strict=True)])
        _check(record["view_body"] == _hash(mark_release.view_body(seed)))


def calendar_results(data: dict) -> list[tuple[dict, bool]]:
    """Check all additional measurements in order. Never change the frozen labels."""
    population = data["calendar"]
    seed = mark_release.CALENDAR
    _check(population["seed"] == seed)
    _check(population["view_body"] == _hash(mark_release.view_body(seed)))
    records = mark_release.population(seed)
    _check(population["n"] == len(records))
    facts = [mark_release.facts(r) for r in records]
    _check(population["counts"] == [sum(col) for col in zip(*facts, strict=True)])
    expected = mark_release.calendar_reference()
    eligible = [row for row in data["observations"] if row["times"]]
    result = []
    for row, cell in zip(eligible, population["observations"], strict=True):
        turn, prompt, value, times = cell
        _check(row["id"] in expected and (turn, prompt) == (row["pass"], row["prompt_sha256"]))
        plan, read = times
        _check(type(plan) is type(read) is int and plan > 0 and read >= 0)
        _check((read == 0) == (value == "rejected_plan"))
        _check(
            value is None or type(value) is int or value in ("shape", "rejected_plan", "noninteger", *ERRORS)
        )
        result.append((row, value == expected[row["id"]]))
    return result


def audit(data: dict) -> dict[tuple[str, str], Score]:
    _inputs(data)
    catalogs = mark_release.catalogs()
    gold: list[dict[str, int | None]] = [dict(mark_holdout.expected(seed)) for seed in SEEDS]
    scores = replay(
        data,
        ARMS,
        mark_holdout.QUESTIONS,
        catalogs,
        mark_release.release_index,
        mark_release.gaps,
        mark_release.REF,
        gold,
        mark_release.instruction,
    )
    calendar_results(data)
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return scores


def calendar_summary(arm: str, extra: list[tuple[dict, bool]]) -> str:
    results = [ok for row, ok in extra if row["arm"] == arm]
    return (
        f"{arm} calendar exact {sum(results)}/{len(results)} reads, {len(results)}/24 supported attempts read"
    )


if __name__ == "__main__":
    archive = load()
    scores = audit(archive)
    extra = calendar_results(archive)
    for (arm, part), score in scores.items():
        totals = score.totals
        print(
            f"{arm} {part} first {score.first}/12 repeat {score.repeat}/12 both {score.stable}/12 "
            f"wrong {totals.wrong} false refusals {totals.false_refusals} blocked {totals.unavailable} "
            f"named gaps {totals.terms}/8 median {totals.median_ms:.1f} ms EUR {totals.estimated_eur:.6f}"
        )
    for arm in ARMS:
        print(calendar_summary(arm, extra))
