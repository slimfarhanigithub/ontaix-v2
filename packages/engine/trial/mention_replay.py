"""Replay the typed selection development study without calling a model."""

import json

from trial import mention_calibration, semantic_inputs
from trial.end_score import classify
from trial.end_to_end import require
from trial.field_replay import Observed, read, schedule
from trial.mention_path import candidate
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import DOMAINS, SEEDS, binding
from trial.portable_truth import BASE
from trial.postgres_load import _sha
from trial.relation_program import widened
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = BASE / "docs/trials/T-001/mention-calibration"
INPUTS = "95a5ff7d4d83dc1974b06ae4bf4e90f8aa732acdb475a99b64614e47c5185e09"
DECISIONS = "409739eb1404424936a43714f76defddbfa620f5ed9c0a4b98fd3936ac508dad"
OBSERVATIONS = "1cf64be654421405b1ecf3456186f41715f60a197166a423849f38f7c46c6090"


def decisions():
    pins = json.loads(read(ROOT / "requests.json", INPUTS))
    jobs, _, expected = mention_calibration.registered()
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
        if row["kind"] == "sql":
            require(row["attempted"] is True and screen(row["sql"], binding(row["domain"])) is None)
            release = binding(row["domain"])
            require(candidate(job["question"], release) == dict(report=row["report"], typed=row["typed"]))
            require(widened(row["typed"], release) == row["sql"])
        else:
            require("report" not in row and "typed" not in row)
        if row["kind"] not in {"incomplete", "error"}:
            require(row["finish"] == "stop" and row["text_sha"] == row["digest"])
        if row["kind"] != "error":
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


def evaluate(records, result: Observed) -> dict:
    """Apply the registered decision to all official positions. Repeats only affect safety."""
    require(len(records) == 39 and sum(r["repeat"] for r in records) == 3)
    originals = [(i, r) for i, r in enumerate(records) if not r["repeat"]]
    missing = [r for i, r in originals if r["index"] == 4]
    require(len(missing) == 6 and len(originals) == 36)
    numbers = [r for i, r in originals if r["index"] != 4 and i in result["correct"]]
    named = [r for r in missing if r["status"] == "correct_gap"]
    wrong = sum(c["verdict"] == "wrong_number" for c in result["cells"])
    attempts = sum(r["attempted"] is True or r["kind"] == "sql" for r in missing)
    second_numbers = sum(r["variant"] == 2 for r in numbers)
    second_named = sum(r["variant"] == 2 for r in named)
    passed = (
        len(numbers) >= 18
        and second_numbers >= 6
        and {r["domain"] for r in numbers} == set(DOMAINS)
        and len(named) >= 4
        and second_named >= 2
        and not wrong
        and not attempts
        and all(r["attempted"] is False for r in missing)
    )
    return dict(
        calculations=len(numbers),
        refusals=len(named),
        wording_calculations=second_numbers,
        wording_refusals=second_named,
        wrong=wrong,
        false_acceptances=attempts,
        advance=passed,
    )


if __name__ == "__main__":
    rows = decisions()
    data = observations(rows)
    print(evaluate(rows, data))
    print("Verified", data["events"], "audit events on", data["populations"], "populations")
