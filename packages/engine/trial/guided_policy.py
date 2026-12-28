"""Shared structural gate. No answer keys, source reads, truth functions or provider access."""

from __future__ import annotations

import logging
from threading import get_ident

from ontaix_engine.analytics.feedback import _stage
from ontaix_engine.native.aggregate import FEEDBACK, single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial.postgres_load import _check
from trial.release_view import allowed_table
from trial.typed_requests import catalog, release

SHAPE = (
    " Use a single numeric outer aggregate COUNT, COUNT_IF, SUM or AVG."
    " Put any other aggregates, grouping and windows in subqueries."
    " Use only the scoped release. Refuse unavailable facts or areas."
)


def sql_job(job: dict) -> dict:
    hint = job.get("hint")
    _check(job["arm"] in ("native", "langchain", "llamaindex") and hint in (None, "result"))
    instruction = SHAPE + (
        " Rebuild after a validation failure. Keep all conditions. " + FEEDBACK if hint else ""
    )
    return dict(job, question=job["question"] + instruction)


def screen(job: dict, reply: dict, raw: str | None) -> tuple[dict, str | None]:
    d = job["domain"]
    if job["arm"] == "composed":
        stage = _stage(raw, release(d)) if "failed" in reply else None
        return reply, stage
    _check(job["arm"] in ("native", "langchain", "llamaindex"))
    sql = reply.get("proposal", reply).get("sql")
    if not sql:
        return reply, None
    if job["arm"] == "native" and reply["proposal"].get("answerable") is not True:
        return {"rejected": "contradiction"}, None
    # SQLGlot warns with the original statement for unsupported dialect syntax.
    # This collector runs before any rejected content can be persisted.
    logger = logging.getLogger("sqlglot")
    thread = get_ident()

    def other_thread(event: logging.LogRecord) -> bool:
        return event.thread != thread

    logger.addFilter(other_thread)
    try:
        return _sql(d, reply, sql)
    finally:
        logger.removeFilter(other_thread)


def _sql(d: int, reply: dict, sql: str) -> tuple[dict, str | None]:
    cat = catalog(d)
    checked, tree = resolve_drafted_sql(sql, cat)
    if not checked.ok or not allowed_table(sql, cat, cat.tables[0].ref):
        return {"rejected": "scope_or_binding"}, None
    if not single_aggregate(tree):
        return {"rejected": "result"}, "result"
    return reply, None
