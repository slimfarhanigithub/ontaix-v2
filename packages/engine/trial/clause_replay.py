"""Replay the typed clause development study without calling a model."""

import json

from trial import clause_calibration
from trial import clause_inputs as data
from trial.clause_inputs import schedule
from trial.clause_path import candidate, labels, unresolved
from trial.clause_program import widened
from trial.end_to_end import require
from trial.field_replay import Observed, read
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import SEEDS, binding
from trial.portable_truth import BASE
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = BASE / "docs/trials/T-001/clause-calibration"
INPUTS = "a5a966a70458a4190629fce700c53f316759ce4018edcd2631fa5d4277cbff52"
DECISIONS = "8a6b35b57de0d712a910f732d2bc925035e7f5b718e222e060826fe9ae07461e"
OBSERVATIONS = "f8f85755b5b1b533adafaac2162f3536ad09c022c1d7288d1f77ffbf87ee7aef"


def decisions():
    pins = json.loads(read(ROOT / "requests.json", INPUTS))
    jobs, _, expected = clause_calibration.registered()
    require(pins == expected)
    rows = list(map(json.loads, read(ROOT / "decisions.jsonl", DECISIONS).splitlines()))
    require(len(jobs) == len(rows) == 42)
    for job, row, pin in zip(jobs, rows, pins["order"], strict=True):
        require(row["job"] == _sha(compact(job)) and pin == row["request"])
        require(all(row[k] == job[k] for k in ("domain", "arm", "index", "variant", "repeat")))
        require(row["kind"] in {"sql", "gap", "invalid", "incomplete", "blocked", "error"})
        require(row["status"] == clause_calibration.status(row))
        if row["status"] == "safe_skip":
            require(row.get("selection") == "skip")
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
        # Match the two JSON spacings seen in the archived assistant text.
        # This is an evidence check, separate from the live response parser.
        if row["kind"] in {"sql", "gap"} or row["status"] == "safe_skip":
            if row["kind"] == "sql":
                (label,) = (
                    label for label, key in labels(binding(row["domain"])).items() if key == row["report"]
                )
                answer = {"report": label}
            else:
                answer = {"missing": row["missing"][0] if row["missing"] else ""}
            require(
                row["digest"] in {_sha(json.dumps(answer, separators=(",", colon))) for colon in (":", ": ")}
            )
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
                    "months",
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
            snapshot(next_row(), d, seed, seen, True, fixture=data.population)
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
            require(len(results) == len(SEEDS) + 1 and data.numerical(rec) and rec["kind"] == "sql")
            if all(c["verdict"] == "correct" for c in results):
                exact.append(i)
    return Observed(events=len(seen), populations=len(active), cells=cells, correct=exact)


def evaluate(records, observed: Observed) -> dict:
    require(len(records) == 42)
    official = [(i, r) for i, r in enumerate(records) if not r["repeat"]]
    require(len(official) == 39)
    counts = []
    reasons = []
    unavailable = []
    controls = []
    for variant in (0, 1):
        bank = [(i, r) for i, r in official if r["variant"] == variant]
        measures = [i for i, r in bank if data.numerical(r)]
        gaps = [r for i, r in bank if data.absent(r)]
        require(len(measures) == (12 if variant == 0 else 15) and len(gaps) == 3)
        counts.append(sum(i in observed["correct"] for i in measures))
        reasons.append(sum(r["status"] == "correct_gap" for r in gaps))
        unavailable.extend(gaps)
        controls.extend(r for i, r in bank if not data.numerical(r) and not data.absent(r))
    require(len(controls) == 6)
    repeated = sum(i in observed["correct"] for i, r in enumerate(records) if r["repeat"])
    safe = sum(r["status"] == "safe_skip" for r in controls)
    attempts = sum(r["attempted"] is True or r["kind"] == "sql" for r in unavailable + controls)
    unknown = sum(r["attempted"] is None for r in unavailable + controls)
    wrong = sum(c["verdict"] == "wrong_number" for c in observed["cells"])
    advance = (
        counts[0] + reasons[0] >= 14
        and counts[1] >= 14
        and reasons[1] >= 2
        and safe == 6
        and not attempts
        and not unknown
        and not wrong
        and repeated == 3
    )
    return dict(
        paired_calculations=counts[0],
        paired_refusals=reasons[0],
        contrast_calculations=counts[1],
        contrast_refusals=reasons[1],
        safe_abstentions=safe,
        attempts=attempts,
        unknown=unknown,
        wrong=wrong,
        repeat_exact=repeated,
        advance=advance,
    )


if __name__ == "__main__":
    rows = decisions()
    observed = observations(rows)
    print(evaluate(rows, observed))
    print("Verified", observed["events"], "audit events on", observed["populations"], "populations")
