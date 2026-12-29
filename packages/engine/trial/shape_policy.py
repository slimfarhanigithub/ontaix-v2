"""Data-blind eligibility and common preflight for two approved release shapes."""

from __future__ import annotations

import logging
from threading import get_ident

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics import calculation_planner, related_planner
from ontaix_engine.analytics.calculation import compile_calculation
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.feedback import _stage
from ontaix_engine.analytics.related import compile_related
from ontaix_engine.draft_sources import logical_tables
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.provider_json import decode_response
from ontaix_engine.validation import resolve_drafted_sql
from trial import shape_requests
from trial.meter_reader import Replay
from trial.meter_requests import engine
from trial.postgres_load import _check, _sha
from trial.shape_requests import linked, release
from trial.typed_literal import materialize
from trial.typed_reader import Plan


def parse(raw: str | None, r: EventRelease) -> dict:
    if r == release(31):
        return related_planner.parse(raw, linked())[0]
    _check(r == release(30))
    return calculation_planner.parse(raw, r)


def _screen(sql: str, d: int, requests) -> str | None:
    c = requests.catalog(d)
    checked, tree = resolve_drafted_sql(sql, c)
    if not checked.ok or not isinstance(tree, exp.Select):
        return "scope_or_binding"
    (original,) = sqlglot.parse(sql, read="trino")
    if not isinstance(original, exp.Select):
        return "scope_or_binding"
    local = logical_tables(original)
    physical = {(t.catalog, t.db, t.name) for t in original.find_all(exp.Table) if id(t) not in local}
    permitted = {(t.ref.source, t.ref.schema_name, t.ref.table) for t in c.tables}
    if not physical or not physical <= permitted or {".".join(t) for t in physical} != set(checked.tables):
        return "scope_or_binding"
    return None if single_aggregate(tree) else "result"


def screen(sql: str, d: int, *, requests=shape_requests) -> str | None:
    log = logging.getLogger("sqlglot")
    thread = get_ident()

    def quiet(record: logging.LogRecord) -> bool:
        return record.thread != thread

    log.addFilter(quiet)
    try:
        try:
            return _screen(sql, d, requests)
        except (SqlglotError, ValueError):
            return "scope_or_binding"
    finally:
        log.removeFilter(quiet)


def _structural(job: dict, raw: str | None) -> str | None:
    d = job["domain"]
    return related_planner.parse(raw, linked())[1] if d == 31 else _stage(raw, release(d))


def capture(job: dict, reply: dict, raw: str | None, *, screen=screen, correction=_structural) -> dict:
    d, arm = job["domain"], job["arm"]
    hint = None
    saved = reply
    sql = reply.get("proposal", reply).get("sql")
    attempted = bool(sql) or "calculation" in reply
    if "failed" in reply and arm in ("native", "composed") and raw:
        try:
            obj = decode_response(raw)
            attempted = isinstance(obj, dict) and (
                ("result" in obj and arm == "composed")
                or (isinstance(obj.get("sql"), str) and bool(obj["sql"].strip()))
            )
        except ValueError:
            pass
    if arm == "composed":
        if "failed" in reply:
            hint = correction(job, raw)
    elif (
        arm in ("llamaindex", "langchain")
        and "sql" in reply
        or arm == "native"
        and reply.get("proposal", {}).get("answerable") is True
    ) and (not isinstance(sql, str) or not sql.strip()):
        attempted = False
        saved = {"failed": "empty_sql"}
    elif sql:
        if arm == "native" and reply["proposal"].get("answerable") is not True:
            reason = "contradiction"
        else:
            reason = screen(sql, d)
        if reason is not None:
            saved = {"rejected": reason}
            if reason == "result":
                hint = "result"
    record = dict(
        reply=saved, hint=None if "parent" in job else hint, attempted=attempted, no_content=not raw
    )
    if raw is not None and ("failed" in saved or "rejected" in saved):
        record["rejected_sha256"] = _sha(raw)
    return record


def _compile(obj: dict, d: int) -> str:
    return materialize(compile_related(obj, linked()) if d == 31 else compile_calculation(obj, release(d)))


def prepare(
    job: dict,
    end: dict,
    unavailable: bool,
    plan: Plan,
    *,
    requests=shape_requests,
    screen=screen,
    compile_sql=_compile,
) -> dict:
    reply = end["reply"]
    _check(len(reply) == 1)
    if "failed" in reply:
        return {"failed": "unusable"}
    if "rejected" in reply:
        return {"failed": "blocked"}
    if "gap" in reply or "unsupported" in reply:
        return reply
    d = job["domain"]
    failure = None
    submitted = None
    errors = []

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
            errors.append(exc)
            raise

    if job["arm"] == "native":
        model = Replay(requests.own(job), reply["proposal"])

        class ReadOnly(requests.Scoped):
            def plan(self, sql):
                return guarded(sql)

        draft = engine(model, ReadOnly(d)).draft_query(requests.question(job), requests.catalog(d))
        _check(model.used and draft.attempts == 1)
        if errors:
            raise errors[0]
        if isinstance(draft, DraftedQuery):
            _check(not draft.executed_by_engine and draft.sql == submitted and not failure)
            return {"sql": draft.sql}
        if draft.failed:
            return {"failed": failure or "blocked"}
        return {"gap": list(draft.missing)}
    if job["arm"] == "composed":
        obj = reply["calculation"]
        sql = compile_sql(obj, d)
    else:
        _check(job["arm"] in {"langchain", "llamaindex"})
        sql = reply["sql"].strip().rstrip(";")
    error = guarded(sql)
    return {"failed": error} if error else {"sql": sql}
