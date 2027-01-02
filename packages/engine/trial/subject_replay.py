"""Replay the count subject development study without calling a model."""

import json

from trial import semantic_inputs, subject_calibration
from trial.end_score import classify
from trial.end_to_end import require
from trial.field_replay import Observed, read, schedule
from trial.mention_replay import evaluate
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import SEEDS, binding
from trial.portable_truth import BASE
from trial.postgres_load import _sha
from trial.relation_program import widened
from trial.shape_score import snapshot
from trial.subject_output import candidate, unresolved
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = BASE / "docs/trials/T-001/subject-calibration"
INPUTS = "8963be82f8b2be1f48494fc1f156b832af1960cf291f48c78c0027d94dfdc2c0"
DECISIONS = "85f561933e6cf9996aba2698d3bef5ddffbf8dccc1484ddd7536c638adc7c9c2"
OBSERVATIONS = "dae196482d1b284a4b53910027255ed4278330eed3ad2742dfb00a635332756e"


def decisions():
    pins = json.loads(read(ROOT / "requests.json", INPUTS))
    jobs, _, expected = subject_calibration.registered()
    require(pins == expected)
    rows = list(map(json.loads, read(ROOT / "decisions.jsonl", DECISIONS).splitlines()))
    require(len(jobs) == len(rows) == 39)
    gaps = json.loads((semantic_inputs.ROOT / "gaps.json").read_text(encoding="utf-8"))
    for job, row, pin in zip(jobs, rows, pins["order"], strict=True):
        require(row["job"] == _sha(compact(job)) and pin == row["request"])
        require(all(row[k] == job[k] for k in ("domain", "arm", "index", "variant", "repeat")))
        require(row["kind"] in {"sql", "gap", "invalid", "incomplete", "blocked", "error"})
        require(row["status"] == classify(row, gaps[str(row["domain"])])["status"])
        require((row["kind"] == "gap") == bool(row["missing"]))
        require((row["kind"] == "sql") == (row["sql"] is not None))
        if row["kind"] == "gap":
            require(row["selection"] == "gap" and row["attempted"] is False)
            require(
                len(row["missing"]) == 1
                and row["missing"][0] in unresolved(job["question"], binding(row["domain"]))
            )
        if row["kind"] == "sql":
            require(row["attempted"] is True and screen(row["sql"], binding(row["domain"])) is None)
            require(row["selection"] == row["report"])
            release = binding(row["domain"])
            require(candidate(job["question"], release) == dict(report=row["report"], typed=row["typed"]))
            require(widened(row["typed"], release) == row["sql"])
        else:
            require("report" not in row and "typed" not in row)
        if row["kind"] not in {"incomplete", "error"}:
            require(row["finish"] == "stop" and row["text_sha"] == row["digest"])
        if row["kind"] != "error":
            require(
                row["selection"]
                in {
                    "units",
                    "rows",
                    "entities",
                    "areas",
                    "cents",
                    "days",
                    "invalid",
                    "skip",
                    "gap",
                    "incomplete",
                }
            )
            before, after = row["tokens"]
            require(
                row["elapsed_ns"] > 0 and row["guard_ns"] > 0 and 0 < before <= 7680 and 0 <= after <= 512
            )
    return rows


def observations(records) -> Observed:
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
    rows = decisions()
    data = observations(rows)
    print(evaluate(rows, data))
    print("Verified", data["events"], "audit events on", data["populations"], "populations")
