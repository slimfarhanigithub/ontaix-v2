"""Static prepared-query checks for the composition diagnostic. No database access."""

from ontaix_engine.analytics.calculation import compile_calculation
from trial.postgres_load import _check
from trial.typed_literal import materialize
from trial.typed_reader import Plan, permits
from trial.typed_requests import release


def evaluate(job: dict, reply: dict, unavailable: bool, plan: Plan) -> dict:
    _check(len(reply) == 1 and job["arm"] == "composed")
    if "gap" in reply or "unsupported" in reply:
        return reply
    if "failed" in reply:
        return {"failed": "unusable"}
    _check("calculation" in reply)
    if unavailable:
        return {"failed": "unsupported"}
    domain = job["domain"]
    prepared = compile_calculation(reply["calculation"], release(domain))
    sql = materialize(prepared)
    if not permits(domain, sql):
        return {"failed": "blocked"}
    if plan(sql) is not None:
        return {"failed": "planner"}
    return {"sql": sql}
