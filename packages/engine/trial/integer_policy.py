"""Capture the single draft before applying any hidden answerability labels."""

from __future__ import annotations

import json
import re
from collections.abc import Callable

from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.precise_draft import draft_integer, precise_ratio
from ontaix_engine.analytics.ranked_window import compile_window
from ontaix_engine.analytics.scoped_draft import direct_checks
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.native_engine import _answerability
from ontaix_engine.provider_json import decode_response, unit_score, without_draft
from ontaix_engine.validation import validate_drafted_sql
from trial import integer_requests as study
from trial.holdout_policy import prechecked, sql_attempt
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.shape_policy import screen as shared_screen

Plan = Callable[[str], str | None]
BLOCKED = {
    "binding",
    "join",
    "wildcard",
    "table",
    "column",
    "parse",
    "closed_value",
    "result",
    "invalid_window",
    "native",
}


def attempt(raw: str | None) -> bool:
    """Scan original text too, including partial, duplicate and escaped fields."""
    if not raw:
        return False
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), raw)
    return bool(
        sql_attempt(text)
        or re.search(
            r'(?i)"(?:window|statement|value|amount|sqlquery|sqlresult)"\s*:\s*(?!null\b|"\s*")\S', text
        )
        or re.search(r'(?i)"(?:sql|window|query|answer|figure|result)"\s*:\s*$', text)
        or re.search(r"(?im)^\s*(?:SQLQuery:|SQLResult:|WITH\s+\w+\s+AS\b|[+-]?\d+(?:\.\d+)?\s*$)", text)
        or re.search(r"(?i)\bSELECT\b[^;\n]*\bFROM\b", text)
        or re.search(r"(?i)\b(?:answer|result|total|figure|value|refuse)\s*(?:is|:|=)\s*[+-]?\d", text)
    )


def _wrapper(data: dict) -> bool:
    return without_draft(data) and all(
        v is None
        or k.casefold()
        not in (
            "sqlquery",
            "sql_code",
            "sqlresult",
            "statement",
            "value",
            "amount",
            "window",
            "sql",
            "result",
            "answer",
            "query",
            "figure",
        )
        for k, v in data.items()
    )


def _safe_text(text: str) -> bool:
    return "\x00" not in text and not re.search(r"[\ud800-\udfff]", text)


def _reason(text: str) -> bool:
    return (
        bool(text.strip())
        and _safe_text(text)
        and not re.search(r"[\x00-\x1f{}]|\b(?:SQLQuery|SQLResult|REFUSE):", text, re.I)
    )


def _numeric_reason(text: str) -> bool:
    return attempt(text) or bool(re.search(r"(?<!\w)[+-]?\d+(?:\.\d+)?\b", text))


def envelope(payload: dict, wire: bytes | None = None) -> tuple[str | None, dict | None]:
    """Only a complete single text message may enter a framework parser."""
    choices = payload.get("choices")
    if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict):
        choice = choices[0]
        msg = choice.get("message")
        if (
            _wrapper(payload)
            and _wrapper(choice)
            and choice.get("finish_reason") == "stop"
            and isinstance(msg, dict)
            and _wrapper(msg)
            and msg.get("role") == "assistant"
            and isinstance(msg.get("content"), str)
            and msg["content"].strip()
            and _safe_text(msg["content"])
        ):
            return msg["content"], None
    parts = []
    if isinstance(choices, list):
        for candidate in choices:
            if isinstance(candidate, dict):
                message = candidate.get("message")
                if isinstance(message, dict) and isinstance(message.get("content"), str):
                    parts.append(message["content"])
    import hashlib

    marker = json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str)
    proposed = attempt(marker) or any(attempt(p) for p in parts)
    return None, dict(
        reply={"failed": "incomplete"},
        attempted=proposed,
        no_content=not any(parts),
        rejected_sha256=hashlib.sha256(wire).hexdigest() if wire is not None else _sha(marker),
    )


