"""Replay the private native-only development pass without calling a model."""

import json
from pathlib import Path
from typing import TypedDict

from trial import field_calibration, semantic_inputs
from trial.end_score import classify
from trial.end_to_end import require
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.portable_truth import BASE, COUNTER
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = BASE / "docs/trials/T-001/field-calibration"
INPUTS = "5984064a089a6790add76b656ffda74bed5daf70befaaab3b9c176c428907e72"
DECISIONS = "5faf84f674b88cd516692a6322093574ed566d77067a5ecfdb58a8e50f6bbf1f"
OBSERVATIONS = "2d7078d31c8cdc7f2591d04aa10a489b2b751fefdc746086ec631876a9ad4a0d"


def read(path: Path, pin: str) -> str:
    raw = path.read_text(encoding="utf-8")
    require(_sha(raw) == pin)
    return raw


def decisions():
    pins = json.loads(read(ROOT / "requests.json", INPUTS))
    jobs, _, expected = field_calibration.registered()
    require(pins == expected)
    rows = list(map(json.loads, read(ROOT / "decisions.jsonl", DECISIONS).splitlines()))
    gaps = json.loads((semantic_inputs.ROOT / "gaps.json").read_text(encoding="utf-8"))
    for job, row, pin in zip(jobs, rows, pins["order"], strict=True):
        require(row["job"] == _sha(compact(job)) and pin == row["request"])
        require(all(row[k] == job[k] for k in ("domain", "arm", "index", "variant", "repeat")))
        require(row["kind"] in {"sql", "gap", "invalid", "incomplete", "blocked", "error"})
        require(row["status"] == classify(row, gaps[str(row["domain"])])["status"])
        require((row["kind"] == "gap") == bool(row["missing"]))
        require((row["kind"] == "sql") == (row["sql"] is not None))
        if row["kind"] == "sql":
            require(row["attempted"] is True and screen(row["sql"], binding(row["domain"])) is None)
        if row["kind"] != "error":
            before, after = row["tokens"]
            require(
                row["elapsed_ns"] > 0 and row["guard_ns"] > 0 and 0 < before <= 7680 and 0 <= after <= 512
            )
    return rows


def schedule(rows):
    primary, witness = semantic_inputs.targets()
    refs = primary | witness
    for d in DOMAINS:
        for seed in (*SEEDS, COUNTER):
            for i, row in enumerate(rows):
                if row["domain"] == d and row["index"] != 4 and row["kind"] == "sql":
                    a, b = refs[d, row["index"], seed]
                    require(type(a) is type(b) is int and a == b)
                    yield d, seed, i, dict(row, expected=a)


class Observed(TypedDict):
    events: int
    populations: int
    cells: list[dict]
    correct: list[int]


def verify() -> Observed:
    records = decisions()
    stream = map(json.loads, read(ROOT / "observations.jsonl", OBSERVATIONS).splitlines())

    def next_row():
        item = next(stream, None)
        if type(item) is not dict:
            raise ValueError("Missing or malformed event")
        require(all(type(a) is dict for a in item["audit"]))
        return item

    setup = next_row()
    require(setup["schema"] == "memory" and len(setup["audit"]) == 1)
    seen = set()
    verify_event(setup["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    cells = []
    for d, seed, pos, case in schedule(records):
        if (d, seed) not in active:
            snapshot(next_row(), d, seed, seen, True, fixture=semantic_inputs.population)
            active.add((d, seed))
        row = next_row()
        require((row["domain"], row["seed"], row["position"], row["job"]) == (d, seed, pos, case["job"]))
        verdict = inspect(row, case["sql"], seen, case["expected"])["verdict"]
        cells.append(
            dict(
                position=pos,
                seed=seed,
                verdict=verdict,
                expected=case["expected"],
                actual=row["rows"],
                ns=sum(a["ns"] for a in row["audit"]),
            )
        )
    sentinel = object()
    require(next(stream, sentinel) is sentinel)
    exact = []
    for i, rec in enumerate(records):
        results = [c for c in cells if c["position"] == i]
        if results:
            require(len(results) == len(SEEDS) + 1 and rec["index"] != 4 and rec["kind"] == "sql")
            if all(c["verdict"] == "correct" for c in results):
                exact.append(i)
    return Observed(events=len(seen), populations=len(active), cells=cells, correct=exact)


if __name__ == "__main__":
    result = verify()
    print(result["events"], "audit events checked,", len(result["correct"]), "of 18 known calculations exact")
