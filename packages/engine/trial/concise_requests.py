"""Shorter drafting requests on the same scoped catalogs and complete question bank."""

from __future__ import annotations

from ontaix_engine.analytics.active_weeks import draft_week_report, week_guidance
from ontaix_engine.analytics.concise_draft import draft_concise_report, guidance
from ontaix_engine.models.draft import DraftRefused
from ontaix_engine.native import prompts
from trial import integer_requests as current
from trial.contributor_study import bank
from trial.postgres_load import _check
from trial.rank_preflight import Capture
from trial.suggestion_catalog import compact


def own(job: dict, *, entity_ranks: bool = False, weekly: bool = False) -> dict:
    d = job["domain"]
    study = bank(d)
    r = study.binding(d)
    model = Capture()
    if weekly:
        result = draft_week_report(job["question"], r, model, study.Scoped(d))
    else:
        result = draft_concise_report(job["question"], r, model, study.Scoped(d), entity_ranks=entity_ranks)
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1)
    if not model.body:
        raise ValueError("Missing request")
    _check(
        model.body["messages"][0]
        == dict(
            role="system",
            content=prompts.DRAFT_QUERY
            + "\n"
            + (week_guidance(r) if weekly else guidance(r, entity_ranks=entity_ranks)),
        )
    )
    return model.body


def peer(job: dict, *, entity_ranks: bool = False, weekly: bool = False) -> dict:
    d = job["domain"]
    study = bank(d)
    suffix = " For SQL and refusals omit the JSON envelope. " + current.PEER_FORMAT + current.PEER_WINDOW
    # Append only to the trusted template. The question can itself quote a plan.
    question = (
        study.question(job)
        + " "
        + (
            week_guidance(study.binding(d))
            if weekly
            else guidance(study.binding(d), entity_ranks=entity_ranks)
        )
        + suffix
    )
    return dict(arm=job["arm"], context=study.context(d), question=question)


def validate(job: dict, body: dict, *, entity_ranks: bool = False, weekly: bool = False):
    d = job["domain"]
    study = bank(d)
    rendered = "\n".join(m["content"] for m in body["messages"])
    _check(
        all(
            rendered.count(t) == 1
            for t in (
                study.question(job),
                study.context(d),
                (
                    week_guidance(study.binding(d))
                    if weekly
                    else guidance(study.binding(d), entity_ranks=entity_ranks)
                ),
            )
        )
    )
    _check(len(compact(body).encode()) <= 8500 and not {"tools", "functions"} & body.keys())
    if job["arm"] == "native":
        _check(body == own(job, entity_ranks=entity_ranks, weekly=weekly))
    else:
        _check(
            set(body) == {"messages"}
            and rendered.count(peer(job, entity_ranks=entity_ranks, weekly=weekly)["question"]) == 1
        )
