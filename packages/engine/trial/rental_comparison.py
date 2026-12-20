"""Verify the repeated rental comparison against immutable synthetic inputs, offline."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial import definition_comparison, event_comparison, paired_benchmark, rental_holdout, rental_release
from trial.evidence_json import read_object

FILE = paired_benchmark.ROOT / "rentals.json"
DIGEST = "20547d9bd1254e9def1c66d13623fee9d6c81933ff46d6c36bebc674e7d6bdad"
ENGINES = ("native", "langchain", "llamaindex")
ARMS = (*ENGINES, *(a + "_bound" for a in ENGINES))
SEEDS = (*rental_holdout.SEEDS, *rental_holdout.BOUNDARY_SEEDS)
ERRORS = ("NOT_SUPPORTED", "DIVISION_BY_ZERO", "INVALID_FUNCTION_ARGUMENT", "NUMERIC_VALUE_OUT_OF_RANGE")


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent rental experiment.")


def load() -> dict:
    raw = FILE.read_text(encoding="utf-8")
    _check(_hash(raw) == DIGEST)
    return read_object(FILE.name, raw)


@dataclass(frozen=True)
class Score:
    first: int
    repeat: int
    stable: int
    switched: int
    totals: event_comparison.Result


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


def _answers(values: list, wanted: list[int | None]) -> str:
    if any(v in ERRORS for v in values):
        return "unavailable"
    return definition_comparison._label(values, wanted)


def _verify(record: dict, catalog: Catalog, gold: list[dict[str, int | None]]) -> None:
    row = record.copy()
    key = row["id"]
    times = row.pop("times")
    boundary = row.pop("boundary")
    label = row.pop("boundary_verdict")
    row.pop("pass")
    row.pop("prompt_sha256")
    status = paired_benchmark.proposal_status(row, catalog, rental_holdout.GAPS.get(key))
    if status is None and not rental_release.allowed(row["sql"], catalog):
        status = "out_of_scope"
    if row["arm"].startswith("native") and "sql" in row:
        valid, tree = resolve_drafted_sql(row["sql"], catalog)
        _check(valid.ok and single_aggregate(tree))
    if status is not None:
        _check(times == [] and boundary == [] and row["answers"] == [])
        _check(row["verdict"] == label == status)
        return
    _check(isinstance(times, list) and len(times) == len(SEEDS))
    _check(len(row["answers"]) == len(boundary) == 3)
    for pair, value in zip(times, row["answers"] + boundary, strict=True):
        _check(isinstance(pair, list) and len(pair) == 2)
        plan, read = pair
        _check(type(plan) is int and plan > 0 and type(read) is int and read >= 0)
        _check((read == 0) == (value == "rejected_plan"))
    wanted = [answers[key] for answers in gold]
    _check(row["verdict"] == _answers(row["answers"], wanted[:3]))
    _check(label == _answers(boundary, wanted[3:]))


def _score(rows: list[dict], field: str) -> Score:
    def successes(turn: str) -> set[str]:
        return {
            r["id"]
            for r in rows
            if r["pass"] == turn and r["id"] not in rental_holdout.GAPS and r[field] == "correct"
        }

    first, repeat = successes("forward"), successes("reverse")
    group = [{**r, "verdict": r[field]} for r in rows]
    totals = event_comparison.summarize(group, rental_holdout.GAPS)
    return Score(len(first), len(repeat), len(first & repeat), len(first ^ repeat), totals)


def audit(data: dict) -> dict[tuple[str, str], Score]:
    _inputs(data)
    catalogs = rental_release.catalogs()
    gold = [rental_holdout.expected(seed) for seed in SEEDS]
    pairs = [
        (q, ARMS[(i + j) % len(ARMS)])
        for i, q in enumerate(rental_holdout.QUESTIONS)
        for j in range(len(ARMS))
    ]
    order = [
        (turn, q, arm)
        for turn, seq in (("forward", pairs), ("reverse", list(reversed(pairs))))
        for q, arm in seq
    ]
    rows = data["observations"]
    _check([(r["pass"], r["id"], r["arm"]) for r in rows] == order)
    block = data["glossary_prefix"] + json.dumps(data["definitions"], separators=(",", ":"))
    prompts = {}
    for row in rows:
        key, arm, digest = row["id"], row["arm"], row["prompt_sha256"]
        _check(
            bool(re.fullmatch("[0-9a-f]{64}", digest)) and prompts.setdefault((key, arm), digest) == digest
        )
        bound = int(arm.endswith("_bound"))
        if arm.startswith("native"):
            question = f"{rental_holdout.QUESTIONS[key]}\n\n{block} {data['suffix']}"
            text = f"{data['system']}\nCatalog:\n{data['contexts'][bound]}\n\nQuestion: {question}"
            _check(_hash(text) == digest)
        _verify(row, catalogs[bound], gold)
    _check(len(set(prompts.values())) == len(pairs))
    _check(json.dumps(data, sort_keys=True) == json.dumps(load(), sort_keys=True))
    return {
        (arm, part): _score([r for r in rows if r["arm"] == arm], field)
        for arm in ARMS
        for part, field in (("standard", "verdict"), ("boundary", "boundary_verdict"))
    }


if __name__ == "__main__":
    for (arm, part), score in audit(load()).items():
        totals = score.totals
        print(
            f"{arm} {part} first {score.first}/16 repeat {score.repeat}/16 both {score.stable}/16 "
            f"wrong {totals.wrong} false refusals {totals.false_refusals} blocked {totals.unavailable} "
            f"named gaps {totals.terms}/12 median {totals.median_ms:.1f} ms EUR {totals.estimated_eur:.6f}"
        )
