"""Opt-in span composition with guarded inheritance of every earlier wire.

The public contract is that of synth_path: request, decide, program, route,
kind, binding, check and audit, with the same Decision verdicts and the same
typed program keys.

Every question first gets its earlier outcome (`base`):

    hazard   a place outside the release or an unprovable qualifier (stage path)
    held     an earlier named missing fact, or an earlier reader that failed
    stage    a stage review of verified readings
    prior    a compose review, or a checked frame plan on the compose wire
    options  bounded synthesis options
    program  a written synthesis program
    abstain  the synthesis abstain request
    open     nothing offered

Then one policy applies, in this order:

1. hazard and held: the earlier wire, unchanged. A hazard is never overridden;
   a named gap is never replaced.
2. An earlier choice (stage review, compose review, synthesis options): every
   option is checked by span_guard.
   - All pass: the earlier wire, unchanged (equivalent plans can differ in
     structure, so sharing a plan with the frame is recorded, not required).
   - Otherwise the request offers the guard-clean earlier options plus the
     span frame's verified, guarded options, at most six. An unsafe earlier
     option is never offered. With nothing left, the request offers only the
     skip.
3. A checked frame plan on the compose wire: the span request when it
   composes; otherwise the earlier wire.
4. Wires without enumerable plans (a written program, an abstain, nothing):
   the span request when it composes. Otherwise an abstain lists every possible
   missing fact (span_gaps, and every earlier name that may name data), and any other wire
   stays.

Whenever an earlier wire is reused, every admitted decision is checked again
by span_guard on its exact plan. A plan that breaks an obligation is blocked
as an attempt, and program() returns None for it.

Before any of this, a question with a plan-independent refusal (span_guard.refusals) gets a
request with only the skip, and a missing fact only when one may be named. A checked frame plan
that is exactly the span path's one composed plan (the same identity, or the same plan once its
leading row definitions are written into its aggregates) is offered as that bounded choice. A
reused earlier request never offers an empty missing name: the skip takes its place.

A hazard whose only foreign place is a word of a whole-population restatement ("across the whole
network") is explained: the earlier wires cannot read the question, so the span reading decides,
and with no composed plan the request offers only the skip.

A staged question (several sentences that state a scope, a quantity per entity, a bound, the number
to report and clarifications) is read by span_staged where no earlier wire and no composed plan
offers a checked calculation and the question names no place outside the release, no owner's
context and no relative period. Its one verified plan is offered as a bounded choice; a sentence
about ties, which the earlier wires refuse unread, is accepted only when the staged reader reads it
and finds it in agreement with the plan. When
the staged reader reads some sentences but not the whole question, the request offers no
calculation: a missing fact when a business noun phrase can be named (span_staged_gaps), otherwise
only the skip.

No public call raises for any question: where an earlier wire raises, the request offers only the
skip, a reply is invalid, and there is no program.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace

from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import (
    compose_path,
    compose_review,
    compose_scope,
    frame_path,
    span_chart,
    span_gaps,
    span_lexicon,
    span_normal,
    span_parse,
    span_reader,
    span_staged,
    span_staged_gaps,
    stage_path,
    synth_build,
    synth_path,
)
from trial.bound_path import _object
from trial.candidate_adapter import Decision
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_admission import assess
from trial.postgres_load import _sha
from trial.relation_path import _ERRORS
from trial.span_compose import MAX_SHOWN, Composed, compose, programs, restated
from trial.span_frame import render
from trial.span_guard import daily, refusals, violations
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, verify
from trial.synth_ground import ground, meanings
from trial.synth_program import parse
from trial.synth_program import render as canonical_text


@dataclass(frozen=True)
class _Plan:
    base: str
    policy: str  # earlier, span, guarded, refused or abstain
    offer: synth_path.Offer | None = None  # None: the earlier wire, decisions guarded
    composed: Composed | None = None
    inherited: tuple[dict, ...] = ()
    names: tuple[str, ...] = field(default_factory=tuple)
    earlier: frozenset[str] = frozenset()  # offered identities decided as the earlier wire decides them
    staged: span_staged.Staged | None = None  # the staged reading behind a span request


def _earlier(question: str, r: Release) -> tuple[str, synth_path.Offer | None, dict | None, bool]:
    """(base, synthesis offer, earlier plans by identity, whether the earlier wire is a choice of them)."""
    found = stage_path.route(question, r)
    if found in ("outside", "refused"):
        return "hazard", None, None, False
    try:
        if found == "stage":
            review = stage_path._review(question, r)
            return "stage", None, (None if review is None else review[1]), True
        if stage_path._hazard(question, r) is not None:
            return "hazard", None, None, False
        if synth_path._prior(question, r):
            names = frame_path.unresolved(question, r)
            if names and not synth_path._covered(question, names, r):
                return "held", None, None, False
            review = compose_review._review(question, r)
            if review is not None:
                return "prior", None, review[1], True
            candidate = frame_path.candidate(question, r)
            if candidate is None:
                return "prior", None, None, False
            typed = candidate["typed"]
            return "prior", None, {compose_review._identity(question, r, typed): dict(typed=typed)}, False
        offer = synth_path._synth(question, r)
    except _ERRORS:
        return "held", None, None, False
    if offer is None:
        return "open", None, None, False
    if offer.kind == "options":
        return "options", offer, dict(offer.options), True
    return offer.kind, offer, None, False


def _span_offer(question: str, r: Release, composed: Composed) -> synth_path.Offer | None:
    """The span request of the composed options that a reply can be decided on.

    A choice is decided by rechecking the stage obligations of the question's own wording
    (synth_path._selected). An option that fails that recheck could never be admitted, so it is
    never offered; with none left there is no span request.
    """
    if composed.stage != "composed" or composed.grounded is None:
        return None
    try:
        options = {
            k: v for k, v in composed.options.items() if not stage_path._violates(question, v["typed"], r)
        }
        if not options:
            return None
        body = compose_review._body(question, r, options)
    except _ERRORS:
        return None
    return synth_path.Offer("options", body, composed.grounded, options)


def _built(question: str, r: Release) -> dict[str, dict]:
    """The bounded builder's verified readings of the question that meet every obligation, by identity.

    synth_build runs the full synth_check chain on every option; the guards are applied on top.
    Used only to replace an earlier option that a guard removed.
    """
    try:
        found = synth_build.build(question, r, ground(question, r)) or []
    except _ERRORS:
        return {}
    out: dict[str, dict] = {}
    for x in found:
        if not violations(question, r, x["typed"]):
            out[compose_review._identity(question, r, x["typed"])] = x
    return out


def _abstain_body(question: str, r: Release, names: tuple[str, ...]) -> dict:
    """The synthesis abstain request with the given possible missing facts."""
    body, details, metadata = synth_path._split(question, r)
    messages = body["messages"]
    messages[0]["content"] = synth_path._ABSTAIN
    listed = "Possible missing facts\n" + (compact(list(names)) if names else "none")
    messages[-1]["content"] = "\n\n".join([details, metadata, listed, "Business question\n" + question])
    forms = [_object(["missing"], missing=dict(enum=list(names)))] if names else []
    body["response_schema"] = {"oneOf": [*forms, synth_path._SKIP]}
    return synth_path._seal(body)


def _names(question: str, r: Release, offer: synth_path.Offer | None) -> tuple[str, ...]:
    """The possible missing facts: every earlier name that may name data the release lacks, and
    every unread run of span_gaps, each offered as a business noun phrase (span_staged_gaps). A
    verb of occurrence, a closed modifier, a word about the answer or a unit is never one."""
    earlier = offer.names if offer is not None else ()
    kept = {n for n in earlier if span_gaps.fact(n, question, r)}
    candidates = tuple(sorted(kept | set(span_gaps.missing(question, r))))
    return span_staged_gaps.names(question, r, candidates)


def _explained(question: str, r: Release) -> bool:
    """Whether every missing fact an earlier reader names is a word of a proven normal form.

    "a Drift check at least twice" names "twice" as unread to an earlier reader; the span path's
    front end proves it is a count of that event (span_normal). Only when every named run lies
    inside such a rewrite, and the normalized wording names none, is the gap not a real one. A
    hazard, a scope refusal or any other named fact keeps its earlier outcome.

    A chart reading (span_chart) covers every word of the question with a typed constituent of
    release terms and closed grammar words, so an earlier reader that names no fact but failed
    is explained by it as well; an unknown word stops the chart, so a real gap never is.
    """
    try:
        norm = span_normal.normalize(question, r)
        if not norm.edits:
            return False
        rest = frame_path.unresolved(norm.text, r)
    except _ERRORS:
        return False
    try:
        names = frame_path.unresolved(question, r)
    except _ERRORS:
        if not norm.chart:
            return False
        names = ()  # an earlier reader that fails names no fact; the chart covers every word
    if not norm.chart:
        rewritten = {w.casefold() for e in norm.edits for w in e.source.split()}
        return bool(names) and not rest and all(set(n.casefold().split()) <= rewritten for n in names)
    # The chart's constituents partition the question; words are compared without punctuation.
    words = {w.casefold() for e in norm.edits for w in re.findall(r"[A-Za-z0-9]+", e.source)}
    covered = all(set(re.findall(r"[a-z0-9]+", n.casefold())) <= words for n in names)
    return not rest and covered


def _whole_hazard(question: str, r: Release) -> bool:
    """Whether the only hazard of a question is a word of a whole-population restatement.

    "across the whole network" names the place noun after "whole", which the earlier readers take
    for a place outside the release. The lexical front end proves the phrase quantifies over the
    whole population (span_normal, role "whole-population"). The hazard is explained only when the
    question names no foreign place once those edits are taken out, and the normalized wording
    names no foreign place and no other hazard. A real place outside the release never is.
    """
    try:
        if compose_scope.foreign_place(question, r) is None:
            return False
        norm = span_normal.lexical(question, r)
        if (
            compose_scope.foreign_place(norm.text, r) is not None
            or stage_path._hazard(norm.text, r) is not None
        ):
            return False
        out = question
        wholes = [e for e in norm.edits if e.role == "whole-population"]
        for e in sorted(wholes, key=lambda e: e.start, reverse=True):
            out = out[: e.start] + " " * (e.end - e.start) + out[e.end :]
        return bool(wholes) and compose_scope.foreign_place(out, r) is None
    except _ERRORS:
        return False


def _plan(question: str, r: Release) -> _Plan:
    """The earlier and composed outcome, or the staged reading where they offer no checked plan."""
    found = _composed_plan(question, r)
    hazard = found.base == "hazard"
    if hazard and stage_path._hazard(question, r) != "tie":
        # A place outside the release, an owner's context and a relative period are never read.
        return found
    if not hazard and found.policy in ("span", "guarded"):
        return found
    if not hazard and found.policy == "earlier" and found.inherited:
        return found  # an earlier checked plan or choice is kept
    staged = span_staged.read(question, r)
    if staged.stage == "none" or (hazard and staged.stage != "plan"):
        # A sentence about ties stays refused unless the staged reader reads it and the whole
        # question.
        return found
    try:
        if staged.stage == "plan" and staged.typed is not None:
            identity = compose_review._identity(question, r, staged.typed)
            option = dict(
                typed=staged.typed,
                report=_report(staged),
                program="",
                explanation=staged.explanation,
                sql=staged.sql,
            )
            body = _staged_body(question, r, {identity: option})
            offer = synth_path.Offer("options", body, None, {identity: option})
            return _Plan(found.base, "span", offer, found.composed, found.inherited, staged=staged)
        names = _names(question, r, found.offer if found.policy == "abstain" else None)
        if names:
            body = _abstain_body(question, r, names)
            offer = synth_path.Offer("abstain", body, names=names)
            return _Plan(found.base, "abstain", offer, found.composed, names=names, staged=staged)
        body = _refusal_body(question, r)
        offer = synth_path.Offer("options", body, None, {})
        return _Plan(found.base, "refused", offer, found.composed, staged=staged)
    except _ERRORS:
        body = _refusal_body(question, r)
        return _Plan(found.base, "refused", synth_path.Offer("options", body, None, {}), staged=staged)


def _report(staged: span_staged.Staged) -> str:
    """What the staged plan's number counts or sums."""
    spec = staged.spec
    if spec is None:
        return ""
    head = spec.result
    if head[0] in ("peak", "spread") and spec.measure is not None:
        head = spec.measure
    if head[0] == "sum":
        return str(head[1])
    return {
        "rows": "rows",
        "entities": "entities",
        "groups": "entities",
        "groups_with": "entities",
        "parents": "entities",
        "budget": "budget",
    }.get(head[0], "days")


