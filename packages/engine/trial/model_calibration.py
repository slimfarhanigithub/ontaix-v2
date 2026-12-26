"""Short native-only calibration. Neither provider nor database is needed for offline scoring."""

from __future__ import annotations

import json
import re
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
            kind = row["kind"]
            require(kind in {"error", "blocked", "incomplete", "sql", "invalid", "gap"})
            elapsed = row["elapsed_ns"]
            require(type(elapsed) is int and elapsed > 0 or (kind == "error" and elapsed is None))
            if kind == "error":
                require(type(row["error"]) is str and bool(row["error"]))
                require(row["attempted"] is row["digest"] is row["tokens"] is None)
            else:
                require(type(row["attempted"]) is bool and row["error"] is None)
                require(
                    type(row["digest"]) is str and re.fullmatch(r"[a-f0-9]{64}", row["digest"]) is not None
                )
                tokens: list[int] = row["tokens"]
                require(isinstance(tokens, list) and len(tokens) == 2 and all(type(n) is int for n in tokens))
                require(0 < tokens[0] <= 8192 - 512 and 0 <= tokens[1] <= 512)
            if kind == "gap":
                require(row["attempted"] is False and type(row["missing"]) is list and bool(row["missing"]))
                require(all(type(s) is str and s.strip() for s in row["missing"]))
            else:
                require(row["missing"] == [])
            require((type(row["sql"]) is str and bool(row["sql"])) if kind == "sql" else row["sql"] is None)
            if row["sql"]:
                require(row["attempted"] and screen(row["sql"], j["domain"]) is None)


def measure(records, execute):
    require(set(records) == set(MODELS) and all(len(records[k]) == 4 for k in MODELS))
    verify(records)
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


def audit() -> dict:
    response = (ROOT / "decisions.json").read_text(encoding="utf-8")
    events = (ROOT / "controls.jsonl").read_text(encoding="utf-8")
    require(_sha(response) == "5fafcaeaaf820da557709bb7239bb943e04f836a682ce14687ef78026c8335c4")
    require(_sha(events) == "4ce605c628b1f93271d8020e1e436273abb4fff04c75ad11d91558f102551b7f")
    result = replay(json.loads(response), list(map(json.loads, events.splitlines())))
    raw = (ROOT / "results.json").read_text(encoding="utf-8")
    require(result == json.loads(raw))
    return result
