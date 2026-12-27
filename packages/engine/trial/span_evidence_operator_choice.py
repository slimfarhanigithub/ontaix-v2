"""The candidate reader with word-level operators: the plans of a question whose only unread words
of meaning are words an operator reads.

    question
      │ span_evidence_choice.read     anything but "empty" is returned as it is: the strict
      │                               reader's plans, the candidates, absent facts, over the cap
      │ clauses of main content       cut and claimed as the candidate reader cuts them
      │ span_evidence_items.scan      the words the scan leaves unread
      │ span_evidence_operators.find  the operators on those words, each with the tokens it takes
      │                               and its readings; a clarification that leaves amounts below
      │                               zero out is one more operator
      │ rewritten clauses             the taken tokens are out of the scan; a clause read whole as
      │                               a statement is a claimed clause; an operand is no hard
      │                               evidence of its own, the operator puts it in the plan
      │ span_evidence_guard           unchanged: a word of meaning no operator consumed refuses
      │                               the reading
      │ plans of the family           every plan of the scan, then one plan per reading of every
      │                               operator; a plan that carries no reading of an operator goes
      │ hard evidence, claims,        as the candidate reader checks them; a place the scan reads
      │ clarifications, admission     as "other than" is used by a plan that holds every other
      │                               permitted place
      │ a day stated twice            bounds every quantity of the plan that is taken over rows,
      ▼                               or the plan goes
    the same outcome as the candidate reader, with the words the operators consumed and, for each
    listed plan, the reading it took of each operator

Every listed plan passed one reading of every operator, so the consumed words are the same for
every plan of a list; the readings differ and are recorded per plan. The list is capped and
ordered as the candidate reader's.

No model, no data.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import span_evidence_choice, span_evidence_claims, span_evidence_guard, span_evidence_missing
from trial.relation_path import _ERRORS
from trial.span_evidence import Option
from trial.span_evidence_choice import (
    Choice,
    Clause,
    Hard,
    claimed,
    guarded,
    hard,
    main_content,
    parts,
    qualified,
    safe,
    with_named,
)
from trial.span_evidence_items import Items, scan
from trial.span_evidence_notes import Note
from trial.span_evidence_operators import Reading, Use, consumed, find
from trial.span_evidence_terms import WINDOW, P, lex
from trial.span_staged_spec import Rows, Spec
from trial.span_staged_terms import DATE, WORD, Tok
from trial.suggestion_catalog import compact


@dataclass(frozen=True)
class Operated:
    """The candidates of one question with what the operators read."""

    choice: Choice
    operators: tuple[str, ...] = ()  # the operators read, in reading order
    words: tuple[str, ...] = ()  # the words they consumed: the same for every listed plan
    readings: tuple[tuple[str, ...], ...] = ()  # for each option, its reading of each operator
    why: str = ""  # why the operators list nothing, where they read something


# What the operators made of a question, kept beside the candidate reader's outcome it was made from.
_CACHE: dict[tuple[str, str], tuple[Choice, Operated]] = {}
_CACHE_SIZE = 512
# The ungated outcome of a question, kept beside the gated outcome it was made from.
_UNGATED: dict[tuple[str, str], tuple[Choice, Choice]] = {}


def read(question: str, release: Release) -> Operated:
    """The candidates of one question on one release, operators included."""
    r = _checked(release)
    if not isinstance(question, str):
        return Operated(span_evidence_choice.read(question, r))
    base = span_evidence_choice.read(question, r)
    key = (question, r.model_dump_json())
    gated = base
    if base.stage == "missing" and not span_evidence_missing.offered(question, r, base.facts):
        # No phrase the strict reader names can name a fact of a business: the question is read
        # on, and the words of those phrases are unread words under the guard. The outcome of
        # that reading counts only where it lists a plan.
        base = _ungated(question, r, base)
    if base.stage not in ("empty", "candidates"):
        return Operated(base if base.options else gated)
    kept = _CACHE.get(key)
    if kept is not None and kept[0] is base:
        return kept[1]
    if len(_CACHE) >= _CACHE_SIZE:
        _CACHE.clear()
    try:
        made = _read(question, r, base, base.stage == "candidates")
    except _ERRORS:
        made = Operated(base)
    if gated is not base and not made.choice.options:
        made = Operated(gated)
    _CACHE[key] = (base, made)
    return made


def _ungated(question: str, r: Release, base: Choice) -> Choice:
    """The candidate reader's outcome of a question whose named absent facts name no fact, read
    without that gate; the gated outcome where the reading fails."""
    key = (question, r.model_dump_json())
    kept = _UNGATED.get(key)
    if kept is not None and kept[0] is base:
        return kept[1]
    if len(_UNGATED) >= _CACHE_SIZE:
        _UNGATED.clear()
    try:
        made = span_evidence_choice._read(question, r, gated=False)
    except _ERRORS:
        made = base
    _UNGATED[key] = (base, made)
    return made


def summary(found: Operated) -> dict:
    """For audit: the candidate reader's summary with the operators, the words they consumed and
    the reading each offered plan took."""
    return dict(
        span_evidence_choice.summary(found.choice),
        operators=list(found.operators),
        consumed=list(found.words),
        readings=[list(texts) for texts in found.readings],
        why=found.why,
    )


def _read(question: str, r: Release, base: Choice, listed: bool) -> Operated:
    """The plans the operators give where the candidate reader lists none. Where it lists some
    (`listed`), they stand unless the scan leaves "all" unread before a row noun and a condition:
    that word is the universal operator's, and the list is then the operator's or none."""
    try:
        found, notes = parts(question, r)
        said = span_evidence_claims.read(question, r)
        toks = lex(question, r)
    except ValueError:
        return Operated(base)
    found = claimed(found, said, r)
    scanned = [c for c in found if not c.consumed and not c.example]
    main = main_content(scanned)
    if not any(t.kind != P for t, _ in main):
        return Operated(base)
    tokens = [t for t, _ in main]
    unread = frozenset((tokens[k].start, tokens[k].end) for k in scan(main, r).residual_at)
    # "all" is the universal operator's word whether the scan reads it or not.
    unread |= {(t.start, t.end) for t in tokens if t.kind == WORD and t.text == "all"}
    uses = find([(c.tokens, c.sentence, c.unread) for c in scanned], unread, r)
    if listed:
        uses = [u for u in uses if u.operator == "universal" and u.words[:1] == ("all",)]
        if not uses:
            return Operated(base)
        base = Choice("empty", "unread condition:all", strict=base.strict, hard=base.hard)
    uses += _stated([*notes, *(Note("sign_out", (False,)) for c in said.claims if c.kind == "sign_out")])
    found = _rewritten(found, uses, r)
    need = hard(found)
    twice = _repeated(found)
    parent = span_evidence_guard.parent_day(toks, r)
    read_all = [c for c in found if not c.consumed]
    readings_of = [read_all]
    if any(c.unread for c in read_all):
        readings_of.append([c for c in read_all if not c.unread])
    uses = sorted(uses, key=lambda use: all(reading.statement for reading in use.readings))
    fits: list[tuple[Option, bool, tuple[str, ...]]] = []
    names = tuple(u.operator for u in uses)
    why = ""
    for kept in readings_of:
        main = main_content(kept)
        if not any(t.kind != P for t, _ in main):
            why = why or "no-main-content"
            continue
        items = scan(main, r)
        left_out = [
            c.tokens for c in found if (c.example and not c.claimed) or (c not in kept and not c.consumed)
        ]
        tokens = [t for t, _ in main]
        spoiled = guarded(tokens, items, left_out)
        if spoiled:
            why = why or "unread " + spoiled
            continue
        loose = qualified(tokens, items, left_out, r)
        stated = [*notes, *(Note("unit", (unit,)) for unit in sorted(items.units))]
        specs, reason = span_evidence_choice._specs(items, r, stated)
        if reason == "too many readings":
            if loose:
                why = why or "unread " + loose
                continue
            over = Choice(
                "over", reason, found=span_evidence_choice.MAX_CANDIDATES + 1, strict=base.strict, hard=need
            )
            return Operated(over, names, consumed(uses))
        why = why or reason
        valued = span_evidence_guard.named(tokens, items.residual_at, left_out, r)
        eased = with_named(_eased(need, items, r), valued)
        for spec in specs:
            plans = _variants(spec, uses, r)
            if not plans:
                why = why or "no plan carries a reading of every operator"
            for plan, texts, settled in plans:
                if not safe(plan, parent):
                    why = why or "unsafe plan"
                    continue
                if not _everywhere(plan, twice):
                    why = why or "a day stated twice bounds one quantity only"
                    continue
                claims = tuple(c for c in said.claims if c.kind not in settled)
                try:
                    got = span_evidence_choice._candidate(question, r, plan, stated, eased, claims)
                except _ERRORS:
                    got = None
                if got is not None and loose:
                    why = why or "unread " + loose
                elif got is not None:
                    fits.append((*got, texts))
    agreed = [(o, t) for o, ok, t in fits if ok] or [(o, t) for o, _, t in fits]
    options: dict[str, tuple[Option, tuple[str, ...]]] = {}
    sqls: set[str] = set()
    for option, texts in agreed:
        key = compact(option.typed)
        if key not in options and option.sql not in sqls:
            options[key] = (option, texts)
            sqls.add(option.sql)
    count = len(options)
    if not count:
        return Operated(base, names, consumed(uses), why=why or "no plan fits the hard evidence")
    if count > span_evidence_choice.MAX_CANDIDATES:
        over = Choice("over", "", found=count, strict=base.strict, hard=need)
        return Operated(over, names, consumed(uses))
    ordered = span_evidence_choice._ordered(question, r, [o for o, _ in options.values()])
    by_plan = {compact(o.typed): t for o, t in options.values()}
    plans = Choice("candidates", "", ordered, count, base.strict, hard=need)
    return Operated(plans, names, consumed(uses), tuple(by_plan[compact(o.typed)] for o in ordered))


def _stated(notes: list[Note]) -> list[Use]:
    """A clarification that leaves amounts below zero out (and amounts of zero, where it says so)
    is an operator: the plan bounds each row's amount."""
    out: list[Use] = []
    for note in notes[:1] if len({n.payload[:1] for n in notes if n.kind == "sign_out"}) > 1 else notes:
        if note.kind != "sign_out" or out:
            continue
        op = "gt" if note.payload[0] else "ge"
        rows = Rows(bounds=(("cents", op, 0),))

        def apply(spec: Spec, r: Release, rows: Rows = rows) -> Spec | None:
            merged = spec.scope.merge(rows)
            return None if merged is None else replace(spec, scope=merged)

        text = "rows with an amount below 0 are left out" + (", and those of 0" if note.payload[0] else "")
        out.append(Use("sign", (), frozenset(), (Reading(text, apply),)))
    return out