def _staged_body(question: str, r: Release, options: dict[str, dict]) -> dict:
    """The bounded choice of a staged plan: the compose review request with the plan's own
    compiler explanation."""
    body = compose_path.base_request(question, r)
    messages = body["messages"]
    details, raw = messages[-1]["content"].rsplit("\n", 1)
    metadata = json.loads(raw)
    if metadata.pop("question") != question:
        raise ValueError("Unexpected request metadata")
    ids = sorted(options)
    lines = [f"{key}: {options[key]['explanation']}" for key in ids]
    parts = [details, compact(metadata), "Options\n" + "\n".join(lines)]
    messages[0]["content"] = compose_review._TASK
    messages[-1]["content"] = "\n\n".join([*parts, "Business question\n" + question])
    body["response_schema"] = {"oneOf": [_object(["choice"], choice=dict(enum=ids)), synth_path._SKIP]}
    return synth_path._seal(body)


def _refusal_body(question: str, r: Release) -> dict:
    """A request that offers only the skip. It never raises: a question the shared request
    builder refuses gets the same instruction without the catalog."""
    try:
        return stage_path._skip_body(question, r)
    except _ERRORS:
        text = question if isinstance(question, str) else ""
        return dict(
            messages=[
                dict(role="system", content=stage_path._SKIP_TASK),
                dict(role="user", content="Business question\n" + text[:1500]),
            ],
            response_schema={"oneOf": [synth_path._SKIP]},
        )


