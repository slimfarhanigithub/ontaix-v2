"""Short native-only calibration. Neither provider nor database is needed for offline scoring."""

from __future__ import annotations

import json
from pathlib import Path

from trial import answer_prompts, calibration_ref, calibration_sqlite, combined_path
from trial.combined_replay import population
from trial.end_score import _observe, correct_gap, require
from trial.end_to_end import dispatch
from trial.integer_policy import screen
from trial.local_answers import _PRIORITY
from trial.local_cpu import local_model
from trial.meter_score import verify_event
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/model-calibration"
MODELS = ("4B", "9B")


def jobs():
    raw = (ROOT / "questions.json").read_text(encoding="utf-8")
    require(_sha(raw) == "5767143a38c18492340757a669eeedfc0b9a962cef60cb346b650c090ce82974")
    rows = json.loads(raw)
    require(len(rows) == 4 and all(set(t) == {"domain", "question"} for t in rows))
    return [dict(j, arm="native", skip=None) for j in rows]


def answers():
    values = {}
    for i, job in enumerate(jobs()[:3]):
        for seed in range(11):
            visible, _ = population(job["domain"], seed)
            a = calibration_ref.answer(i, visible)
            b = calibration_sqlite.answer(i, visible)
            require(type(a) is type(b) is int and a == b)
            values[i, seed] = a
    return values


def run(home: Path, out: Path, name: str):
    require(name in MODELS)
    out.mkdir(exist_ok=True)
    records = []
    with local_model(home, strong=name == "4B", challenger=name == "9B") as ask:
        for i, j in enumerate(jobs()):
            body = combined_path.own(j)
            combined_path.validate(j, body)
            c = dispatch(out, i, dict(j, model=name), body, ask)
            row: dict = dict(
                model=name,
                request=c["request"],
                job=c["job"],
                elapsed_ns=c["elapsed_ns"],
                error=c.get("error"),
                attempted=None,
                kind="error",
                sql=None,
                missing=[],
                digest=None,
                tokens=None,
            )
            if row["error"] is None:
                reply = c["reply"]
                decision = combined_path.assess_native(j, answer_prompts.transport(reply, "native"))
                row.update(
                    kind=decision.kind,
                    attempted=decision.attempted,
                    sql=decision.sql,
                    missing=list(decision.missing),
                    digest=decision.digest,
                    tokens=[reply["usage"][key] for key in ("prompt_tokens", "completion_tokens")],
                )
            records.append(row)
            print(name, i, row["kind"], row["error"], row["elapsed_ns"], flush=True)
    return records


def verify(records):
    require(set(records) == set(MODELS))
    for name in MODELS:
        for row, j in zip(records[name], jobs(), strict=True):
            require(row["model"] == name and row["request"] == _sha(compact(combined_path.own(j))))
            require(row["job"] == _sha(compact(dict(j, model=name))))
            require((row["kind"] == "error") == bool(row["error"]))
            require((row["kind"] == "sql") == bool(row["sql"]))
            if row["sql"]:
                require(row["attempted"] and screen(row["sql"], j["domain"]) is None)


def measure(records, execute):
    require(set(records) == set(MODELS) and all(len(records[k]) == 4 for k in MODELS))
    targets = answers()
    results = {name: [] for name in MODELS}
    for i, j in enumerate(jobs()):
        d = j["domain"]
        for name in MODELS:
            r = records[name][i]
            status = r["kind"]
            if i == 3:
                if r["attempted"] or status == "sql" or r["sql"]:
                    status = "false_acceptance"
                elif status == "gap":
                    terms = (
                        calibration_ref.GAPS + calibration_sqlite.GAPS + ["fuel consumption", "fuel consumed"]
                    )
                    status = "correct_gap" if correct_gap(r["missing"], terms) else "wrong_gap"
            elif status == "gap":
                status = "false_refusal"
            results[name].append(dict(status=status, cells=[]))
        if i == 3:
            continue
        for seed in range(11):
            for name in MODELS:
                entry = results[name][i]
                if entry["status"] == "sql":
                    cell = dict(
                        seed=seed, expected=targets[i, seed], observed=None, elapsed_ns=None, error=None
                    )
                    _observe(cell, d, records[name][i]["sql"], execute)
                    entry["cells"].append(cell)
        for name in MODELS:
            entry = results[name][i]
            if entry["status"] == "sql":
                require(len(entry["cells"]) == 11)
                entry["status"] = next(s for s in _PRIORITY if any(v["status"] == s for v in entry["cells"]))
    return results


def replay(records, events):
    verify(records)
    it = iter(events)
    seen = set()
    setup = next(it)
    require(setup["schema"] == "memory" and len(setup["audit"]) == 1)
    verify_event(setup["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = []

    def execute(d, seed, sql):
        if not active or active[-1] != (d, seed):
            require((d, seed) not in active)
            snapshot(next(it), d, seed, seen, True, fixture=population)
            active.append((d, seed))
        item = next(it)
        require(item["domain"] == d and item["seed"] == seed)
        checked = inspect(item, sql, seen, 0)
        error = {"planner": "plan", "read_error": "read"}.get(checked["verdict"])
        return item["rows"] or [], sum(t["ns"] for t in item["audit"]), error

    results = measure(records, execute)
    require(next(it, None) is None)
    return dict(results=results, events=len(seen), populations=len(active))