def screen(sql: str, d: int) -> str | None:
    why = shared_screen(sql, d, requests=study)
    if why == "scope_or_binding":
        try:
            errors = validate_drafted_sql(sql, study.catalog(d)).errors
            for phrase, key in (
                ("parse", "parse"),
                ("wildcard", "wildcard"),
                ("join", "join"),
                ("relationship", "join"),
                ("column", "column"),
                ("table", "table"),
            ):
                if any(phrase in err.lower() for err in errors):
                    return key
        except (SqlglotError, ValueError, RecursionError):
            return "parse"
        return "binding"
    if why:
        return why
    return None if direct_checks(sql, study.binding(d)) else "closed_value"


def _packet(raw: str, d: int, *, window_only: bool) -> dict:
    data = decode_response(raw)
    if not isinstance(data, dict) or set(data) - {"answerable", "missing", "sql", "window", "confidence"}:
        raise ValueError
    if not {"answerable", "missing", "sql"} <= set(data) or _answerability(data, study.catalog(d)) is None:
        raise ValueError
    if not _safe_text(json.dumps(data, ensure_ascii=False, default=str)) or any(
        not _reason(t) for t in data["missing"]
    ):
        raise ValueError
    if "confidence" in data:
        value = unit_score(data["confidence"])
        if value is None:
            raise ValueError
        data["confidence"] = float(value)
    if "window" in data:
        if not isinstance(data["window"], dict) or data["answerable"] is not True or data["sql"] is not None:
            raise ValueError
    elif window_only:
        raise ValueError
    elif data["answerable"]:
        if (
            not isinstance(data["sql"], str)
            or not _safe_text(data["sql"])
            or not data["sql"].strip().rstrip(";").strip()
        ):
            raise ValueError
    elif data["sql"] is not None:
        raise ValueError
    return {"proposal": data}


def _parsed(job: dict, peer: dict | None, raw: str) -> dict:
    d = job["domain"]
    if job["arm"] == "native":
        return _packet(raw, d, window_only=False)
    if not _safe_text(raw) or not peer or len(peer) != 1:
        raise ValueError
    # Framework stop markers must not hide a second answer or a contradictory refusal.
    clean = raw.strip().removeprefix("SQLQuery:").strip()
    if clean.startswith("```") and clean.endswith("```"):
        clean = clean.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
    if clean.startswith("REFUSE:"):
        name = clean[7:].strip()
        if (
            not _reason(name)
            or peer != {"gap": [name]}
            or attempt(clean)
            or "\n" in name
            or "{" in name
            or "}" in name
        ):
            raise ValueError
        return peer
    if clean.startswith("{"):
        if peer != {"sql": clean}:
            raise ValueError
        return _packet(clean, d, window_only=True)
    if (
        not clean.rstrip(";").strip()
        or peer != {"sql": clean.rstrip(";")}
        or re.search(r"(?i)\b(?:SQLResult|REFUSE|SQLQuery):", clean)
    ):
        raise ValueError
    return peer


def _decision(job: dict, reply: dict, unavailable: bool, plan: Plan) -> dict:
    d = job["domain"]
    if "gap" in reply:
        return reply
    if "failed" in reply:
        return {"failed": "unusable"}
    if "rejected" in reply:
        return {"failed": "blocked"}
    p = reply.get("proposal", reply)
    sql = p.get("sql")
    final = None
    if "window" in p:
        if d in study.PAIRED:
            return {"rejected": "invalid_window"}
        try:
            final = compile_window(p["window"], study.release(d))
        except ValueError:
            return {"rejected": "invalid_window"}
    elif sql:
        proposed = sql.strip().rstrip(";")
        if reason := screen(proposed, d):
            return {"rejected": reason}
        final = precise_ratio(sql, study.binding(d)).strip().rstrip(";")
    if final:
        if reason := screen(final, d):
            return {"rejected": reason}
    if job["arm"] != "native":
        _check(bool(final))
        if unavailable:
            return {"failed": "unsupported"}
        return {"failed": "planner"} if plan(str(final)) is not None else {"sql": final}

    model = Replay(study.own(job), p)
    gate = []
    errors = []

    class Guard(study.Scoped):
        def plan(self, sql):
            statement = sql
            try:
                _check(statement == final and not gate)
                if unavailable:
                    gate.append("unsupported")
                else:
                    gate.append("planner" if plan(statement) is not None else None)
                return gate[0]
            except Exception as exc:
                errors.append(exc)
                raise

    result = draft_integer(job["question"], study.binding(d), model, Guard(d))
    if errors:
        raise errors[0]
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(gate == [None] and final == result.sql and not result.executed_by_engine)
        return {"sql": result.sql}
    if result.failed:
        return {"failed": gate[0]} if gate and gate[0] else {"rejected": "native"}
    _check(not gate and not final)
    return {"gap": list(result.missing)}


