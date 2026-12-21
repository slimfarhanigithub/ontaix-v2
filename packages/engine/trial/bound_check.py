"""Audit only the one-arm development calibration, with no inference or database connection."""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter_ns

from ontaix_engine.provider_json import decode_response
from trial import bound_examples as author
from trial import bound_path, bound_sqlite_control
from trial.end_to_end import require
from trial.integer_policy import envelope
from trial.local_generation import validate
from trial.meter_score import verify_event
from trial.portable_admission import screen
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_truth import population
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.transfer_replay import inspect

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/bound-operations"
QUESTIONS = "fb32f04ed6928e64a0ec5ada9c3e808a1fcbfdd7b91028bd8bc29b3d8954d859"
REFERENCE = "4b0a5d009ad72b9f438497651161a5de4a296160e4e99f9c7c9ef47c501cb8d7"
GAP = (52, 2)
SEEDS = range(9)


def read(path: Path, pin: str) -> str:
    raw = path.read_text(encoding="utf-8")
    require(_sha(raw) == pin)
    return raw


def registered() -> list[dict]:
    jobs = json.loads(read(ROOT / "bound-questions.json", QUESTIONS))
    require([(r["domain"], r["index"]) for r in jobs] == [(d, i) for d in DOMAINS for i in range(3)])
    for job in jobs:
        r = binding(job["domain"])
        request = bound_path.request(job["question"], r)
        # Preserve schema key order. It may affect the decoder's grammar.
        require(job["request"] == _sha(json.dumps(request, ensure_ascii=True, allow_nan=False)))
    return jobs


def references() -> dict:
    answers = {}
    archive = json.loads(read(ROOT / "bound-reference.json", REFERENCE))
    for job, record in zip(registered(), archive, strict=True):
        d, i = job["domain"], job["index"]
        require(job["question"] == author.BANK[d][i])
        require((d, i) == (record["domain"], record["index"]))
        values = []
        for seed in SEEDS:
            visible = population(d, seed)[0]
            direct = author.expected(d, i, visible)
            other = bound_sqlite_control.expected(d, i, visible)
            require(type(direct) is type(other) and direct == other)
            values.append(direct)
        if (d, i) == GAP:
            require(values == [None] * 9 and record["values"] == author.GAP)
        else:
            require(record["values"] == values and all(type(v) is int for v in values))
            require(len(set(values)) >= 2)
            answers[d, i] = values
    require(len(answers) == 8)
    return answers


def decisions(home: Path) -> list[dict]:
    rows = []
    for n, job in enumerate(registered()):
        pin = job["request"]
        require((home / f"{n}.sent").read_text(encoding="utf-8") == pin)
        capture = decode_response((home / f"{n}.json").read_text(encoding="utf-8"))
        require(
            capture["request"] == pin and type(capture["elapsed_ns"]) is int and capture["elapsed_ns"] > 0
        )
        row: dict = dict(
            domain=job["domain"],
            index=job["index"],
            request=pin,
            elapsed_ns=capture["elapsed_ns"],
            kind="error",
            attempted=None,
            sql=None,
            missing=[],
            parsed=False,
        )
        rows.append(row)
        if "error" in capture:
            require("reply" not in capture)
            row["error"] = capture["error"]
            continue
        reply = capture["reply"]
        validate(reply)
        raw, _ = envelope(reply)
        if raw is not None:
            try:
                row["parsed"] = isinstance(decode_response(raw), dict)
            except (TypeError, ValueError, RecursionError):
                pass
        start = perf_counter_ns()
        choice = bound_path.decide(job["question"], reply, binding(job["domain"]))
        ns = perf_counter_ns() - start
        row.update(
            guard_ns=ns,
            digest=choice.digest,
            kind=choice.kind,
            attempted=choice.attempted,
            sql=choice.sql,
            missing=list(choice.missing),
            finish=reply["choices"][0]["finish_reason"],
            tokens=[reply["usage"][key] for key in ("prompt_tokens", "completion_tokens")],
        )
    return rows


def tasks(rows: list[dict]):
    targets = references()
    for job, row in zip(registered(), rows, strict=True):
        require(all(row[k] == job[k] for k in ("request", "domain", "index")))
        require((row["kind"] == "sql") == bool(row["sql"]))
        if row["sql"]:
            require(row["attempted"] is True and row["parsed"] is True)
            require(screen(row["sql"], binding(row["domain"])) is None)
    for d in DOMAINS:
        for seed in SEEDS:
            for n, row in enumerate(rows):
                key = (d, row["index"])
                if row["domain"] == d and key != GAP and row["kind"] == "sql":
                    yield d, seed, n, row["sql"], targets[key][seed]


def named(row: dict) -> bool:
    return (
        row["kind"] == "gap"
        and row["parsed"] is True
        and row["attempted"] is False
        and row["sql"] is None
        and len(row["missing"]) == 1
        and " ".join(row["missing"][0].casefold().split()) in author.GAP
    )


def replay(rows: list[dict], observations) -> dict:
    source = iter(observations)
    seen: set[str] = set()
    first = next(source)
    require(first["schema"] == "memory" and len(first["audit"]) == 1)
    verify_event(first["audit"][0], seen, "CREATE SCHEMA memory.ops", "t001_setup")
    active = set()
    results: list[dict] = [dict(domain=r["domain"], index=r["index"], kind=r["kind"], cells=[]) for r in rows]
    for d, seed, n, sql, expected in tasks(rows):
        if (d, seed) not in active:
            snapshot(next(source), d, seed, seen, True, fixture=population)
            active.add((d, seed))
        item = next(source)
        require(
            (item["domain"], item["seed"], item["position"], item["request"])
            == (d, seed, n, rows[n]["request"])
        )
        result = inspect(item, sql, seen, expected)
        results[n]["cells"].append(
            dict(
                seed=seed,
                expected=expected,
                observed=item["rows"],
                verdict=result["verdict"],
                ns=sum(e["ns"] for e in item["audit"]),
            )
        )
    end = object()
    require(next(source, end) is end)
    for row, result in zip(rows, results, strict=True):
        cells = result["cells"]
        if (row["domain"], row["index"]) == GAP:
            require(not cells)
            result.update(correct=named(row), attempted=row["attempted"], admitted=row["kind"] == "sql")
        else:
            require(len(cells) == (9 if row["kind"] == "sql" else 0))
            result.update(correct=bool(cells) and all(c["verdict"] == "correct" for c in cells))
    return dict(
        correct=sum(r["correct"] for r in results),
        total=len(results),
        parsed=sum(row["parsed"] for row in rows),
        events=len(seen),
        questions=results,
    )


def audit() -> dict:
    decisions_raw = read(
        ROOT / "bound-decisions.jsonl", "cb0c5419f72ae24bd8576fa5832137fcfa011af5da4fb304b23b15ef44048700"
    )
    evidence_raw = read(
        ROOT / "bound-observations.jsonl", "be04a589903a3def52ef48dd7775395f735c2c28b2cdeec5f66e522d202ed49c"
    )
    result_raw = read(
        ROOT / "bound-results.json", "2c98aa7e39f2f7255665750f16a4dac71cc30a5db9887c12b4f6b7aace8b1236"
    )
    rows = list(map(json.loads, decisions_raw.splitlines()))
    result = replay(rows, map(json.loads, evidence_raw.splitlines()))
    require(result == json.loads(result_raw))
    return result


if __name__ == "__main__":
    result = audit()
    print("Development only", result["correct"], "of", result["total"], "verified events", result["events"])
