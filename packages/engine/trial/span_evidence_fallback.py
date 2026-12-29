"""What the candidate path may offer where its own readers offer nothing.

Where the candidate reader and its operators list no plan and name no missing fact, or where the
span path keeps an outcome of its own ahead of them, the candidate path asks the span path for its
request. That request can hold a branch that lets a model write a
calculation (a free `plan` of the synthesis wire), confirm one (a `report` with its `roles` of the
frame review), or pick one (a `choice` of verified plans, a `report`, a `compose`). None of those
branches was built under the guard of the candidate list, and a small model does not notice a
calculation that leaves out a word of the question ("which is larger ... report the larger
number", written as the sum of both sides).

So every such branch is offered only when the guard of the candidate list
(`span_evidence_guard`: the words of meaning, the restricting words and the unbound qualifiers,
with the same inventories) finds nothing among the words that the branch's own verified reading
does not consume:

    plan        the values and the numbers of the synthesis grounding, each number with its
                comparator (the checker requires every value used and every number used once),
                and the words of the head cue whose unit the checker binds ("how many", "the
                number of", "the total"); every other word is unread
    choice      every word, where its options admit exactly the statements of the candidate
                reader's own guarded list (the strict reader's plans or the candidates): that list
                read every word under the guard; otherwise, as below
    any other   the words its reading consumes cannot be told: every word is unread

Otherwise the request offers the skip, and the missing branch where the span path offered one. A
reply on a withheld branch is outside the offered grammar.

No model, no data.
"""

from __future__ import annotations

from collections import Counter

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_evidence_guard, span_path, synth_ground, synth_path
from trial.framework_compare import payload
from trial.relation_path import _ERRORS
from trial.span_evidence_terms import lex
from trial.span_staged_terms import WORD
from trial.suggestion_catalog import compact
from trial.synth_ground import _ADD, _HEAD_SKIP, AMOUNTS, UNITS, Grounded

# The branches that compute nothing: the skip and a missing fact.
_NEUTRAL = (frozenset({"skip"}), frozenset({"missing"}))


def calculating(body: dict) -> tuple[str, ...]:
    """The branches of a request that can yield a calculation, each named by its sorted keys
    joined by "+" ("plan", "report+roles", "choice")."""
    out: list[str] = []
    for branch in body["response_schema"]["oneOf"]:
        keys = frozenset(branch.get("properties", {}))
        if keys not in _NEUTRAL:
            out.append("+".join(sorted(keys)))
    return tuple(out)


def unread(question: str, r: Release, body: dict, listed: frozenset[str]) -> str:
    """Why the calculating branches of a fallback request may not be offered: the first branch
    whose unread words the guard refuses, as "<branch>: <reason>"; "" when every branch may be
    offered or there is none. `listed` holds the statements of the candidate reader's own guarded
    list of the question (empty where it lists none)."""
    for branch in calculating(body):
        if branch == "choice" and listed and _statements(question, r, body) == listed:
            continue
        reason = _refused(question, r, branch)
        if reason:
            return f"{branch}: {reason}"
    return ""


def withheld(question: str, r: Release, body: dict) -> synth_path.Offer:
    """The request that takes the place of a withheld fallback: the missing facts the fallback
    listed and the skip, or the skip alone."""
    names: list[str] = []
    for branch in body["response_schema"]["oneOf"]:
        props = branch.get("properties", {})
        if set(props) == {"missing"}:
            names += [n for n in props["missing"].get("enum", ()) if isinstance(n, str) and n.strip()]
    listed = tuple(dict.fromkeys(names))
    if listed:
        try:
            return synth_path.Offer("abstain", span_path._abstain_body(question, r, listed), names=listed)
        except _ERRORS:
            pass
    return synth_path.Offer("options", span_path._refusal_body(question, r), None, {})


def _statements(question: str, r: Release, body: dict) -> frozenset[str]:
    """The statements the span path admits for the options of the choice branches of its request;
    an option it does not admit stands as ""."""
    out: set[str] = set()
    for branch in body["response_schema"]["oneOf"]:
        for identity in branch.get("properties", {}).get("choice", {}).get("enum", ()):
            reply = payload(compact(dict(choice=identity)))
            decided = span_path.decide(question, reply, r)
            out.add(decided.sql if decided.kind == "sql" and decided.sql else "")
    return frozenset(out)


def _refused(question: str, r: Release, branch: str) -> str:
    """The guard's reason against one calculating branch, from the words its reading leaves
    unread; "" when it finds none."""
    try:
        toks = lex(question, r)
    except ValueError:
        return "lex"
    read: Counter[str] = Counter()
    if branch == "plan":
        try:
            read = _consumed(synth_ground.ground(question, r))
        except _ERRORS:
            return "no grounding"
    residual_at: list[int] = []
    for k, t in enumerate(toks):
        if t.kind != WORD:
            continue
        # A number written as a word is grounded as its digits ("two" as "2").
        number = isinstance(t.value, int) and not isinstance(t.value, bool)
        key = str(t.value) if number else t.text
        if read[key] > 0:
            read[key] -= 1
            continue
        residual_at.append(k)
    residual = [toks[k].text for k in residual_at]
    valued = span_evidence_guard.named(toks, residual_at, [], r)
    return (
        span_evidence_guard.unread(residual, [])
        or span_evidence_guard.restricting(toks, residual_at, [])
        or span_evidence_guard.unbound(toks, residual_at, [], r)
        or (f"value:{valued.words[0]}" if valued else "")
    )


def _consumed(g: Grounded) -> Counter[str]:
    """The words the synthesis checker binds: every word of a value or of a number with its
    comparator, and the words of the head cue."""
    out = Counter(t for t, free in zip(g.tokens, g.free, strict=True) if not free)
    out.update(g.tokens[k] for k in _head(g))
    return out


def _head(g: Grounded) -> tuple[int, ...]:
    """The positions of the head cue that `synth_ground.head` reads the asked unit from; none
    where it reads no unit."""
    t = g.tokens
    at = {k for v in g.values for k in v.at} | set(g.scoped)
    for i in range(len(t)):
        pair = list(t[i : i + 2])
        if pair in (["how", "many"], ["number", "of"], ["count", "of"]):
            j, cue = i + 2, (i, i + 1)
        elif t[i] == "count":
            j, cue = i + 1, (i,)
        else:
            j, cue = -1, ()
        if j >= 0:
            while j < len(t) and (t[j] in _HEAD_SKIP or j in at):
                j += 1
            return cue if j < len(t) and t[j] in UNITS else ()
        if pair in (["how", "much"], ["add", "up"]) or t[i] in _ADD:
            wide = pair in (["how", "much"], ["add", "up"])
            j = i + (2 if wide else 1)
            hops = 0
            while j < len(t) and hops < 5 and t[j] not in AMOUNTS and (t[j] in _HEAD_SKIP or j in at):
                j += 1
                hops += 1
            if j < len(t) and t[j] in AMOUNTS:
                return (i, i + 1) if wide else (i,)
    return ()