def _composed_plan(question: str, r: Release) -> _Plan:
    base, offer, earlier, choice = _earlier(question, r)
    whole = base == "hazard" and _whole_hazard(question, r)
    if whole:
        # The earlier wires cannot read the question (they stop at the place they take for
        # foreign); the span reading decides, and nothing else is offered.
        base, offer, earlier, choice = "open", None, None, False
    if base == "held" and _explained(question, r):
        base, offer, earlier, choice = "open", None, None, False
    if base in ("hazard", "held"):
        return _Plan(base, "earlier")
    found = _decided(question, r, base, offer, earlier, choice)
    if whole and found.offer is None:
        body = stage_path._skip_body(question, r)
        return _Plan(base, "refused", synth_path.Offer("options", body, None, {}), found.composed)
    return found


def _decided(
    question: str,
    r: Release,
    base: str,
    offer: synth_path.Offer | None,
    earlier: dict | None,
    choice: bool,
) -> _Plan:
    if refusals(question, r):
        # No plan of any wire meets a plan-independent refusal: the request offers no plan,
        # choice or report, only the skip, and a missing fact only when one may be named.
        names = _names(question, r, offer)
        try:
            if names:
                body = _abstain_body(question, r, names)
                return _Plan(base, "abstain", synth_path.Offer("abstain", body, names=names), names=names)
            body = stage_path._skip_body(question, r)
            return _Plan(base, "refused", synth_path.Offer("options", body, None, {}))
        except _ERRORS:
            pass
    composed = compose(question, r)
    span = _span_offer(question, r, composed)
    derived = set(composed.options) if span is not None else set()
    inherited: tuple[dict, ...] = ()
    if earlier is not None:
        verdicts = {k: violations(question, r, v.get("typed")) for k, v in earlier.items()}
        inherited = tuple(
            dict(identity=k, guard=list(verdicts[k]), derived=k in derived) for k in sorted(earlier)
        )
        safe = {k: v for k, v in earlier.items() if not verdicts[k]}
        # A guard-clean earlier choice is kept byte-identical, whether or not it shares a plan
        # with the frame: equivalent readings may differ in structure. `inherited` records both.
        if choice and len(safe) == len(earlier):
            return _Plan(base, "earlier", None, composed, inherited)
        if not choice:
            if safe and span is not None and _same_plans(span.options, safe):
                # The frame's one checked plan is exactly the plan the span path composes: the
                # same exact plan is offered as a bounded choice instead of a review of fields.
                return _Plan(base, "span", span, composed, inherited)
            if safe:
                # A guard-clean checked plan is kept exactly: a replacement could state a broader
                # or different relation (an exact day widened to every later day).
                return _Plan(base, "earlier", None, composed, inherited)
            if span is not None:
                return _Plan(base, "span", span, composed, inherited)
            if not safe:
                # An unsafe checked plan is replaced by verified readings when there are any.
                built = _built(question, r)
                if 1 <= len(built) <= MAX_SHOWN:
                    try:
                        body = compose_review._body(question, r, built)
                        offer = synth_path.Offer("options", body, None, built)
                        return _Plan(base, "guarded", offer, composed, inherited)
                    except _ERRORS:
                        pass
            # One checked plan on a non-choice wire: kept, and its decision is guarded.
            return _Plan(base, "earlier", None, composed, inherited)
        # A choice with an unsafe option: keep every guard-clean earlier option and add the
        # verified, guarded readings of the clause frame and of the bounded builder.
        fresh = {**_built(question, r), **(span.options if span is not None else {})}
        added = {k: v for k, v in fresh.items() if k not in safe}
        merged = {**safe, **added}
        try:
            if merged and len(merged) <= MAX_SHOWN:
                if not safe and span is not None and set(merged) == set(span.options):
                    return _Plan(base, "span", span, composed, inherited, earlier=frozenset())
                g = span.grounded if span is not None else None
                body = compose_review._body(question, r, merged)
                offer = synth_path.Offer("options", body, g, merged)
                return _Plan(base, "guarded", offer, composed, inherited, earlier=frozenset(safe))
            if span is not None:
                return _Plan(base, "span", span, composed, inherited, earlier=frozenset())
            for subset in (safe, added):
                if 1 <= len(subset) <= MAX_SHOWN:
                    body = compose_review._body(question, r, subset)
                    offer = synth_path.Offer("options", body, None, subset)
                    kept = frozenset(subset) & frozenset(safe)
                    return _Plan(base, "guarded", offer, composed, inherited, earlier=kept)
        except _ERRORS:
            pass
        body = stage_path._skip_body(question, r)
        return _Plan(base, "refused", synth_path.Offer("options", body, None, {}), composed, inherited)
    if span is not None:
        return _Plan(base, "span", span, composed)
    if base == "open":
        # Nothing was offered: the bounded builder's verified, guarded readings resolve it if any.
        built = _built(question, r)
        if 1 <= len(built) <= MAX_SHOWN:
            try:
                body = compose_review._body(question, r, built)
                return _Plan(base, "guarded", synth_path.Offer("options", body, None, built), composed)
            except _ERRORS:
                pass
    if base == "abstain" and offer is not None:
        names = _names(question, r, offer)
        if names != tuple(sorted(offer.names)):
            try:
                body = _abstain_body(question, r, names)
                return _Plan(
                    base, "abstain", synth_path.Offer("abstain", body, names=names), composed, names=names
                )
            except _ERRORS:
                pass
        return _Plan(base, "earlier", None, composed, names=tuple(offer.names))
    return _Plan(base, "earlier", None, composed)


