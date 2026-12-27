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
                                                 the reader's own guarded list where it has one,
                                                 else its missing facts and the skip, or the
                                                 skip alone

The outcomes the span path keeps (a checked plan or choice, a place outside the release, an
owner's context, a relative period) are kept here too, under the same check of their calculating
branches.

Whatever the request, its missing branch offers only the phrases that can name a fact of a
business (`span_evidence_missing`): an adjective, an idiom, a quantifier before a held noun or a
word the question defines is never offered as a missing fact. A request that offers no
calculation also names a duration measured in a unit no field holds. Where no phrase is left and
no calculation is offered, the skip alone is offered: "cannot answer", not "this fact is missing".
A reply that names a phrase the request does not offer is invalid.

A chosen candidate is decided as every staged choice is and admitted on its own verified
statement. A reply on a withheld branch is outside the offered grammar and is never admitted. No
public call raises.
"""

from __future__ import annotations

import json

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import (
    compose_review,
    span_evidence_fallback,
    span_evidence_missing,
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
from trial.span_evidence_plans import view

SEVERAL_READINGS = "several operator readings"
# The kind of a request whose calculating branches stay and whose missing branch lost names.
FILTERED = "filtered"
# The kind of a request that offers the reader's own list in place of a withheld fallback.
OWN = "own"
# What the audit says before the reason the fallback is withheld, where that list is offered.
OWN_LIST = "own list in place of the fallback "


def kind(question: str, release: Release) -> str | None:
    """'span' where candidates are offered, 'refused' over the cap or where a list or a fallback is
    withheld ('abstain' where its missing facts stay), otherwise as the evidence path."""
    r = _checked(release)
    if _over(question, r) is not None:
        return "refused"
    held = _held(question, r)[0]
    if held is not None and held.kind == OWN:
        return "span"
    if held is not None and held.kind != FILTERED:
        return "abstain" if held.kind == "abstain" else "refused"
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
    if held is not None and held.kind == FILTERED:
        obj = span_path._reply_object(response)
        if isinstance(obj, dict) and set(obj) == {"missing"} and obj["missing"] not in held.names:
            # A missing fact the filtered request does not offer is outside its grammar.
            wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
            return Decision("invalid", False, _sha(wire))
        return span_evidence_path._decide(_evidence, question, response, r)
    if held is not None and held.kind == OWN:
        try:
            return span_path._staged_answer(question, response, r, _staged(held))
        except _ERRORS:
            wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
            return Decision("invalid", False, _sha(wire))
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
    held = _held(question, r)[0]
    if _over(question, r) is None and held is not None and held.kind == OWN:
        return _own_program(question, response, r, held)
    if _over(question, r) is not None or (held is not None and held.kind != FILTERED):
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
    consumed, the reading each candidate took of them, why a list or a fallback is withheld, and
    which missing facts were refused or added."""
    r = _checked(release)
    out = dict(span_evidence_path._audit(_evidence, question, r))
    out["choice"] = dict(
        span_evidence_operator_choice.summary(span_evidence_operator_choice.read(question, r)),
        over=_over(question, r) is not None,
        withheld=_held(question, r)[1],
        missing=_held(question, r)[2],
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


# The request that takes the place of the inherited one, why it is withheld and how its missing
# facts changed, kept by question and release.
_Held = tuple[synth_path.Offer | None, str, str]
_CACHE: dict[tuple[str, str], _Held] = {}
_CACHE_SIZE = 512


def _held(question: str, r: Release) -> _Held:
    """The request that takes the place of a withheld list or fallback or of a missing branch
    that offered a phrase naming no fact, why a list or a fallback is withheld, and which missing
    facts were refused or added; (None, "", "") where the inherited request stays."""
    if not isinstance(question, str):
        return None, "", ""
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
                "",
            )
    return _CACHE[key]


def _withheld(question: str, r: Release) -> _Held:
    found = span_evidence_operator_choice.read(question, r)
    if several(found):
        body = span_path._refusal_body(question, r)
        return synth_path.Offer("options", body, None, {}), SEVERAL_READINGS, ""
    own = span_evidence_path._offer(_evidence, question, r)
    if own is not None and own.offer is not None:
        # The candidate path's own request: strict plans, candidates, missing facts.
        return _named(question, r, own.offer.body, None, "")
    body = span_path.request(question, r)
    listed = frozenset(o.sql for o in found.choice.options if found.choice.stage in ("strict", "candidates"))
    reason = span_evidence_fallback.unread(question, r, body, listed)
    if not reason:
        return _named(question, r, body, None, "")
    own = _own(question, r, found)
    if own is not None:
        # The reader's own list read every word under the guard: it takes the fallback's place.
        return own, OWN_LIST + reason, ""
    held = span_evidence_fallback.withheld(question, r, body)
    return _named(question, r, held.body, held, "fallback " + reason)


def _own(question: str, r: Release, found: span_evidence_operator_choice.Operated) -> synth_path.Offer | None:
    """The reader's own guarded list as one bounded choice and the skip, or None where it lists
    nothing. It is offered where the span path keeps an outcome whose calculating branch the
    guard withholds: the strict reader's plans or the candidates of the question."""
    if found.choice.stage not in ("strict", "candidates") or not found.choice.options:
        return None
    try:
        options: dict[str, dict] = {}
        for o in found.choice.options:
            identity = compose_review._identity(question, r, o.typed)
            options[identity] = dict(
                typed=o.typed,
                report=view(o.spec, r).unit,
                program="",
                explanation=o.text,
                compiled=o.explanation,
                sql=o.sql,
            )
        if len(options) != len(found.choice.options):
            return None
        body = span_path._staged_body(question, r, options)
    except _ERRORS:
        return None
    return synth_path.Offer(OWN, body, None, options)


def _staged(held: synth_path.Offer) -> span_path._Plan:
    """The reader's own list as the staged choice the span path decides."""
    return span_path._Plan("own", "span", synth_path.Offer("options", held.body, None, held.options))


def _own_program(question: str, response: object, r: Release, held: synth_path.Offer) -> dict | None:
    """For review: the typed plan behind an admitted choice of the reader's own list, or None."""
    plan = _staged(held)
    try:
        if span_path._staged_answer(question, response, r, plan).kind != "sql":
            return None
        option = span_path._staged_choice(response, plan)
    except _ERRORS:
        return None
    if option is None:
        return None
    count = len(held.options)
    strict = span_evidence_operator_choice.read(question, r).choice.stage == "strict"
    return dict(
        mode="span",
        typed=option["typed"],
        report=option["report"],
        roles=dict(
            source="evidence" if strict else "candidates",
            binding=span_path.binding(question, r, option["typed"]),
            readings=str(count),
            exact="yes" if strict and count == 1 else "no",
        ),
        explanation=option["compiled"],
        sql=option["sql"],
    )


def _named(question: str, r: Release, body: dict, held: synth_path.Offer | None, reason: str) -> _Held:
    """The request whose missing branch offers only the phrases that can name a fact of a
    business (`span_evidence_missing`), with the withheld reason it inherits and the missing
    facts refused or added; `held` where its missing branch offers no other phrase.

    A request that offers no calculation also names a duration the question measures in a unit
    no field holds. Where nothing can be named, the skip alone is offered."""
    listed = _missing(body)
    calculating = span_evidence_fallback.calculating(body)
    kept = list(span_evidence_missing.offered(question, r, listed))
    if not calculating:
        kept += [n for n in span_evidence_missing.durations(question, r) if n not in kept]
    if tuple(kept) == listed:
        return held, reason, ""
    dropped = [f"{n} ({span_evidence_missing.refused(n, question, r)})" for n in listed if n not in kept]
    added = [n for n in kept if n not in listed]
    why = "; ".join(
        part
        for part in (
            "refused: " + ", ".join(dropped) if dropped else "",
            "added: " + ", ".join(added) if added else "",
        )
        if part
    )
    if calculating:
        # Its calculating branches stay as offered; only the missing branch loses its names.
        return synth_path.Offer(FILTERED, _without(body, tuple(kept)), names=tuple(kept)), reason, why
    if kept:
        names = tuple(kept)
        offer = synth_path.Offer("abstain", span_path._abstain_body(question, r, names), names=names)
        return offer, reason, why
    return synth_path.Offer("options", span_path._refusal_body(question, r), None, {}), reason, why


def _without(body: dict, kept: tuple[str, ...]) -> dict:
    """A request whose missing branches offer only the kept names; a branch left with none is
    removed. Every other branch and every message is unchanged."""
    out: list[dict] = []
    for branch in body["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if set(props) != {"missing"}:
            out.append(branch)
            continue
        names = [n for n in props["missing"].get("enum", ()) if n in kept]
        if names:
            out.append(dict(branch, properties={"missing": dict(props["missing"], enum=names)}))
    return dict(body, response_schema=dict(body["response_schema"], oneOf=out))


def _missing(body: dict) -> tuple[str, ...]:
    """The names the missing branches of a request offer, in their order."""
    out: list[str] = []
    for branch in body["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if set(props) == {"missing"}:
            out += [n for n in props["missing"].get("enum", ()) if isinstance(n, str) and n not in out]
    return tuple(out)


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