def _rewritten(found: list[Clause], uses: list[Use], r: Release) -> list[Clause]:
    """The clauses without the tokens the operators took: a clause read whole is a claimed clause
    with its tokens, one emptied by its operators a claimed clause without any."""
    taken = frozenset(key for use in uses for key in use.taken)
    whole = frozenset(key for use in uses if use.whole for key in use.taken)
    swaps = {key: text for use in uses for key, text in use.swaps}
    links = {key: terms for use in uses for key, terms in use.links}
    out: list[Clause] = []
    for c in found:
        keys = [(t.start, t.end) for t in c.tokens if t.kind != P]
        if c.consumed or c.example or not any(key in taken or key in swaps for key in keys):
            out.append(c)
            continue
        if all(key in whole for key in keys):
            out.append(replace(c, claimed=True))
            continue
        rest: list[Tok] = []
        for t in c.tokens:
            key = (t.start, t.end)
            if t.kind == P:
                rest.append(t)
            elif key in links:
                rest += links[key]
            elif key in swaps:
                rest.append(Tok(WORD, swaps[key], None, t.start, t.end))
            elif key not in taken:
                rest.append(t)
        if any(t.kind != P for t in rest):
            out.append(span_evidence_choice._clause(tuple(rest), c.sentence, c.mark, r))
        else:
            out.append(Clause((), c.sentence, c.mark, False, False, True, claimed=True))
    return out