def _same_plans(span: dict[str, dict], safe: dict[str, dict]) -> bool:
    """Whether the span path's options state exactly the earlier checked plans.

    The same identity, or the same plans once leading row definitions are written into the
    aggregates that use them and aggregate names are numbered in order: a derived row value
    (`derive v1 = if(Leak, units, 0)` then `sum(v1)`) is the same row expression summed
    (`sum(if(Leak, units, 0))`). Nothing else is taken as equal.
    """
    if set(span) == set(safe):
        return True
    ours = {_plain(v.get("typed")) for v in span.values()}
    theirs = {_plain(v.get("typed")) for v in safe.values()}
    return len(ours) == len(span) and None not in ours and ours == theirs


def _plain(typed: object) -> str | None:
    """The typed plan with leading row definitions written in place and aggregate names numbered
    in order of definition, or None when a definition is used outside an aggregate."""
    if not isinstance(typed, dict) or not isinstance(typed.get("steps"), list):
        return None
    steps = list(typed["steps"])
    defined: dict[str, object] = {}
    while (
        steps and isinstance(steps[0], list) and steps[0][:1] == ["derive"] and isinstance(steps[0][1], dict)
    ):
        defined.update(steps[0][1])
        steps = steps[1:]

    def put(term: object) -> object:
        if isinstance(term, str) and term in defined:
            return defined[term]
        if isinstance(term, list):
            return [put(x) for x in term]
        return term

    def mentions(term: object) -> bool:
        if isinstance(term, str):
            return term in defined
        return isinstance(term, list) and any(mentions(x) for x in term)

    out: list[object] = []
    for s in steps:
        if isinstance(s, list) and len(s) == 3 and s[0] in ("group", "window") and isinstance(s[2], dict):
            out.append([s[0], s[1], {k: put(v) for k, v in s[2].items()}])
        elif mentions(s):
            return None
        else:
            out.append(s)
    names: dict[str, str] = {}
    for s in out:
        if isinstance(s, list) and len(s) == 3 and s[0] in ("group", "window") and isinstance(s[2], dict):
            for k in s[2]:
                names.setdefault(k, f"a{len(names)}")

    def rename(term: object) -> object:
        if isinstance(term, str):
            return names.get(term, term)
        if isinstance(term, list):
            return [rename(x) for x in term]
        if isinstance(term, dict):
            return {names.get(k, k): rename(v) for k, v in term.items()}
        return term

    return compact(dict(typed, steps=rename(out), result=rename(typed.get("result"))))


