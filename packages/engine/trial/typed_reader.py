"""Common preflight for all four paths. This module has no execution capabilities."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics import Selection, compile_query
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.validation import resolve_drafted_sql
from trial.meter_reader import Replay
from trial.meter_requests import engine
from trial.postgres_load import _check
from trial.release_view import allowed_table
from trial.typed_literal import materialize
from trial.typed_requests import ScopedSource, catalog, native_body, question, release

type Plan = Callable[[str], str | None]


def permits(domain: int, sql: str) -> bool:
    cat = catalog(domain)
    result, tree = resolve_drafted_sql(sql, cat)
    return result.ok and single_aggregate(tree) and allowed_table(sql, cat, cat.tables[0].ref)


def evaluate(job: dict, reply: dict, unsupported: bool, plan: Plan) -> dict:
    _check(len(reply) == 1)
    if "failed" in reply:
        return {"failed": "unusable"}
    if "gap" in reply:
        return reply
    d = job["domain"]
    failure = None
    submitted = None
    errors = []

    def guarded(sql):
        nonlocal failure, submitted
        try:
            if unsupported:
                failure = "unsupported"
            elif not permits(d, sql):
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
        model = Replay(native_body(job), reply["proposal"])

        class ReadOnly(ScopedSource):
            def plan(self, sql):
                return guarded(sql)

        draft = engine(model, ReadOnly(d)).draft_query(question(job), catalog(d))
        _check(model.used and draft.attempts == 1)
        if errors:
            raise errors[0]
        if isinstance(draft, DraftedQuery):
            _check(not draft.executed_by_engine and draft.sql == submitted and not failure)
            return {"sql": draft.sql}
        if draft.failed:
            return {"failed": failure or "blocked"}
        return {"gap": list(draft.missing)}
    if job["arm"] in {"typed", "guided"}:
        sql = materialize(compile_query(Selection.model_validate(reply["selection"]), release(d)))
    else:
        _check(job["arm"] in {"langchain", "llamaindex"})
        sql = reply["sql"].strip().rstrip(";")
    error = guarded(sql)
    return {"failed": error} if error else {"sql": sql}
