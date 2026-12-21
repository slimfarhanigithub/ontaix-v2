"""Shorter drafting requests on the same scoped catalogs and complete question bank."""

from __future__ import annotations

from ontaix_engine.analytics.concise_draft import draft_concise_report, guidance
from ontaix_engine.models.draft import DraftRefused
from ontaix_engine.native import prompts
from trial import integer_requests as current
from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.rank_preflight import Capture
from trial.suggestion_catalog import compact


def own(job: dict) -> dict:
    d = job["domain"]
    study = bank(d)
    r = study.binding(d)
    model = Capture()
    result = draft_concise_report(job["question"], r, model, study.Scoped(d))
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1)
    if not model.body:
        raise ValueError("Missing request")
    _check(model.body["messages"][0] == dict(role="system", content=prompts.DRAFT_QUERY + "\n" + guidance(r)))
    return model.body


def peer(job: dict) -> dict:
    d = job["domain"]
    study = bank(d)
    suffix = " For SQL and refusals omit the JSON envelope. " + current.PEER_FORMAT + current.PEER_WINDOW
    # Append only to the trusted template. The question can itself quote a plan.
    question = study.question(job) + " " + guidance(study.binding(d)) + suffix
    return dict(arm=job["arm"], context=study.context(d), question=question)


def validate(job: dict, body: dict):
    d = job["domain"]
    study = bank(d)
    rendered = "\n".join(m["content"] for m in body["messages"])
    _check(
        all(
            rendered.count(t) == 1
            for t in (study.question(job), study.context(d), guidance(study.binding(d)))
        )
    )
    _check(len(compact(body).encode()) <= 8500 and not {"tools", "functions"} & body.keys())
    if job["arm"] == "native":
        _check(body == own(job))
    else:
        _check(set(body) == {"messages"} and rendered.count(peer(job)["question"]) == 1)