def route(question: str, release: Release) -> str:
    """'outside', 'refused', 'stage', 'prior', 'synth' as before, 'span', or 'guarded'."""
    r = _checked(release)
    try:
        plan = _plan(question, r)
        if plan.policy == "span":
            return "span"
        if plan.policy in ("guarded", "refused"):
            return "guarded"
        return synth_path.route(question, r)
    except _ERRORS:
        return "refused"


def kind(question: str, release: Release) -> str | None:
    """'span', 'guarded', 'refused', 'abstain', or the earlier synthesis kind."""
    r = _checked(release)
    try:
        plan = _plan(question, r)
        if plan.policy in ("span", "guarded", "refused", "abstain"):
            return plan.policy
        return synth_path.kind(question, r)
    except _ERRORS:
        return "refused"


def request(question: str, release: Release) -> dict:
    """The one request of a question. A question an earlier wire raises for (a place outside the
    release, wording the shared request builder refuses) gets a request with only the skip."""
    r = _checked(release)
    try:
        plan = _plan(question, r)
        if plan.offer is not None:
            return plan.offer.body
        return _facts_only(_named_only(synth_path.request(question, r))[0], question, r)
    except _ERRORS:
        return _refusal_body(question, r)


def _facts_only(body: dict, question: str, r: Release) -> dict:
    """A reused earlier request whose missing fact may only be a business noun phrase of the
    question. With no such phrase the missing branch is removed and the skip stays."""
    out: list[dict] = []
    changed = False
    for b in body["response_schema"]["oneOf"]:
        props = b.get("properties", {})
        if set(props) != {"missing"}:
            out.append(b)
            continue
        listed = props["missing"].get("enum")
        if listed is None:
            # A free name: only what the question itself may be missing.
            try:
                listed = list(span_gaps.missing(question, r))
            except _ERRORS:
                listed = []
        names = span_staged_gaps.names(question, r, tuple(n for n in listed if isinstance(n, str)))
        if list(names) == props["missing"].get("enum"):
            out.append(b)
            continue
        changed = True
        if names:
            out.append(dict(b, properties={"missing": dict(enum=list(names))}))
    if not changed:
        return body
    if not any(set(b.get("properties", {})) == {"skip"} for b in out):
        out.append(synth_path._SKIP)
    return dict(body, response_schema={"oneOf": out})


# An earlier wire's instruction to reply with an empty missing name.
_EMPTY_REPLY = re.compile(r'\{\s*"missing"\s*:\s*""\s*\}')