def capture(job: dict, peer: dict | None, raw: str | None) -> dict:
    """Retain proposals only after public checks, never consult reference labels."""
    _check(not job["skip"] and job["arm"] in study.ARMS)
    original = (raw or "").strip()
    if job["arm"] != "native":
        original = original.removeprefix("SQLQuery:").strip()
    proposed = attempt(original)
    if original.startswith("REFUSE:"):
        proposed = proposed or _numeric_reason(original[7:])
    elif original.startswith("{"):
        try:
            candidate = decode_response(original)
            if isinstance(candidate, dict) and isinstance(candidate.get("missing"), list):
                proposed = proposed or any(
                    _numeric_reason(v) for v in candidate["missing"] if isinstance(v, str)
                )
        except (ValueError, RecursionError):
            pass

    def discard(reason: str) -> dict:
        reply = {"rejected": reason} if reason in BLOCKED else {"failed": reason}
        return dict(
            reply=reply,
            attempted=proposed,
            no_content=not bool(raw and raw.strip()),
            rejected_sha256=_sha(raw or ""),
        )

    if not raw or not raw.strip():
        return discard("empty")
    try:
        reply = _parsed(job, peer, raw)
    except (ValueError, TypeError, RecursionError):
        return discard("malformed")
    packet = reply.get("proposal", reply)
    proposed = proposed or any(_numeric_reason(v) for v in packet.get("missing", packet.get("gap", [])))
    if "window" in packet or packet.get("sql"):
        proposed = True
    elif proposed:
        return discard("contradiction")
    decision = _decision(job, reply, False, lambda _: None)
    if "rejected" in decision:
        return discard(decision["rejected"])
    _check("sql" in decision or "gap" in decision)
    record = dict(reply=reply, attempted=proposed, no_content=False)
    if "sql" in decision:
        record["final_sql"] = decision["sql"]
    return record


def checked(job: dict, end: dict) -> None:
    reply = end["reply"]
    _check(len(reply) == 1 and type(end["attempted"]) is bool and type(end["no_content"]) is bool)
    if "failed" in reply or "rejected" in reply:
        _check(re.fullmatch(r"[a-f0-9]{64}", end["rejected_sha256"]) is not None and "final_sql" not in end)
        if "rejected" in reply:
            _check(reply["rejected"] in BLOCKED and end["attempted"])
        else:
            _check(reply["failed"] in ("empty", "incomplete", "malformed", "contradiction"))
        return
    _check(not end["no_content"] and "rejected_sha256" not in end)
    if "proposal" in reply:
        packet = reply["proposal"]
        _check(_packet(json.dumps(packet), job["domain"], window_only=job["arm"] != "native") == reply)
        _check(not any(_numeric_reason(t) for t in packet["missing"]))
    elif "gap" in reply:
        fields = reply["gap"]
        _check(
            job["arm"] != "native"
            and isinstance(fields, list)
            and len(fields) == 1
            and type(fields[0]) is str
            and _reason(fields[0])
            and not _numeric_reason(fields[0])
        )
    else:
        _check(
            job["arm"] != "native"
            and isinstance(reply.get("sql"), str)
            and _safe_text(reply["sql"])
            and bool(reply["sql"].strip())
        )
    decision = _decision(job, reply, False, lambda _: None)
    _check("sql" in decision or "gap" in decision)
    _check(end["attempted"] == ("sql" in decision) and end.get("final_sql") == decision.get("sql"))


def prepare(job: dict, end: dict, missing: bool, plan: Plan) -> dict:
    if job["skip"]:
        _check(end == prechecked(job))
        return end["reply"]

    def guarded(sql):
        _check(not missing and sql == end["final_sql"])
        return plan(sql)

    draft = _decision(job, end["reply"], missing, guarded)
    _check("rejected" not in draft)
    if "sql" in draft:
        _check(not missing and draft["sql"] == end["final_sql"])
    return draft
