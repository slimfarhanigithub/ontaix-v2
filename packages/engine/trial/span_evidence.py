"""The evidence reader: a question becomes the plans its content gives evidence for, or is refused.

The staged reader reads a closed list of sentence patterns, so one unread sentence refuses a
question. This reader does not depend on sentence patterns or on word order:

    question
      │ span_evidence_terms.lex       typed tokens; units (sentences, bracketed remarks, clauses)
      │ span_evidence_notes.notes     a unit that is a clarification (edge, empty, repeat, ties,
      │                               sign, format); every other unit is main content
      │ span_evidence_items.scan      the content of the main units: conditions, bounds, heads,
      │                               cues; a word that is none of these and no general word is
      │                               residual, and one residual word refuses the question
      │ span_evidence_plans.readings  every plan of the closed family that the items give
      │                               evidence for and that uses every cue
      │ span_evidence_notes.agrees    each clarification must be true of a plan, or the plan goes
      │ lower, prepare, widened       the released compiler
      ▼ portable_admission            the shared scalar screen and admission

The outcome:

    none      nothing is read (out of bounds, or no main content)
    refused   a residual word, no plan, a contradicted clarification, a plan that fails a check,
              or more plans than can be told apart; `reason` names which
    single    exactly one plan
    several   two or three plans whose one-line renderings differ; offered as a bounded choice

No model, no data. The result is cached per question and release.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.relation_path import _ERRORS
from trial.span_evidence_clauses import clarify
from trial.span_evidence_facts import facts
from trial.span_evidence_forms import OPENERS, forms, inline, lead, tail
from trial.span_evidence_items import Items, scan
from trial.span_evidence_notes import Note, agrees, notes
from trial.span_evidence_plans import describe, lower, readings, unstated, view
from trial.span_evidence_terms import P, Unit, clauses, lex, pieces, units
from trial.span_staged_plan import prepare, widened
from trial.span_staged_spec import Spec
from trial.span_staged_terms import WORD, Tok
from trial.suggestion_catalog import compact

MAX_OFFERED = 3
_JOINS = 3
_TURNS = frozenset("not never no nor neither without only double twice both either".split())
_MERGES = frozenset("merged merge collapsed collapse treated share shares belong belongs".split())
# A word written with a capital inside a sentence: a name, never an ordinary word.


@dataclass(frozen=True)
class Option:
    """One verified plan and its one-line rendering."""

    spec: Spec
    typed: dict
    sql: str
    explanation: str
    text: str


@dataclass(frozen=True)
class Evidence:
    """How far the evidence reader got with one question."""

    stage: str  # none, refused, single or several
    reason: str = ""
    options: tuple[Option, ...] = ()
    residual: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    facts: tuple[str, ...] = ()  # noun phrases among the residual words that may name absent data


_CACHE: dict[tuple[str, str], Evidence] = {}
_CACHE_SIZE = 512


def read(question: str, release: Release) -> Evidence:
    """The evidence reading of one question on one release."""
    r = _checked(release)
    if not isinstance(question, str):
        return Evidence("none", "lex:not-text")
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        try:
            _CACHE[key] = _read(question, r)
        except _ERRORS as exc:
            _CACHE[key] = Evidence("refused", "error:" + str(exc)[:60])
    return _CACHE[key]


def summary(found: Evidence) -> dict:
    """For audit: the stage, the reason, the residual words and each offered rendering."""
    return dict(
        stage=found.stage,
        reason=found.reason,
        residual=list(found.residual),
        notes=list(found.notes),
        facts=list(found.facts),
        options=[o.text for o in found.options],
    )


def split(question: str, r: Release) -> tuple[list[tuple[Tok, int]], list[Note]]:
    """The main content of a question with its sentence numbers, and its clarifications."""
    return _split(question, r, _stated)


def _split(
    question: str, r: Release, stated: Callable[[Unit, int], list[Note]]
) -> tuple[list[tuple[Tok, int]], list[Note]]:
    """The split of a question by one reading of clarifications. A clause that is none is main
    content: a tail of clarifications is cut from it, and the clarifications written inside it
    are taken out."""
    main: list[tuple[Tok, int]] = []
    found: list[Note] = []
    for sentence in units(lex(question, r)):
        for piece in pieces(sentence):
            whole = stated(piece, _JOINS)
            if whole:
                found += whole
                continue
            parts = clauses(piece)
            skip = -1
            for k, clause in enumerate(parts):
                if k == skip:
                    continue
                got = stated(clause, _JOINS)
                if k + 1 < len(parts) and _mark(piece, clause) == "(" and not stated(parts[k + 1], _JOINS):
                    # A clarification with a bracketed remark inside it: "credits (negative
                    # amounts) reduce the total".
                    both = Unit(clause.tokens + parts[k + 1].tokens, clause.sentence, clause.asks, False)
                    joined = stated(both, _JOINS)
                    if joined:
                        found += joined
                        skip = k + 1
                        continue
                if got:
                    found += got
                    continue
                head, said = tail(clause, stated, _JOINS)
                kept, inside = inline(head.tokens)
                found += said + inside
                main += [(t, sentence.sentence) for t in kept]
                main.append((Tok(P, _mark(piece, clause)), sentence.sentence))
    return main, found


def _mark(piece: Unit, clause: Unit) -> str:
    """The mark that ends a clause of main content: "(" where a bracketed remark was cut out
    behind it, otherwise a comma."""
    last = clause.tokens[-1]
    at = next((i for i, t in enumerate(piece.tokens) if t is last), None)
    after = piece.tokens[at + 1] if at is not None and at + 1 < len(piece.tokens) else None
    return "(" if after is not None and after.kind == P and after.text == "(" else ","


def _stated(unit: Unit, joins: int) -> list[Note]:
    """The clarifications a unit states: by the closed vocabulary of one family, as a whole
    clause, or as clarifications joined by "and" or a comma ("counted once and 0 if none did").
    Every part must be a clarification; otherwise the unit is main content."""
    got = clarify(unit) or forms(unit)
    if not got:
        # The closed vocabulary of repeats and of ties holds words that turn a statement round;
        # it reads a clause only where none of them stands.
        got = [n for n in notes(unit) if not _turned(unit, n.kind)]
    if not got:
        bare = lead(unit)
        if bare is not None:
            return _stated(bare, joins)
    if got or not joins:
        return got
    toks = unit.tokens
    for i, t in enumerate(toks):
        cut = (t.kind == WORD and t.text == "and") or (t.kind == P and t.text == ",")
        opens = t.kind == WORD and t.text in OPENERS  # a clarification that starts without "and"
        if (cut or opens) and 0 < i < len(toks) - 1:
            left = _stated(Unit(toks[:i], unit.sentence, unit.asks, False), 0)
            if not left:
                continue
            rest = toks[i + 1 :] if cut else toks[i:]
            right = _stated(Unit(rest, unit.sentence, unit.asks, False), joins - 1)
            if right:
                return left + right
    return []


def _turned(unit: Unit, kind: str) -> bool:
    """Whether a word that turns a statement round stands in a clause read by the closed
    vocabulary of repeats or of ties, which does not read such a word. "Count rows, not days"
    is the one contrast that vocabulary reads."""
    if kind not in ("repeat", "ties"):
        return False
    words = [t.text for t in unit.tokens if t.kind == WORD]
    turns = [w for w in words if w in _TURNS or (kind == "repeat" and w in _MERGES)]
    contrast = kind == "repeat" and words[:1] in (["count"], ["counting"]) and turns == ["not"]
    return bool(turns) and not contrast


def _read(question: str, r: Release) -> Evidence:
    try:
        main, found = split(question, r)
    except ValueError as exc:
        return Evidence("none", "lex:" + str(exc)[:60])
    return settle(question, r, main, found)


def settle(question: str, r: Release, main: list[tuple[Tok, int]], found: list[Note]) -> Evidence:
    """The outcome of a question from its main content and its clarifications."""
    found = list(found)
    kinds = tuple(n.kind for n in found)
    if not any(t.kind != P for t, _ in main):
        return Evidence("none", "no-main-content", notes=kinds)
    items: Items = scan(main, r)
    if items.residual:
        words = tuple(dict.fromkeys(items.residual))
        named = facts(main, items.residual_at, r)
        return Evidence(
            "refused", "residual:" + ", ".join(words)[:120], residual=words, notes=kinds, facts=named
        )
    found += [Note("unit", (unit,)) for unit in sorted(items.units)]
    ends = {n.payload[0] for n in found if n.kind in ("edge_days", "edge_all")}
    if len(ends) > 1:
        return Evidence("refused", "contradicting-note:edge_days", notes=kinds)
    rules = {n.payload[1] for n in found if n.kind == "ties" and n.payload[:1] == ("break",)}
    if len(rules) > 1:
        return Evidence("refused", "contradicting-note:ties", notes=kinds)
    specs, why = readings(items, r, next(iter(ends), None), next(iter(rules), None))
    if not specs:
        return Evidence("refused", "no-plan:" + why[:100], notes=kinds)
    options: dict[str, Option] = {}
    failed = ""
    for spec in specs:
        try:
            typed = lower(spec, r)
        except _ERRORS as exc:
            return Evidence("refused", "lower:" + str(exc)[:80], notes=kinds)
        seen = view(spec, r)
        if unstated(spec) and not any(n.kind == "empty" and n.payload[0] == "region" for n in found):
            return Evidence("refused", "no-plan:an empty region without a stated value", notes=kinds)
        wrong = next((n.kind for n in found if not agrees(n, seen)), None)
        if wrong is not None:
            failed = failed or wrong
            continue
        option = _verified(question, r, spec, typed)
        if option is None:
            return Evidence("refused", "check", notes=kinds)
        options.setdefault(compact(typed), option)
    if not options:
        return Evidence("refused", "contradicting-note:" + failed, notes=kinds)
    offered = tuple(options.values())
    if len(offered) == 1:
        return Evidence("single", "", offered, notes=kinds)
    if len(offered) > MAX_OFFERED or len({o.text for o in offered}) != len(offered):
        return Evidence("refused", "ambiguous", notes=kinds)
    return Evidence("several", "", offered, notes=kinds)


def _verified(question: str, r: Release, spec: Spec, typed: dict) -> Option | None:
    """The plan compiled, screened and admitted, or None."""
    try:
        explanation = prepare(typed, r).explanation
        sql = widened(typed, r)
        if screen(sql, r) is not None:
            return None
        packet = dict(answerable=True, sql=sql, missing=[])
        job = dict(question=question, arm="native", skip=None)
        if assess(job, payload(compact(packet)), None, r).kind != "sql":
            return None
    except _ERRORS:
        return None
    return Option(spec, typed, sql, explanation, describe(spec, r))
