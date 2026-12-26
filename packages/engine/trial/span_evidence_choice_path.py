"""The span path with the candidate reader behind it. For measurement only: nothing calls this
module, and `span_evidence_path` with the strict reader stays the opt-in path.

Every call is the call of `span_evidence_path`, with the question read by
`span_evidence_operator_choice.read` in place of the strict reader: the candidate reader, and
where it lists nothing the plans its word-level operators give:

    strict reader offers plans                   the same plans, as `span_evidence_path` offers them
    strict reader names absent facts             the missing branch and the skip, unchanged
    one to eight candidates                      one bounded choice of them, plus the skip
    more than eight candidates                   the skip alone
    no candidate                                 what `span_evidence_path` makes of the question

The outcomes the span path keeps (a checked plan or choice, a place outside the release, an
owner's context, a relative period) are kept here too. A chosen candidate is decided as every
staged choice is and admitted on its own verified statement. No public call raises.
"""

from __future__ import annotations

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import span_evidence_operator_choice, span_evidence_path, span_path, stage_path, synth_path
from trial.candidate_adapter import Decision
from trial.relation_path import _ERRORS
from trial.span_evidence import Evidence


def kind(question: str, release: Release) -> str | None:
    """'span' where candidates are offered, 'refused' over the cap, otherwise as the evidence path."""
    r = _checked(release)
    if _over(question, r) is not None:
        return "refused"
    return span_evidence_path._kind(_evidence, question, r)


def request(question: str, release: Release) -> dict:
    """The one request of a question."""
    r = _checked(release)
    over = _over(question, r)
    if over is not None and over.offer is not None:
        return over.offer.body
    return span_evidence_path._request(_evidence, question, r)


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    over = _over(question, r)
    if over is not None and over.offer is not None:
        try:
            return synth_path._answer(question, response, r, over.offer)
        except _ERRORS:
            return span_path.decide(question, response, r)
    return span_evidence_path._decide(_evidence, question, response, r)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    r = _checked(release)
    if _over(question, r) is not None:
        return None
    out = span_evidence_path._program(_evidence, question, response, r)
    if out is not None and out.get("mode") == "span":
        found = span_evidence_operator_choice.read(question, r).choice
        if found.stage == "candidates":
            roles = dict(out["roles"], source="candidates", exact="no")
            out = dict(out, roles=roles)
    return out


def audit(question: str, release: Release) -> dict:
    """The evidence path's audit with the candidates of the question, the words its operators
    consumed and the reading each candidate took of them."""
    r = _checked(release)
    out = dict(span_evidence_path._audit(_evidence, question, r))
    out["choice"] = dict(
        span_evidence_operator_choice.summary(span_evidence_operator_choice.read(question, r)),
        over=_over(question, r) is not None,
    )
    return out


def _evidence(question: str, r: Release) -> Evidence:
    """The candidates of a question in the form the evidence path offers."""
    found = span_evidence_operator_choice.read(question, r).choice
    if found.stage in ("strict", "candidates") and found.options:
        stage = "single" if len(found.options) == 1 else "several"
        return Evidence(stage, "", found.options)
    return Evidence("refused", found.stage + ":" + found.reason, facts=found.facts)


def _over(question: str, r: Release) -> span_path._Plan | None:
    """The plan that offers the skip alone where the candidates are over the cap and the span path
    keeps no outcome of its own; otherwise None."""
    if span_evidence_operator_choice.read(question, r).choice.stage != "over":
        return None
    try:
        plan = span_path._plan(question, r)
        if plan.policy in ("span", "guarded") or (plan.policy == "earlier" and plan.inherited):
            return None
        if plan.base == "hazard" and stage_path._hazard(question, r) != "tie":
            return None
        body = span_path._refusal_body(question, r)
    except _ERRORS:
        return None
    return span_path._Plan(plan.base, "refused", synth_path.Offer("options", body, None, {}))
