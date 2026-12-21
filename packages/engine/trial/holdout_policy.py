"""A common policy for a preregistered one-call SQL comparison."""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import direct_checks, draft_scalar
from ontaix_engine.models.draft import DraftedQuery
from trial import holdout_requests as study
from trial import shape_policy as shared
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.typed_reader import Plan


def screen(sql: str, d: int) -> str | None:
    why = shared.screen(sql, d, requests=study)
    if why:
        return why
    return None if direct_checks(sql, study.binding(d)) else "closed_value"


def sql_attempt(raw: str | None) -> bool:
    """Notice visible attempts even if a response was truncated or the envelope was malformed."""
    if not raw:
        return False
    # Match statement starts and competing numerical fields, not a verb
    # inside a plain-language explanation of a missing fact.
    return bool(
        re.search(r"(?im)^\s*(?:SQLQuery:\s*)?(?:SELECT\b|WITH\s+\w+\s+AS\s*\()", raw)
        or re.search(r'(?i)"(?:sql|sql_code|query|answer|figure|result)"\s*:\s*(?!null\b|"\s*")\S', raw)
        or re.fullmatch(r"\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\s*", raw)
        or re.search(r"(?i)\bSELECT\s*(?:\(|\d|\*|(?:count|sum|avg|min|max)\s*\()", raw)
    )


def capture(job: dict, reply: dict, raw: str | None) -> dict:
    _check(not job["skip"] and job["arm"] in study.ARMS)
    record = shared.capture(job, reply, raw or None, screen=screen)
    record.pop("hint")
    if sql_attempt(raw) and not record["attempted"]:
        record["attempted"] = True
        record["reply"] = {"failed": "malformed"}
        record["rejected_sha256"] = _sha(raw or "")
    return record


def prechecked(job: dict) -> dict:
    _check(job["skip"] and job["arm"] in study.ARMS)
    return dict(index=None, reply={"gap": [job["skip"]]}, attempted=False, prechecked=True)


def prepare(job: dict, end: dict, unavailable: bool, plan: Plan) -> dict:
    reply = end["reply"]
    _check(len(reply) == 1)
    if job["skip"]:
        _check(end == prechecked(job))
        return reply
    if "failed" in reply:
        return {"failed": "unusable"}
    if "rejected" in reply:
        return {"failed": "blocked"}
    if "gap" in reply:
        return reply
    d = job["domain"]
    failure = None
    submitted = None
    exceptions = []

    def guarded(sql):
        nonlocal failure, submitted
        try:
            if unavailable:
                failure = "unsupported"
            elif screen(sql, d) is not None:
                failure = "blocked"
            else:
                submitted = sql
                if plan(sql) is not None:
                    failure = "planner"
            return failure
        except Exception as exc:
            exceptions.append(exc)
            raise

    if job["arm"] == "native":
        model = Replay(study.own(job), reply["proposal"])

        class ReadOnly(study.Scoped):
            def plan(self, sql):
                return guarded(sql)

        result = draft_scalar(job["question"], study.binding(d), model, ReadOnly(d))
        _check(model.used and result.attempts == 1)
        if exceptions:
            raise exceptions[0]
        if isinstance(result, DraftedQuery):
            _check(not result.executed_by_engine and result.sql == submitted and not failure)
            return {"sql": result.sql}
        if result.failed:
            return {"failed": failure or "blocked"}
        return {"gap": list(result.missing)}
    _check(job["arm"] in study.ARMS[1:])
    sql = reply["sql"].strip().rstrip(";")
    error = guarded(sql)
    return {"failed": error} if error else {"sql": sql}