def _named_only(body: dict) -> tuple[dict, bool]:
    """A reused earlier request without an empty missing name, and whether it had one.

    An empty name is never a missing fact. Earlier review wires use it for "reject" or "unsure";
    here it is removed from every missing branch (a free name must have a character), the skip is
    offered in its place, and the instruction names the skip. Every other branch is unchanged.
    """
    branches = body["response_schema"]["oneOf"]
    out: list[dict] = []
    emptied = False
    for b in branches:
        props = b.get("properties", {})
        spec = props.get("missing") if set(props) == {"missing"} else None
        if not isinstance(spec, dict):
            out.append(b)
            continue
        if "enum" in spec:
            names = [n for n in spec["enum"] if isinstance(n, str) and n.strip()]
            if len(names) == len(spec["enum"]):
                out.append(b)
                continue
            emptied = True
            if names:
                out.append(dict(b, properties={"missing": dict(spec, enum=names)}))
        elif spec.get("type") == "string" and not spec.get("minLength"):
            emptied = True
            out.append(dict(b, properties={"missing": dict(spec, minLength=1)}))
        else:
            out.append(b)
    if not emptied:
        return body, False
    if not any(b.get("properties") == {"skip": {"const": True}} for b in out):
        out.append(synth_path._SKIP)
    messages = [
        dict(m, content=_EMPTY_REPLY.sub('{"skip":true}', m["content"]))
        if isinstance(m.get("content"), str)
        else m
        for m in body["messages"]
    ]
    return dict(body, messages=messages, response_schema=dict(body["response_schema"], oneOf=out)), True


def _reply_object(response: object) -> object:
    """The one decoded reply object of a single-channel response, or None."""
    if not isinstance(response, dict):
        return None
    try:
        raw = envelope(response)[0]
        return decode_response(raw) if raw else None
    except _ERRORS:
        return None


def _without_empty(question: str, r: Release, response: object, decision: Decision) -> Decision:
    """A reused earlier wire's decision, read against the request without an empty name.

    An empty or blank missing name is outside that request: invalid, never a gap or a skip. The
    skip offered in its place is the neutral abstention the empty name was: blocked, no attempt.
    """
    if decision.kind == "incomplete":
        return decision  # a side channel or a malformed reply keeps its earlier verdict
    obj = _reply_object(response)
    if not isinstance(obj, dict) or len(obj) != 1:
        return decision
    if "missing" in obj and isinstance(obj["missing"], str) and not obj["missing"].strip():
        return Decision("invalid", False, decision.digest)
    if obj == {"skip": True} and decision.kind == "invalid" and not decision.attempted:
        if _named_only(synth_path.request(question, r))[1]:
            return Decision("blocked", False, decision.digest)
    return decision


def _earlier_program(question: str, response: object, r: Release) -> dict | None:
    try:
        return synth_path.program(question, response, r)
    except _ERRORS:
        return None


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    try:
        return _decide(question, response, r)
    except _ERRORS:
        # No wire can read this question: any reply is invalid, and a keyed one is an attempt.
        wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
        return Decision("invalid", any(key in wire for key in _KEYED), _sha(wire))


def _decide(question: str, response: object, r: Release) -> Decision:
    plan = _plan(question, r)
    if plan.offer is not None and plan.staged is not None and plan.policy == "span":
        return _staged_answer(question, response, r, plan)
    if plan.offer is not None:
        return synth_path._answer(question, response, r, plan.offer)
    decision = _attempt(synth_path.decide(question, response, r), response)
    if plan.base == "hazard":
        return decision
    decision = _without_empty(question, r, response, decision)
    obj = _reply_object(response)
    if decision.kind != "incomplete" and isinstance(obj, dict) and set(obj) == {"missing"}:
        if obj["missing"] not in _offered_names(question, r):
            # A missing fact outside the offered names is outside the request.
            return Decision("invalid", False, decision.digest)
    return guarded(question, r, decision, _earlier_program(question, response, r))


def _is_staged(question: str, r: Release, decision: Decision, chosen: dict) -> bool:
    """Whether an admitted decision is exactly the plan the staged reader reads this question as."""
    staged = span_staged.read(question, r)
    return staged.stage == "plan" and chosen.get("typed") == staged.typed and decision.sql == staged.sql


def _offered_names(question: str, r: Release) -> set[str]:
    """Every missing fact the reused earlier request of a question offers."""
    body = _facts_only(_named_only(synth_path.request(question, r))[0], question, r)
    out: set[str] = set()
    for b in body["response_schema"]["oneOf"]:
        props = b.get("properties", {})
        if set(props) == {"missing"}:
            out.update(n for n in props["missing"].get("enum", ()) if isinstance(n, str))
    return out


def _staged_choice(response: object, plan: _Plan) -> dict | None:
    """The offered staged option a reply names, or None."""
    obj = _reply_object(response)
    if not isinstance(obj, dict) or set(obj) != {"choice"} or plan.offer is None:
        return None
    return plan.offer.options.get(str(obj["choice"]))


