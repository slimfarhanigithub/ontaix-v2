"""Check a captured proposal with the original prompt before any read."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.native.chat_model import ChatModelError
from trial.meter_order import COMMON, RELEASE, allowed
from trial.meter_requests import Source, engine, native_body
from trial.postgres_load import _check

type Plan = Callable[[str], str | None]


def withheld(sql: str, unsupported: bool, permit: Callable[[str], bool] = allowed) -> str | None:
    if unsupported:
        return "unsupported_sql"
    if not permit(sql):
        return "scope"
    return None


class Replay:
    def __init__(self, body: dict, proposal: dict):
        self.body = body
        self.proposal = proposal
        self.used = False

    def complete_json(self, system, user):
        _check(
            not self.used
            and self.body["messages"]
            == [dict(role="system", content=system), dict(role="user", content=user)]
        )
        self.used = True
        if not self.proposal:
            raise ChatModelError("Unusable response.")
        return self.proposal


class Gate(Source):
    def __init__(self, unsupported: bool, plan: Plan, permit: Callable[[str], bool] = allowed):
        self.permit = permit
        super().__init__()
        self.unsupported = unsupported
        self.validate = plan
        self.failure: str | None = None
        self.submitted: str | None = None
        self.error: Exception | None = None

    def plan(self, sql: str) -> str | None:
        try:
            self.failure = withheld(sql, self.unsupported, self.permit)
            if self.failure:
                return self.failure
            self.submitted = sql
            if self.validate(sql) is not None:
                self.failure = "planner"
            return self.failure
        except Exception as exc:
            self.error = exc
            raise


def proposal(job: dict, reply: dict, plan: Plan) -> dict:
    gate = Gate(job["id"].startswith("U"), plan)
    return evaluate(job, reply, gate, RELEASE, native_body)


def evaluate(job: dict, reply: dict, gate: Gate, release: Catalog, body, wrap=lambda text, job: text) -> dict:
    _check(len(reply) == 1)
    if "failed" in reply:
        return dict(failed="unusable")
    if job["arm"] in {"native", "ranked"}:

        class Adapter(Replay):
            def complete_json(self, system, user):
                return super().complete_json(wrap(system, job), user)

        model = Adapter(body(job), reply["proposal"])
        result = engine(model, gate).draft_query(job["question"] + " " + COMMON, release)
        _check(model.used and result.attempts == 1)
        if gate.error is not None:
            raise gate.error
        if isinstance(result, DraftedQuery):
            _check(not result.executed_by_engine and result.sql == gate.submitted and not gate.failure)
            return dict(sql=result.sql)
        if result.failed:
            return dict(failed=gate.failure or "rejected")
        return dict(gap=list(result.missing))
    _check(job["arm"] in {"langchain", "llamaindex"})
    if "gap" in reply:
        return reply
    error = gate.plan(reply["sql"])
    return dict(failed=error) if error else reply
