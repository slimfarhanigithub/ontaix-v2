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

from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.relation_path import _ERRORS
from trial.span_evidence_items import Items, scan
from trial.span_evidence_notes import Note, agrees, notes
from trial.span_evidence_plans import describe, lower, readings, unstated, view
from trial.span_evidence_terms import P, Unit, clauses, lex, pieces, units
from trial.span_staged_plan import prepare, widened
from trial.span_staged_spec import Spec
from trial.span_staged_terms import WORD, Tok
from trial.suggestion_catalog import compact

MAX_OFFERED = 3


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
        options=[o.text for o in found.options],
    )


def split(question: str, r: Release) -> tuple[list[tuple[Tok, int]], list[Note]]:
    """The main content of a question with its sentence numbers, and its clarifications."""
    main: list[tuple[Tok, int]] = []
    found: list[Note] = []
    for sentence in units(lex(question, r)):
        for piece in pieces(sentence):
            whole = notes(piece)
            if whole:
                found += whole
                continue
            for clause in clauses(piece):
                got = notes(clause) or _joined(clause)
                if got:
                    found += got
                else:
                    main += [(t, sentence.sentence) for t in clause.tokens]
                    main.append((Tok(P, ","), sentence.sentence))
    return main, found


def _joined(clause: Unit) -> list[Note]:
    """The clarifications of a clause that states two of them joined by "and": "counted once and
    0 if none did". Both halves must be clarifications; otherwise the clause is main content."""
    toks = clause.tokens
    for i, t in enumerate(toks):
        if t.kind == WORD and t.text == "and" and 0 < i < len(toks) - 1:
            left = notes(Unit(toks[:i], clause.sentence, clause.asks, False))
            right = notes(Unit(toks[i + 1 :], clause.sentence, clause.asks, False))
            if left and right:
                return left + right
    return []


def _read(question: str, r: Release) -> Evidence:
    try:
        main, found = split(question, r)
    except ValueError as exc:
        return Evidence("none", "lex:" + str(exc)[:60])
    kinds = tuple(n.kind for n in found)
    if not any(t.kind != P for t, _ in main):
        return Evidence("none", "no-main-content", notes=kinds)
    items: Items = scan(main, r)
    if items.residual:
        words = tuple(dict.fromkeys(items.residual))
        return Evidence("refused", "residual:" + ", ".join(words)[:120], residual=words, notes=kinds)
    found += [Note("format", (unit,)) for unit in sorted(items.units)]
    ends = {n.payload[0] for n in found if n.kind == "edge_days"}
    if len(ends) > 1:
        return Evidence("refused", "contradicting-note:edge_days", notes=kinds)
    specs, why = readings(items, r, next(iter(ends), None))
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
