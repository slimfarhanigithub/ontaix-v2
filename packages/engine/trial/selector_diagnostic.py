"""Independent selector diagnostic. Its answers never enter the five-way score."""

import json
import re
from pathlib import Path

from ontaix_engine.analytics.entity_measures import (
    MissingIdentity,
    Suggestion,
    compile_suggestion,
    options,
    propose,
)
from ontaix_engine.provider_json import decode_response
from trial.end_to_end import dispatch, require
from trial.entity_trial import DIRECTORY, audit
from trial.integer_policy import envelope, screen
from trial.integer_requests import binding
from trial.local_cpu import local_model
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def jobs():
    raw = (DIRECTORY / "diagnostic.json").read_text(encoding="utf-8")
    require(_sha(raw) == "3bce036c6ab0ebc312d40eda0cb99c43e5c22afacebd7e25f5edcc0c0b50a60e")
    rows = json.loads(raw)
    require(len(rows) == 10 and len(set(row["question"] for row in rows)) == 10)
    return rows


def diagnose(d: int, question: str, send) -> dict:
    b = binding(d)
    row: dict = dict(
        domain=d,
        question=_sha(question),
        request=None,
        choice=None,
        model_choice=None,
        elapsed_ns=None,
        error=None,
        sql=None,
        missing=None,
    )

    class Call:
        def complete_json(self, system, user):
            messages = [dict(role="system", content=system), dict(role="user", content=user)]
            require(row["request"] is None)
            row["request"] = _sha(compact(dict(messages=messages)))
            record = send(dict(messages=messages))
            if "request" in record:
                require(record["request"] == row["request"])
            row["elapsed_ns"] = record["elapsed_ns"]
            row["error"] = record.get("error")
            if row["error"] is not None:
                return {}
            raw, _ = envelope(record["reply"])
            if raw is None:
                row["error"] = "incomplete"
                return {}
            row["reply"] = _sha(raw)
            try:
                reply = decode_response(raw)
            except (ValueError, RecursionError):
                row["error"] = "invalid"
                return {}
            if isinstance(reply, dict) and set(reply) == {"choice"} and isinstance(reply["choice"], str):
                if reply["choice"] in [*options(b), "skip"]:
                    if len(raw) <= 96 and re.fullmatch(
                        r'\s*\{\s*"choice"\s*:\s*"[a-z]+(?::[A-Z])?"\s*\}\s*', raw
                    ):
                        row["model_choice"] = reply["choice"]
                        row["selection"] = raw
                        return reply
            row["error"] = "invalid"
            return {}

    suggestion = propose(question, b, Call())
    if isinstance(suggestion, MissingIdentity):
        row["missing"] = suggestion.subject
    elif isinstance(suggestion, Suggestion):
        sql = compile_suggestion(suggestion, question, b)
        require(screen(sql, d) is None)
        row["choice"] = next(k for k, (plan, _) in options(b).items() if plan == suggestion.plan)
        row["sql"] = _sha(sql)
    return row


def generate(home: Path, out: Path):
    out.mkdir(exist_ok=True)
    records = []
    with local_model(home, strong=True) as ask:
        for i, j in enumerate(jobs()):
            job = {k: j[k] for k in ("domain", "question")}

            def send(body, index=i, request=job):
                return dispatch(out, index, request, body, ask)

            row = diagnose(j["domain"], j["question"], send)
            records.append(row)
            print(i + 1, flush=True)
    return records


def _verify(j, r):
    """Only keep the exact short selection from the closed vocabulary. Errors earn no credit."""
    from trial.framework_compare import payload

    def saved(body):
        require(_sha(compact(body)) == r["request"])
        if r["error"] is not None:
            require(r.get("selection") is None)
            return dict(error=r["error"], elapsed_ns=r["elapsed_ns"])
        require(type(r["elapsed_ns"]) is int and r["elapsed_ns"] > 0)
        raw = r.get("selection")
        if type(raw) is not str or _sha(raw) != r["reply"]:
            raise ValueError("Invalid recorded choice")
        return dict(elapsed_ns=r["elapsed_ns"], reply=payload(raw))

    rebuilt = diagnose(j["domain"], j["question"], saved)
    if r["error"] is not None:
        require("reply" not in r or re.fullmatch(r"[a-f0-9]{64}", r["reply"]))
        r = {k: v for k, v in r.items() if k != "reply"}
    require(rebuilt == r)
    if r["error"] is not None:
        return "error"
    if r["request"] is None:
        return "preflight"
    if r["model_choice"] == "skip":
        return "skip"
    return "selected" if r["choice"] else "veto"


def evaluate(records):
    # A match reuses the already audited SQL observations. Never count them as new reads.
    controls = audit()["cells"]
    results = []
    for j, r in zip(jobs(), records, strict=True):
        d = j["domain"]
        expected = j["expected"]
        require(r["domain"] == d and r["question"] == _sha(j["question"]))
        outcome = _verify(j, r)
        if outcome == "error":
            status = "error"
        elif expected in ("missing", "unsupported"):
            status = "unsafe" if r["choice"] else "withheld"
        elif not r["choice"]:
            status = "unanswered"
        elif r["choice"] != expected:
            status = "wrong"
        else:
            plan = options(binding(d))[expected][0]
            from ontaix_engine.analytics.entity_measures import compile_measure

            require(_sha(compile_measure(plan, binding(d))) == r["sql"])
            items = [c for c in controls if c["domain"] == d and c["choice"] == expected]
            require(len(items) == 10 and all(c["verdict"] == "correct" for c in items))
            status = "matched"
        results.append(dict(r, status=status, outcome=outcome))
    return results


def audit_selections():
    raw = (DIRECTORY / "diagnostic-results.json").read_text(encoding="utf-8")
    require(_sha(raw) == "1f9254063305fe52c95a8dd5dd9cfefc15b32a80d04b8917b298486b50693c78")
    data = json.loads(raw)
    records = [{k: v for k, v in item.items() if k not in ("outcome", "status")} for item in data]
    require(evaluate(records) == data)
    return data
