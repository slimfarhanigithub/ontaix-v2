"""The span path with the evidence reader behind it. Opt-in: nothing calls this module unless it
is chosen instead of `span_path`.

Every call is the span path's own call, except in one place: where the earlier wires, the
composed frame and the staged reader offer no checked plan, and the evidence reader
(span_evidence) reads the question, its plans are offered as one bounded choice and the skip.
One plan is one option; two or three plans are options whose one-line renderings differ.

    span_path offers a checked plan or choice     unchanged
    a place outside the release, an owner's       unchanged (never read)
    context, a relative period
    anything else, evidence reader has plans      the bounded choice of those plans, plus skip
    anything else, evidence reader refuses        unchanged

A chosen option is decided as every staged choice is: the transport and the offered grammar are
read as for any bounded choice, and the option is admitted on its own verified statement by the
shared assessment. No public call raises.
"""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import compose_review, span_evidence, span_path, stage_path, synth_path
from trial.candidate_adapter import Decision
from trial.relation_path import _ERRORS
from trial.span_evidence_plans import view

Reader = Callable[[str, Release], span_evidence.Evidence]


def kind(question: str, release: Release) -> str | None:
    """'span' where the evidence reader offers a choice, otherwise the span path's kind."""
    return _kind(span_evidence.read, question, release)


def request(question: str, release: Release) -> dict:
    """The one request of a question."""
    return _request(span_evidence.read, question, release)


def decide(question: str, response: object, release: Release) -> Decision:
    return _decide(span_evidence.read, question, response, release)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    return _program(span_evidence.read, question, response, release)


def audit(question: str, release: Release) -> dict:
    """The span path's audit with how far the evidence reader got and whether it is offered."""
    return _audit(span_evidence.read, question, release)


def _offer(read: Reader, question: str, r: Release) -> span_path._Plan | None:
    """The evidence choice of a question by one reader, or None where the span path keeps its
    own outcome."""
    try:
        plan = span_path._plan(question, r)
        if plan.policy in ("span", "guarded") or (plan.policy == "earlier" and plan.inherited):
            return None  # a checked plan or choice is kept
        if plan.base == "hazard" and stage_path._hazard(question, r) != "tie":
            return None  # never read
    except _ERRORS:
        return None
    found = read(question, r)
    if found.stage == "refused" and found.facts:
        try:
            body = span_path._abstain_body(question, r, found.facts)
        except _ERRORS:
            return None
        offer = synth_path.Offer("abstain", body, names=found.facts)
        return span_path._Plan(plan.base, "abstain", offer, names=found.facts)
    if found.stage not in ("single", "several"):
        return None
    try:
        options: dict[str, dict] = {}
        for o in found.options:
            identity = compose_review._identity(question, r, o.typed)
            options[identity] = dict(
                typed=o.typed,
                report=view(o.spec, r).unit,
                program="",
                explanation=o.text,
                compiled=o.explanation,
                sql=o.sql,
            )
        if len(options) != len(found.options):
            return None
        body = span_path._staged_body(question, r, options)
    except _ERRORS:
        return None
    offer = synth_path.Offer("options", body, None, options)
    return span_path._Plan(plan.base, "span", offer)


def _kind(read: Reader, question: str, release: Release) -> str | None:
    r = _checked(release)
    plan = _offer(read, question, r)
    return "span" if plan is not None and plan.policy == "span" else span_path.kind(question, r)


def _request(read: Reader, question: str, release: Release) -> dict:
    r = _checked(release)
    plan = _offer(read, question, r)
    if plan is not None and plan.offer is not None:
        return plan.offer.body
    return span_path.request(question, r)


def _decide(read: Reader, question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    plan = _offer(read, question, r)
    if plan is None:
        return span_path.decide(question, response, r)
    try:
        if plan.policy == "abstain" and plan.offer is not None:
            return synth_path._answer(question, response, r, plan.offer)
        return span_path._staged_answer(question, response, r, plan)
    except _ERRORS:
        return span_path.decide(question, response, r)


def _program(read: Reader, question: str, response: object, release: Release) -> dict | None:
    r = _checked(release)
    plan = _offer(read, question, r)
    if plan is None:
        return span_path.program(question, response, r)
    if plan.policy == "abstain":
        return None  # a missing fact computes nothing
    try:
        if span_path._staged_answer(question, response, r, plan).kind != "sql":
            return None
        option = span_path._staged_choice(response, plan)
    except _ERRORS:
        return None
    if option is None or plan.offer is None:
        return None
    count = len(plan.offer.options)
    return dict(
        mode="span",
        typed=option["typed"],
        report=option["report"],
        roles=dict(
            source="evidence",
            binding=span_path.binding(question, r, option["typed"]),
            readings=str(count),
            exact="yes" if count == 1 else "no",
        ),
        explanation=option["compiled"],
        sql=option["sql"],
    )


def _audit(read: Reader, question: str, release: Release) -> dict:
    r = _checked(release)
    out = dict(span_path.audit(question, r))
    out["evidence"] = dict(
        span_evidence.summary(read(question, r)),
        offered=_offer(read, question, r) is not None,
    )
    return out
