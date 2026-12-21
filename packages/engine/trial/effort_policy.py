"""Shared release screening with the optional program planner."""

from __future__ import annotations

from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.program_planner import review
from trial import effort_requests, shape_policy
from trial.effort_requests import binding
from trial.typed_literal import materialize
from trial.typed_reader import Plan


def screen(sql: str, d: int) -> str | None:
    return shape_policy.screen(sql, d, requests=effort_requests)


def parse(job: dict, raw: str | None) -> dict:
    return review(job["question"], binding(job["domain"]), raw)[0]


def _hint(job: dict, raw: str | None) -> str | None:
    return review(job["question"], binding(job["domain"]), raw)[1]


def capture(job: dict, reply: dict, raw: str | None) -> dict:
    return shape_policy.capture(job, reply, raw, screen=screen, correction=_hint)


def _compile(obj: dict, d: int) -> str:
    return materialize(compile_program(obj, binding(d)))


def prepare(job: dict, end: dict, unavailable: bool, plan: Plan) -> dict:
    return shape_policy.prepare(
        job, end, unavailable, plan, requests=effort_requests, screen=screen, compile_sql=_compile
    )
