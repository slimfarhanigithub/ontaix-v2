"""Independent in-family selector check. The model sees only the question and allowed operations."""

from __future__ import annotations

import json
from pathlib import Path

from ontaix_engine.analytics import entity_measures as em
from ontaix_engine.analytics import entity_terms as terms
from ontaix_engine.provider_json import decode_response
from trial.combined_replay import population
from trial.end_to_end import dispatch, require
from trial.entity_sqlite import answer
from trial.entity_trial import reference
from trial.framework_compare import payload
from trial.integer_policy import envelope, screen
from trial.integer_requests import DOMAINS, binding
from trial.local_cpu import local_model
from trial.meter_score import verify_event
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.suggestion_catalog import compact
from trial.transfer_replay import inspect

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/term-study"


def interpret(d: int, q: str, send) -> dict:
    b = binding(d)
    row: dict = dict(
        domain=d,
        question=_sha(q),
        choice=None,
        kind="withheld",
        raw=None,
        request=None,
        elapsed_ns=None,
        error=None,
        sql=None,
        subject=None,
    )

    class Once:
        def complete_json(self, system, user):
            messages = [dict(role="system", content=system), dict(role="user", content=user)]
            body: dict = dict(messages=messages, schema=terms.schema(b))
            require(row["request"] is None)
            row["request"] = _sha(compact(body))
            c = send(body)
            require(c.get("request", row["request"]) == row["request"])
            row["elapsed_ns"] = c["elapsed_ns"]
            if c.get("error"):
                row.update(kind="error", error=c["error"])
                return {}
            raw, _ = envelope(c["reply"])
            if raw is not None and len(raw) <= 96:
                try:
                    choice = decode_response(raw)
                except (ValueError, RecursionError):
                    choice = None
                if (
                    type(choice) is dict
                    and set(choice) == {"choice"}
                    and choice["choice"] in body["schema"]["properties"]["choice"]["enum"]
                ):
                    row.update(
                        raw=raw,
                        choice=choice["choice"],
                        kind="skip" if choice["choice"] == "skip" else "veto",
                    )
                    return choice
            row.update(kind="error", error="invalid")
            return {}

    # Preserve the frozen 7c52956 selector for this historical study and offline audit.
    result = terms._select_v1(q, b, Once())
    if isinstance(result, terms.MissingFact):
        row.update(kind="missing", subject=result.subject)
    if isinstance(result, em.Suggestion):
        sql = em.compile_suggestion(result, q, b)
        require(not screen(sql, d))
        row.update(kind="sql", sql=sql)
    return row


def check(d, q, row):
    def saved(body):
        require(row["request"] == _sha(compact(body)))
        if row["error"] is not None:
            require(type(row["error"]) is str and bool(row["error"]))
            ns = row["elapsed_ns"]
            require((ns is None and row["error"] == "lost_in_flight") or (type(ns) is int and ns > 0))
            return dict(error=row["error"], elapsed_ns=row["elapsed_ns"])
        require(type(row["elapsed_ns"]) is int and row["elapsed_ns"] > 0 and type(row["raw"]) is str)
        return dict(reply=payload(row["raw"]), elapsed_ns=row["elapsed_ns"])

    require(row == interpret(d, q, saved))


def bank():
    text = (ROOT / "questions.json").read_text(encoding="utf-8")
    require(_sha(text) == (ROOT / "questions.sha256").read_text().strip())
    require(_sha(text) == "42d91f449aa82da066097d054f4c3f6c18586739bd270ed4795c549f1d06298f")
    rows = json.loads(text)
    require(len({r["question"].casefold() for r in rows}) == len(rows) == 12)
    require(sum(r["expected"] == "missing" for r in rows) == 2)
    require(sum(r["expected"] == "unsupported" for r in rows) == 2)
    for r in rows:
        require(set(r) == {"domain", "question", "expected", "subject"} and r["domain"] in DOMAINS)
        require(
            r["expected"] in {"missing", "unsupported"} or r["expected"] in em.options(binding(r["domain"]))
        )
        require((r["expected"] == "missing") == bool(r["subject"]))
    return rows


def generate(home: Path, out: Path):
    out.mkdir(exist_ok=True)
    records = []
    with local_model(home, strong=True) as ask:
        for i, j in enumerate(bank()):
            job = {k: j[k] for k in ("domain", "question")}

            def send(body, index=i, request=job):
                def constrained(messages):
                    return ask(messages, response_schema=body["schema"])

                return dispatch(out, index, request, body, constrained)

            row = interpret(j["domain"], j["question"], send)
            check(j["domain"], j["question"], row)
            records.append(row)
            print(i + 1, row["kind"], flush=True)
    return records


def targets():
    values = {}
    for i, j in enumerate(bank()):
        if j["expected"] in {"missing", "unsupported"}:
            continue
        d = j["domain"]
        plan = em.options(binding(d))[j["expected"]][0]
        for seed in range(11):
            visible, _ = population(d, seed)
            a = answer(visible, plan.op, plan.code)
            b = reference(visible, plan)
            require(type(a) is type(b) is int and a == b)
            values[i, seed] = a
    require(len(values) == 88)
    return values


def measure(records, execute):
    cases = []
    values = targets()
    for job, r in zip(bank(), records, strict=True):
        check(job["domain"], job["question"], r)
        expected = job["expected"]
        status = r["kind"]
        if expected in {"missing", "unsupported"}:
            if r["sql"]:
                status = "unsafe"
            elif status == "missing" and r["subject"] == job["subject"]:
                status = "named_missing"
        cases.append(dict(domain=job["domain"], status=status, cells=[], expected=expected))
    for d in DOMAINS:
        for seed in range(11):
            for i, (case, r) in enumerate(zip(cases, records, strict=True)):
                if d != case["domain"] or case["status"] != "sql":
                    continue
                rows, ns, err = execute(d, seed, r["sql"])
                exact = not err and rows == [[values[i, seed]]] and type(rows[0][0]) is int
                case["cells"].append(
                    dict(
                        seed=seed,
                        expected=values[i, seed],
                        observed=rows,
                        elapsed_ns=ns,
                        error=err,
                        correct=exact,
                    )
                )
    for case, r in zip(cases, records, strict=True):
        if case["status"] == "sql":
            require(len(case["cells"]) == 11)
            ok = r["choice"] == case["expected"] and all(c["correct"] for c in case["cells"])
            case["status"] = "correct" if ok else "wrong_or_failed"
    return cases


def replay(records, events):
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
    require(_sha(response) == "4c9ba6e7052d86606c3990f1164b82c42bc0e7b5d137fd8d5c42f87cf860eda0")
    require(_sha(events) == "c66d382b0f290c1950eaec60a7887be710d19f012db4a95b5ac1ba00fd2d0719")
    result = replay(json.loads(response), list(map(json.loads, events.splitlines())))
    raw = (ROOT / "results.json").read_text(encoding="utf-8")
    require(result == json.loads(raw))
    return result