def _repeated(found: list[Clause]) -> frozenset[str]:
    """The days the main content states more than once ("in 2025 ... its 2025 rows")."""
    seen: dict[str, int] = {}
    for c in found:
        if c.consumed or c.example:
            continue
        for t in c.tokens:
            if t.kind == DATE:
                days = [str(t.value)]
            elif t.kind == WINDOW and isinstance(t.value, tuple):
                days = [str(day) for day in t.value]
            else:
                continue
            for day in days:
                seen[day] = seen.get(day, 0) + 1
    return frozenset(day for day, count in seen.items() if count > 1)


def _everywhere(spec: Spec, twice: frozenset[str]) -> bool:
    """Whether a day the question states more than once bounds every quantity of the plan that
    is taken over rows: a plan that bounds one quantity by it and leaves another open reads one
    of the two statements away."""
    if not twice:
        return True
    quantities = [keep[0] for keep in spec.keeps]
    quantities += [m for m in (spec.measure, spec.result) if m is not None]
    for m in quantities:
        rows = m[-1] if m and isinstance(m[-1], Rows) else None
        if rows is None:
            continue
        merged = spec.scope.merge(rows)
        days = {day for _, day in (merged.days if merged is not None else rows.days)}
        if not twice <= days:
            return False
    return True


def _variants(spec: Spec, uses: list[Use], r: Release) -> list[tuple[Spec, tuple[str, ...], frozenset[str]]]:
    """One plan per reading of every operator, with the text of each reading it took and the kinds
    of claim those readings settle; a plan no reading of an operator applies to goes."""
    out: list[tuple[Spec, tuple[str, ...], frozenset[str]]] = [(spec, (), frozenset())]
    for use in uses:
        grown: list[tuple[Spec, tuple[str, ...], frozenset[str]]] = []
        for plan, texts, settled in out:
            for reading in use.readings:
                try:
                    made = reading.apply(plan, r)
                except _ERRORS:
                    made = None
                if made is not None and all(made != other for other, _, _ in grown):
                    grown.append((made, (*texts, reading.text), settled | reading.settles))
        out = grown
        if not out:
            break
    return out


def _eased(need: Hard, items: Items, r: Release) -> Hard:
    """The hard evidence without a place the scan read as every other permitted place ("other than
    Ridge"): the plan holds those other places."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    permitted = frozenset(event.permitted_areas)
    stated = [c.value for c in items.conds if c.kind == "areas" and isinstance(c.value, frozenset)]
    named = frozenset().union(*stated) if stated else frozenset()
    turned = need.areas - named
    if turned and any(value == permitted - turned for value in stated):
        return replace(need, areas=need.areas - turned)
    return need