def _staged_answer(question: str, response: object, r: Release, plan: _Plan) -> Decision:
    """One reply on a staged request. The transport, the single content channel and the offered
    grammar are read exactly as for every bounded choice; a named option is then admitted on its
    own verified statement by the shared assessment."""
    assert plan.offer is not None
    shell = synth_path.Offer("options", plan.offer.body, None, {})
    decision = synth_path._answer(question, response, r, shell)
    if decision.kind != "invalid":
        return decision  # incomplete, or the skip
    option = _staged_choice(response, plan)
    if option is None:
        return decision
    try:
        packet = dict(answerable=True, sql=option["sql"], missing=[])
        job = dict(question=question, arm="native", skip=None)
        return replace(assess(job, payload(compact(packet)), None, r), digest=decision.digest)
    except _ERRORS:
        return decision


_KEYED = ('"plan"', '"choice"', '"compose"')


def _attempt(decision: Decision, response: object) -> Decision:
    """An invalid reply on a reused earlier wire that carries a decision key is an attempt.

    The synthesis wire counts a written program, a choice or a composition as an attempt even
    when it is outside the offered grammar; earlier wires do not read "plan". Only the attempted
    flag changes: the kind (invalid, incomplete or blocked) stays, no SQL is added, and the
    digest is the earlier one. An admitted decision or a named gap is never touched.
    """
    if decision.kind == "sql" or decision.kind == "gap" or decision.attempted:
        return decision
    if not isinstance(response, dict):
        return decision
    try:
        raw = envelope(response)[0]
    except _ERRORS:
        return decision
    # A pure skip carries no decision key, so it stays an abstention.
    if raw and any(key in raw for key in _KEYED):
        return replace(decision, attempted=True)
    return decision


def guarded(question: str, r: Release, decision: Decision, chosen: dict | None) -> Decision:
    """A reused earlier decision, blocked as an attempt when its exact plan breaks an obligation.

    Only an admitted decision ("sql") is read. Its plan must be readable and meet every
    obligation of span_guard; anything else is blocked, never repaired.
    """
    if decision.kind != "sql":
        return decision
    try:
        if chosen is not None and _is_staged(question, r, decision, chosen):
            # The staged reader read every sentence of the question into this plan; the clause
            # obligations below are those of a one-clause question.
            return decision
        broken = chosen is None or bool(violations(question, r, chosen.get("typed")))
    except _ERRORS:
        broken = True
    return Decision("blocked", True, decision.digest) if broken else decision


def binding(question: str, release: Release, typed: dict) -> str:
    """The identity of one admitted calculation: question, release and exact typed plan (16 hex)."""
    return compose_review._identity(question, _checked(release), typed)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    r = _checked(release)
    try:
        return _program(question, response, r)
    except _ERRORS:
        return None


def _program(question: str, response: object, r: Release) -> dict | None:
    plan = _plan(question, r)
    if plan.staged is not None:
        if plan.policy != "span" or _staged_answer(question, response, r, plan).kind != "sql":
            return None
        option = _staged_choice(response, plan)
        if option is None:
            return None
        return dict(
            mode="span",
            typed=option["typed"],
            report=option["report"],
            roles=dict(
                source="staged",
                binding=binding(question, r, option["typed"]),
                readings="1",
                exact="yes",
            ),
            explanation=option["explanation"],
            sql=option["sql"],
        )
    if plan.offer is None:
        chosen = _earlier_program(question, response, r)
        if chosen is None or plan.base == "hazard":
            return chosen
        return None if violations(question, r, chosen.get("typed")) else chosen
    if plan.policy not in ("span", "guarded") or not isinstance(response, dict):
        return None
    if synth_path._answer(question, response, r, plan.offer).kind != "sql":
        return None
    raw = envelope(response)[0]
    if raw is None:
        return None
    obj = synth_path._reply(raw, plan.offer)
    selected = synth_path._selected(question, r, plan.offer, obj)
    typed = selected["typed"]
    if str(obj.get("choice")) in plan.earlier:
        # A kept earlier option is described exactly as its own wire describes it.
        chosen = _earlier_program(question, response, r)
        if chosen is not None and chosen.get("typed") == typed and not violations(question, r, typed):
            return chosen
        return dict(
            mode="guarded",
            typed=typed,
            report=selected.get("report"),
            roles=dict(source="inherited", binding=binding(question, r, typed), guard="passed"),
            explanation=prepare(typed, r).explanation,
            sql=widened(typed, r),
        )
    c = plan.composed
    g = plan.offer.grounded
    return dict(
        mode="span",
        typed=typed,
        report=selected["report"],
        roles=dict(
            program=selected["program"],
            meanings="; ".join(meanings(g)) if g is not None else "none",
            binding=binding(question, r, typed),
            source="span" if c is not None and str(obj.get("choice")) in c.options else "built",
            frame=render(c.frame) if c is not None and c.frame is not None else "none",
            canonical=(c.canon.rule or "none") if c is not None and c.canon is not None else "none",
            # How many verified readings the wording allows; "exact" only for one locked reading.
            readings=str(len(plan.offer.options)),
            exact="yes" if len(plan.offer.options) == 1 else "no",
        ),
        explanation=selected["explanation"],
        sql=selected["sql"],
    )


