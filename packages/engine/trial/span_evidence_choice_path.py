"""The span path with the candidate reader behind it. For measurement only: nothing calls this
module, and `span_evidence_path` with the strict reader stays the opt-in path.

Every call is the call of `span_evidence_path`, with the question read by
`span_evidence_operator_choice.read` in place of the strict reader: the candidate reader, and
where it lists nothing the plans its word-level operators give:

    strict reader offers plans                   the same plans, as `span_evidence_path` offers them
    strict reader names absent facts             the missing branch and the skip, unchanged
    one to eight candidates, one reading of      one bounded choice of them, plus the skip
    every operator
    candidates that take different readings of   the skip alone: a small model does not choose
    an operator                                  well between two scopes of one word
    more than eight candidates                   the skip alone
    no candidate, or an outcome the span path    what `span_evidence_path` makes of the question,
    keeps                                        where `span_evidence_fallback` finds no word its
                                                 calculating branches leave unread; otherwise
                                                 its missing facts and the skip, or the skip alone

The outcomes the span path keeps (a checked plan or choice, a place outside the release, an
owner's context, a relative period) are kept here too, under the same check of their calculating
branches. A chosen candidate is decided as every staged choice is and admitted on its own verified
statement. A reply on a withheld branch is outside the offered grammar and is never admitted. No
public call raises.
"""

from __future__ import annotations

import json

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import (
    span_evidence_fallback,
    span_evidence_operator_choice,
    span_evidence_path,
    span_path,
    stage_path,
    synth_path,
)
from trial.candidate_adapter import Decision
from trial.postgres_load import _sha
from trial.relation_path import _ERRORS
from trial.span_evidence import Evidence

SEVERAL_READINGS = "several operator readings"


def kind(question: str, release: Release) -> str | None:
    """'span' where candidates are offered, 'refused' over the cap or where a list or a fallback is
    withheld ('abstain' where its missing facts stay), otherwise as the evidence path."""
    r = _checked(release)
    if _over(question, r) is not None:
        return "refused"
    held = _held(question, r)
    if held[0] is not None:
        return "abstain" if held[0].kind == "abstain" else "refused"
    return span_evidence_path._kind(_evidence, question, r)


def request(question: str, release: Release) -> dict:
    """The one request of a question."""
    r = _checked(release)
    over = _over(question, r)
    if over is not None and over.offer is not None:
        return over.offer.body
    held = _held(question, r)[0]
    if held is not None:
        return held.body
    return span_evidence_path._request(_evidence, question, r)


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    over = _over(question, r)
    if over is not None and over.offer is not None:
        try:
            return synth_path._answer(question, response, r, over.offer)
        except _ERRORS:
            return span_path.decide(question, response, r)
    held = _held(question, r)[0]
    if held is not None:
        try:
            return synth_path._answer(question, response, r, held)
        except _ERRORS:
            wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
            return Decision("invalid", any(key in wire for key in span_path._KEYED), _sha(wire))
    return span_evidence_path._decide(_evidence, question, response, r)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    r = _checked(release)
    if _over(question, r) is not None or _held(question, r)[0] is not None:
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
    consumed, the reading each candidate took of them, and why a list or a fallback is withheld."""
    r = _checked(release)
    out = dict(span_evidence_path._audit(_evidence, question, r))
    out["choice"] = dict(
        span_evidence_operator_choice.summary(span_evidence_operator_choice.read(question, r)),
        over=_over(question, r) is not None,
        withheld=_held(question, r)[1],
    )
    return out


def several(found: span_evidence_operator_choice.Operated) -> bool:
    """Whether the listed plans of a question take different readings of its operators: the scope
    or the kind of one operator word differs between two plans."""
    return found.choice.stage == "candidates" and len(set(found.readings)) > 1


def _evidence(question: str, r: Release) -> Evidence:
    """The candidates of a question in the form the evidence path offers."""
    found = span_evidence_operator_choice.read(question, r).choice
    if found.stage in ("strict", "candidates") and found.options:
        stage = "single" if len(found.options) == 1 else "several"
        return Evidence(stage, "", found.options)
    return Evidence("refused", found.stage + ":" + found.reason, facts=found.facts)


# The withheld request of a question and why, kept by question and release.
_CACHE: dict[tuple[str, str], tuple[synth_path.Offer | None, str]] = {}
_CACHE_SIZE = 512


def _held(question: str, r: Release) -> tuple[synth_path.Offer | None, str]:
    """The request that takes the place of a withheld list or fallback, with the reason; (None,
    "") where nothing is withheld."""
    if not isinstance(question, str):
        return None, ""
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        try:
            _CACHE[key] = _withheld(question, r)
        except _ERRORS:
            _CACHE[key] = (
                synth_path.Offer("options", span_path._refusal_body(question, r), None, {}),
                "error",
            )
    return _CACHE[key]


def _withheld(question: str, r: Release) -> tuple[synth_path.Offer | None, str]:
    found = span_evidence_operator_choice.read(question, r)
    if several(found):
        body = span_path._refusal_body(question, r)
        return synth_path.Offer("options", body, None, {}), SEVERAL_READINGS
    if span_evidence_path._offer(_evidence, question, r) is not None:
        return None, ""  # the candidate path's own request: strict plans, candidates, missing facts
    body = span_path.request(question, r)
    listed = frozenset(o.sql for o in found.choice.options if found.choice.stage in ("strict", "candidates"))
    reason = span_evidence_fallback.unread(question, r, body, listed)
    if not reason:
        return None, ""
    return span_evidence_fallback.withheld(question, r, body), "fallback " + reason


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
