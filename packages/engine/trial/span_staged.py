"""The staged reader: a question of several sentences becomes one typed plan, or is refused.

Analysts who are asked to be precise write a specification: a scope, a quantity per entity, a
bound that keeps some entities, the number to report, and sentences that clarify how to count.
This reader takes such a question sentence by sentence:

    question
      │ span_staged_terms.sentences   sentences, stage markers, release terms, numbers, dates
      │ span_staged_grammar.read      each sentence as typed acts (every reading), or unread
      │ span_staged_spec.assemble     the acts in order as one specification; clarifications
      │                               must agree with it
      │ span_staged_plan.lower        the specification in the released plan language
      │ prepare, widened              the released compiler (plus a checked day literal)
      │ portable_admission.screen     the shared scalar screen
      ▼ portable_admission.assess     the shared admission of the question and the statement

A question is read only when every sentence is read, the sentences assemble, and every reading
that assembles states the same plan. Otherwise nothing is offered:

    none      no sentence is read at all, or the question is out of bounds
    refused   some sentence is unread, the sentences do not assemble, a clarification
              contradicts the calculation, two readings give different plans, or the plan fails
              a check; `reason` names which
    plan      one verified plan

No model, no data. The result is cached per question and release.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import span_staged_grammar
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.relation_path import _ERRORS
from trial.span_staged_plan import lower, prepare, widened
from trial.span_staged_spec import ALL, REF, Rows, Spec, assemble
from trial.span_staged_terms import BAD, Terms, sentences
from trial.suggestion_catalog import compact

MAX_COMBINATIONS = 64

# Nouns for a negative amount of money, and nouns that stand for any summed value.
_MONEY_NOUNS = frozenset(
    "credit refund debit rebate discount reversal deduction chargeback penalty charge fee".split()
)
_VALUE_NOUNS = frozenset(
    "value amount entry figure number one item correction adjustment quantity reading record".split()
)


@dataclass(frozen=True)
class Staged:
    """How far the staged reader got with one question."""

    stage: str  # none, refused or plan
    reason: str = ""
    spec: Spec | None = None
    typed: dict | None = None
    sql: str = ""
    explanation: str = ""
    read: tuple[bool, ...] = ()  # per sentence: whether it was read


_CACHE: dict[tuple[str, str], Staged] = {}
_CACHE_SIZE = 512


def read(question: str, release: Release) -> Staged:
    """The staged reading of one question on one release."""
    r = _checked(release)
    if not isinstance(question, str):
        return Staged("none", "lex:not-text")
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        _CACHE[key] = _read(question, r)
    return _CACHE[key]


def summary(found: Staged) -> dict:
    """For audit: the stage, the reason and which sentences were read."""
    return dict(
        stage=found.stage,
        reason=found.reason,
        read=list(found.read),
        explanation=found.explanation or None,
    )


def _read(question: str, r: Release) -> Staged:
    try:
        found = sentences(question, r)
    except _ERRORS as exc:
        return Staged("none", "lex:" + str(exc)[:60])
    terms = Terms(r)
    readings: list[list[tuple[tuple, ...]]] = []
    read_flags: list[bool] = []
    reason = ""
    for s in found:
        options: list[tuple[tuple, ...]] = []
        if not any(t.kind == BAD for t in s.tokens):
            try:
                raw = span_staged_grammar.read(s.tokens)
            except _ERRORS:
                raw = []
                reason = reason or "sentence-too-complex"
            for acts in raw:
                fixed = _resolved(acts, terms, r)
                if fixed is not None and fixed not in options:
                    options.append(fixed)
        readings.append(options)
        read_flags.append(bool(options))
    flags = tuple(read_flags)
    if not any(flags):
        return Staged("none", "no-sentence-read", read=flags)
    if not all(flags):
        return Staged("refused", reason or f"unread-sentence:{flags.index(False) + 1}", read=flags)
    if not _ordered(found, readings):
        return Staged("refused", "stage-after-final", read=flags)
    size = 1
    for options in readings:
        size *= len(options)
        if size > MAX_COMBINATIONS:
            return Staged("refused", "too-many-readings", read=flags)
    related = isinstance(r, RelatedRelease)
    plans: dict[str, tuple[Spec, dict]] = {}
    why = ""
    for choice in product(*readings):
        try:
            acts = _anaphora(tuple(a for sentence in choice for a in sentence))
            spec = assemble(acts, related)
            typed = lower(spec, r)
        except _ERRORS as exc:
            why = why or str(exc)[:80]
            continue
        plans.setdefault(compact(typed), (spec, typed))
    if not plans:
        return Staged("refused", why.removeprefix("staged:") or "no-specification", read=flags)
    if len(plans) > 1:
        return Staged("refused", "ambiguous", read=flags)
    ((spec, typed),) = plans.values()
    try:
        explanation = prepare(typed, r).explanation
        sql = widened(typed, r)
    except _ERRORS:
        return Staged("refused", "compile", spec, typed, read=flags)
    try:
        if screen(sql, r) is not None:
            return Staged("refused", "screen", spec, typed, read=flags)
        packet = dict(answerable=True, sql=sql, missing=[])
        job = dict(question=question, arm="native", skip=None)
        if assess(job, payload(compact(packet)), None, r).kind != "sql":
            return Staged("refused", "admission", spec, typed, read=flags)
    except _ERRORS:
        return Staged("refused", "admission", spec, typed, read=flags)
    return Staged("plan", "", spec, typed, sql, explanation, flags)


def _ordered(found: tuple, readings: list[list[tuple[tuple, ...]]]) -> bool:
    """A sentence opened by "finally" or "lastly" is the last stage: only clarifications follow."""
    for i, s in enumerate(found):
        if not s.last:
            continue
        for options in readings[i + 1 :]:
            if any(any(a[0] != "note" for a in acts) for acts in options):
                return False
    return True


def _resolved(acts: tuple[tuple, ...], terms: Terms, r: Release) -> tuple[tuple, ...] | None:
    """The acts of one sentence with the release applied: a sign clarification bound to a field,
    and "all four depots" checked against the number of permitted areas or regions."""
    out: list[tuple] = []
    for act in acts:
        if act[0] == "note" and act[1] == "sign_raw":
            note = _sign(act[2], terms)
            if note is None:
                return None
            out.append(note)
        elif act[0] == "note" and act[1] == "zero_fill" and act[2][1] is not None:
            sizes = {len(terms.event.permitted_areas)}
            if isinstance(r, RelatedRelease):
                sizes.add(len(r.permitted_zones))
            if act[2][1] not in sizes:
                return None
            out.append(act)
        else:
            out.append(act)
    return tuple(out)


def _sign(nouns: tuple[str, ...], terms: Terms) -> tuple | None:
    """The clarification "negative X lower the sum" with X resolved: a summed field of the
    release, money, or any summed value. None when a noun names none of them."""
    found: set[str | None] = set()
    for noun in nouns:
        if noun in ("units", "cents"):
            found.add(noun)  # the unit word of a summed field
            continue
        stem = _singular(noun)
        fields = [f for f, words in terms.measure_words.items() if stem in words or noun in words]
        if len(fields) == 1:
            found.add(fields[0])
        elif stem in _MONEY_NOUNS:
            found.add("money")
        elif stem in _VALUE_NOUNS or fields:
            found.add(None)
        else:
            return None
    named = found - {None, "money"}
    if len(named) > 1:
        return None
    if named:
        field = named.pop()
        if "money" in found and field not in ("cents", "budget"):
            return None
        return ("note", "sign", field)
    return ("note", "sign", "money" if "money" in found else None)


def _singular(noun: str) -> str:
    if noun.endswith("ies") and len(noun) > 4:
        return noun[:-3] + "y"
    if noun.endswith("s") and not noun.endswith("ss"):
        return noun[:-1]
    return noun


def _anaphora(acts: tuple[tuple, ...]) -> tuple[tuple, ...]:
    """Rows named by "such" or "those" are the rows of the quantity defined last, or every row in
    scope when no quantity was defined."""
    last = ALL
    out: list[tuple] = []
    for act in acts:
        fixed = _pointed(act, last)
        assert isinstance(fixed, tuple)
        if fixed[0] == "define" and fixed[2] and isinstance(fixed[2][-1], Rows):
            last = fixed[2][-1]
        elif fixed[0] == "ends":
            last = fixed[1]
        out.append(fixed)
    return tuple(out)


def _pointed(node: object, last: Rows) -> object:
    """A value of an act with every "rows named before" replaced by those rows."""
    if isinstance(node, Rows):
        if REF not in node.bounds:
            return node
        plain = replace(node, bounds=tuple(b for b in node.bounds if b != REF))
        merged = plain.merge(last)
        if merged is None:
            raise ValueError("staged:conflicting-reference")
        return merged
    if isinstance(node, tuple):
        return tuple(_pointed(x, last) for x in node)
    return node