def check(question: str, text: str, release: Release) -> dict:
    """For QA: the verdict of one program for one question on the span reading, without a model.

    "ungrounded", "rejected at <stage>" of the synthesis chain, "rejected at
    guard" when an obligation of span_guard fails, "rejected at frame" when
    the clause frame does not derive the program (the span route would never
    offer it), or "admitted". A question no reader can read is "ungrounded".
    """
    r = _checked(release)
    try:
        return _check(question, text, r)
    except _ERRORS:
        return dict(route=route(question, r), verdict="ungrounded")


def _check(question: str, text: str, r: Release) -> dict:
    out: dict = dict(route=route(question, r))
    found = span_reader.reading(question, r)
    g, frame = found.grounded, found.frame
    if g is None:
        return dict(out, verdict="ungrounded")
    parsed = None
    if frame is not None:
        g = restated(g, frame)
    else:
        # The bounded parser's readings stand where the frame stops (the same ones composition
        # offers and the guard proves plans against).
        parsed = span_parse.parse(found, r, _per_day(question, r, g))
        if parsed.grounded is not None:
            g = parsed.grounded
    try:
        said = span_normal.wording(question, r)
        selected = verify(question, r, g, text, windows=True, wording=said)
    except Rejected as exc:
        return dict(out, verdict="rejected at " + exc.stage)
    broken = violations(question, r, selected["typed"])
    if broken:
        return dict(out, verdict="rejected at guard", guard=list(broken))
    chart = span_chart.read(question, r) if span_normal.normalize(question, r).chart else None
    if chart is not None and not span_chart.met(chart, selected["typed"], r):
        # A program on the chart's restatement must state the chart's own typed obligations.
        return dict(out, verdict="rejected at chart-obligations")
    try:
        texts = programs(frame) if frame is not None else list(parsed.texts if parsed else ())
        if chart is not None:
            texts += list(chart.programs)
        derived = {canonical_text(parse(x, True)) for x in texts}
    except _ERRORS:
        derived = set()
    if canonical_text(parse(text, True)) not in derived:
        return dict(out, verdict="rejected at frame")
    # One locked interpretation only when the frame derives exactly one reading; otherwise the
    # program is one of several readings the wording allows, and none of them is claimed exact.
    return dict(
        out,
        readings=len(derived),
        exact=len(derived) == 1,
        verdict="admitted",
        typed=selected["typed"],
        report=selected["report"],
        explanation=selected["explanation"],
        sql=selected["sql"],
        program=selected["program"],
    )


def _per_day(question: str, r: Release, g) -> bool:
    """Whether the wording groups by calendar day (the guard's own reading of it)."""
    try:
        return daily(stage_path._tokens(span_normal.wording(question, r), r)) or bool(g.daily)
    except _ERRORS:
        return bool(g.daily)


def audit(question: str, release: Release) -> dict:
    """Route, earlier outcome, policy, inherited guard verdicts, frame and candidates. No model."""
    r = _checked(release)
    plan = _plan(question, r)
    c = plan.composed if plan.composed is not None else compose(question, r)
    g = c.grounded
    found_reading = span_reader.reading(question, r)
    spans = []
    if c.frame is not None and g is not None:
        spans = [
            dict(
                start=s.start,
                end=s.end,
                role=s.role,
                evidence=s.evidence,
                text=" ".join(g.tokens[s.start : s.end]),
            )
            for s in c.frame.spans
        ]
    return dict(
        route=route(question, r),
        kind=kind(question, r),
        base=plan.base,
        policy=plan.policy,
        inherited=list(plan.inherited),
        names=list(plan.names),
        stage=c.stage,
        reason=c.reason,
        bytes=None if plan.offer is None else len(compact(plan.offer.body).encode()),
        canonical=None
        if c.canon is None
        else dict(
            rule=c.canon.rule, reverse=c.canon.reverse, evidence=list(c.canon.evidence), text=c.canon.question
        ),
        frame=None if c.frame is None else render(c.frame),
        spans=spans,
        candidates=[dict(program=p, verdict=v) for p, v in c.candidates],
        options={}
        if plan.offer is None
        else {k: v.get("program", "") for k, v in sorted(plan.offer.options.items())},
        # The effective roles of the shared reading (what the role proof checks), and the
        # source-linked lexical evidence of every span (audit only; never a decision by itself).
        # The lexical front end: each proven rewrite with its source range, and each refusal.
        normal=span_normal.summary(span_normal.normalize(question, r)),
        # The typed chart: its reading of the whole question, or why it does not read it.
        chart=span_chart.summary(span_chart.read(question, r), span_chart.refusal(question, r)),
        roles=span_reader.summary(found_reading),
        # The bounded parser's typed fragments per span, its readings, and why when none.
        parsed=span_parse.summary(
            span_parse.parse(
                found_reading,
                r,
                _per_day(question, r, found_reading.grounded) if found_reading.grounded else False,
            )
        ),
        evidence=span_lexicon.summary(span_lexicon.evidence(question, r)),
        # The staged reader: its stage, why it stopped, and which sentences it read.
        staged=span_staged.summary(span_staged.read(question, r)),
    )
