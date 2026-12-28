"""The candidate path with flagged lists. For measurement only: nothing calls this module, and
`span_evidence_choice_path` and `span_evidence_path` are unchanged by it.

The candidate reader lists nothing where a reading ignores a word that can change what is asked
(span_evidence_guard). This path builds that list anyway, from the same plans, and tells the model
which words the list was built without, so the model decides on a narrow question whether they
change the calculation:

    candidate reader offers plans          the same request as `span_evidence_choice_path`
    candidate reader names absent facts    the missing branch and the skip, unchanged
    candidate reader lists nothing         the reading again, where only an unread word of
                                           meaning (polarity, condition, restriction) stopped it:
                                           every plan of the family that uses the hard evidence,
                                           no plan a read claim contradicts, no impossible plan,
                                           no row day where the question speaks of the parent's
                                           day; a report of the scan that is no word of the
                                           question still stops a reading, and so does an
                                           unread content word that may qualify what is
                                           counted, unless it stands in a quoted sentence
      one to eight such plans              a flagged list: the choice of them and the skip, with
                                           each unread word and the sentence it stands in quoted
                                           before the options
      more than eight, or the request      the skip alone
      over its byte limit
      none                                 what `span_evidence_choice_path` makes of the question

The outcomes the span path keeps (a checked plan or choice, a place outside the release, an
owner's context, a relative period) are kept here too. A chosen flagged option is decided as
every staged choice is and admitted on its own verified statement; its program says
source=flagged, exact=no and names the unread words. No public call raises.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import (
    compose_path,
    compose_review,
    span_evidence_choice,
    span_evidence_choice_path,
    span_evidence_guard,
    span_path,
    stage_path,
    synth_path,
)
from trial.bound_path import _object
from trial.candidate_adapter import Decision
from trial.relation_path import _ERRORS
from trial.span_evidence_choice import Choice, Guard, Qualify
from trial.span_evidence_items import Items
from trial.span_evidence_plans import view
from trial.span_evidence_terms import lex
from trial.span_staged_terms import WORD, Tok
from trial.suggestion_catalog import compact

SECTION_HEAD = "Words not read"
SECTION_INTRO = "The options were built without reading these words of the question:"
SECTION_RULE = (
    "Choose an option only if its text states the whole calculation, including what these words "
    'require. Otherwise reply {"skip":true}.'
)
_KINDS = frozenset({"polarity", "condition", "restriction"})
# A period after one letter and a period ("e.g.", "i.e.") ends no sentence.
_ABBREVIATION = re.compile(r"(?:^|[\s(])(?:[A-Za-z]\.)+$")


@dataclass(frozen=True)
class Unread:
    """One word a flagged list was built without: its text, its kind and the sentence of the
    question it stands in, quoted."""

    word: str
    kind: str  # polarity, condition or restriction
    quote: str
    at: int  # where the word stands in the question


@dataclass(frozen=True)
class Flagged:
    """The reading of a question the candidate reader lists nothing for, with the unread words
    allowed."""

    choice: Choice  # candidates, over or empty
    words: tuple[Unread, ...] = ()

    @property
    def flagged(self) -> bool:
        return self.choice.stage == "candidates"


_CACHE: dict[tuple[str, str], Flagged | None] = {}
_CACHE_SIZE = 512


def read(question: str, release: Release) -> Flagged | None:
    """The flagged reading of a question, or None where the candidate reader lists plans, names
    absent facts, is over its cap or reads nothing."""
    r = _checked(release)
    if not isinstance(question, str):
        return None
    key = (question, r.model_dump_json())
    if key not in _CACHE:
        if len(_CACHE) >= _CACHE_SIZE:
            _CACHE.clear()
        try:
            _CACHE[key] = _read(question, r)
        except _ERRORS:
            _CACHE[key] = None
    return _CACHE[key]


def section(words: tuple[Unread, ...]) -> str:
    """The part of a flagged request before its options: each unread word with its sentence."""
    lines = [SECTION_HEAD, SECTION_INTRO]
    by_quote: dict[str, list[str]] = {}
    for w in sorted(words, key=lambda w: w.at):
        listed = by_quote.setdefault(w.quote, [])
        if w.word not in listed:
            listed.append(w.word)
    for quote, listed in by_quote.items():
        lines.append("- " + ", ".join(f'"{w}"' for w in listed) + f' in: "{quote}"')
    lines.append(SECTION_RULE)
    return "\n".join(lines)


def kind(question: str, release: Release) -> str | None:
    """'span' where a flagged list is offered, 'refused' where the skip alone is, otherwise as
    the candidate path."""
    r = _checked(release)
    plan = _offer(question, r)
    if plan is not None:
        return "span" if plan.policy == "span" else "refused"
    return span_evidence_choice_path.kind(question, r)


def request(question: str, release: Release) -> dict:
    """The one request of a question."""
    r = _checked(release)
    plan = _offer(question, r)
    if plan is not None and plan.offer is not None:
        return plan.offer.body
    return span_evidence_choice_path.request(question, r)


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    plan = _offer(question, r)
    if plan is None or plan.offer is None:
        return span_evidence_choice_path.decide(question, response, r)
    try:
        if plan.policy == "span":
            return span_path._staged_answer(question, response, r, plan)
        return synth_path._answer(question, response, r, plan.offer)
    except _ERRORS:
        return span_path.decide(question, response, r)


def program(question: str, response: object, release: Release) -> dict | None:
    """For review: the exact typed plan behind an admitted reply, or None."""
    r = _checked(release)
    plan = _offer(question, r)
    if plan is None:
        return span_evidence_choice_path.program(question, response, r)
    if plan.policy != "span" or plan.offer is None:
        return None
    try:
        if span_path._staged_answer(question, response, r, plan).kind != "sql":
            return None
        option = span_path._staged_choice(response, plan)
    except _ERRORS:
        return None
    if option is None:
        return None
    found = read(question, r)
    words = found.words if found is not None else ()
    return dict(
        mode="span",
        typed=option["typed"],
        report=option["report"],
        roles=dict(
            source="flagged",
            binding=span_path.binding(question, r, option["typed"]),
            readings=str(len(plan.offer.options)),
            exact="no",
            unread=",".join(_distinct(w.word for w in words)),
        ),
        explanation=option["compiled"],
        sql=option["sql"],
    )


def audit(question: str, release: Release) -> dict:
    """The candidate path's audit with the flagged reading of the question."""
    r = _checked(release)
    found = read(question, r)
    plan = _offer(question, r)
    if plan is None:
        out = dict(span_evidence_choice_path.audit(question, r))
    else:
        out = dict(span_path.audit(question, r))
    out["flagged"] = dict(
        flagged=plan is not None and plan.policy == "span",
        stage=found.choice.stage if found is not None else "",
        reason=found.choice.reason if found is not None else "",
        words=[dict(word=w.word, kind=w.kind, quote=w.quote) for w in found.words] if found else [],
        candidates=found.choice.found if found is not None else 0,
        offered=plan is not None,
        skip_only=plan is not None and plan.policy != "span",
    )
    return out


def _read(question: str, r: Release) -> Flagged | None:
    if span_evidence_choice.read(question, r).stage != "empty":
        return None
    seen: dict[tuple[str, int], Unread] = {}
    every = lex(question, r)
    guard, qualify = _relaxed(question, every, seen)
    found = span_evidence_choice._read(question, r, guard, qualify)
    if found.stage not in ("candidates", "over", "empty"):
        return None
    # The candidate reader's stage was empty, so every plan listed here comes from a reading
    # with an unread word.
    words = tuple(sorted(seen.values(), key=lambda w: w.at)) if found.stage != "empty" else ()
    return Flagged(found, words)


def _relaxed(question: str, every: list[Tok], seen: dict[tuple[str, int], Unread]) -> tuple[Guard, Qualify]:
    """The guard of a flagged reading: a report of the scan that is no word of the question, or a
    word that cannot be quoted, still stops the reading; every other unread word of meaning is
    recorded in `seen` and lets it through. With it, the check of a reading that would list a
    plan: an unread content word that may qualify what is counted (span_evidence_guard.qualifiers)
    stops the reading unless it stands in a sentence the section quotes for a word of that
    reading, where the model reads it."""
    quoted: set[str] = set()

    def guard(main: list[Tok], items: Items, left_out: list[tuple[Tok, ...]]) -> str:
        quoted.clear()
        found: list[tuple[str, Tok | None]] = []
        used: set[int] = set()
        for text in items.residual:
            kind = span_evidence_guard.meaning(text)
            if kind is None:
                continue
            if kind not in _KINDS:
                return f"{kind}:{text}"
            found.append((kind, _token(text, main, every, used)))
        for part in left_out:
            for t in part:
                if t.kind == WORD and span_evidence_guard.meaning(t.text) in _KINDS:
                    found.append((str(span_evidence_guard.meaning(t.text)), t))
        for t in span_evidence_guard.restrictions(main, items.residual_at, left_out):
            found.append(("restriction", t))
        words: list[Unread] = []
        for kind, t in found:
            got = None if t is None else _unread(question, every, t, kind)
            if got is None:
                return "unquoted:" + (t.text if t is not None else kind)
            words.append(got)
        for w in words:
            seen.setdefault((w.word, w.at), w)
        quoted.update(w.quote for w in words)
        return ""

    def qualify(main: list[Tok], items: Items, left_out: list[tuple[Tok, ...]], r: Release) -> str:
        for t in span_evidence_guard.qualifiers(main, items.residual_at, left_out, r):
            got = _unread(question, every, t, "qualifier")
            if got is None or got.quote not in quoted:
                return f"qualifier:{t.text}"
        return ""

    return guard, qualify


def _token(text: str, main: list[Tok], every: list[Tok], used: set[int]) -> Tok | None:
    """The token of a residual word: the first of the main content with its text not taken yet,
    else the first of the question."""
    low = text.casefold()
    for i, t in enumerate(main):
        if t.kind == WORD and t.text == low and i not in used:
            used.add(i)
            return t
    return next((t for t in every if t.kind == WORD and t.text == low), None)


def _unread(question: str, every: list[Tok], t: Tok, kind: str) -> Unread | None:
    """One unread word with the sentence of the question it stands in, or None where the word is
    not found in the question as written."""
    ordinal = sum(1 for x in every if x.kind == WORD and x.text == t.text and x.start < t.start)
    pattern = r"(?<![\w'-])" + re.escape(t.text) + r"(?![\w'-])"
    spots = [m.start() for m in re.finditer(pattern, question, re.IGNORECASE)]
    if not spots:
        return None
    at = spots[ordinal] if ordinal < len(spots) else spots[0]
    return Unread(t.text, kind, _sentence(question, at), at)


def _sentence(question: str, at: int) -> str:
    """The sentence of the question around one position, as written."""
    ends = [
        m.end()
        for m in re.finditer(r"[.?!;](?=\s|$)", question)
        if not _ABBREVIATION.search(question[: m.end()])
    ]
    start = max((e for e in ends if e <= at), default=0)
    end = min((e for e in ends if e > at), default=len(question))
    return " ".join(question[start:end].split())


def _offer(question: str, r: Release) -> span_path._Plan | None:
    """The flagged list of a question, or the skip alone where it is over the cap or the byte
    limit; None where the candidate path decides the question."""
    found = read(question, r)
    if found is None or found.choice.stage not in ("candidates", "over"):
        return None
    try:
        plan = span_path._plan(question, r)
        if plan.policy in ("span", "guarded") or (plan.policy == "earlier" and plan.inherited):
            return None  # a checked plan or choice is kept
        if plan.base == "hazard" and stage_path._hazard(question, r) != "tie":
            return None  # never read
    except _ERRORS:
        return None
    if found.choice.stage == "candidates":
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
            if len(options) == len(found.choice.options):
                body = _body(question, r, options, found.words)
                return span_path._Plan(plan.base, "span", synth_path.Offer("options", body, None, options))
        except _ERRORS:
            pass
    body = span_path._refusal_body(question, r)
    return span_path._Plan(plan.base, "refused", synth_path.Offer("options", body, None, {}))


def _body(question: str, r: Release, options: dict[str, dict], words: tuple[Unread, ...]) -> dict:
    """The staged choice of the span path with the section of unread words before its options."""
    body = compose_path.base_request(question, r)
    messages = body["messages"]
    details, raw = messages[-1]["content"].rsplit("\n", 1)
    metadata = json.loads(raw)
    if metadata.pop("question") != question:
        raise ValueError("Unexpected request metadata")
    ids = sorted(options)
    lines = [f"{key}: {options[key]['explanation']}" for key in ids]
    parts = [details, compact(metadata), section(words), "Options\n" + "\n".join(lines)]
    messages[0]["content"] = compose_review._TASK
    messages[-1]["content"] = "\n\n".join([*parts, "Business question\n" + question])
    body["response_schema"] = {"oneOf": [_object(["choice"], choice=dict(enum=ids)), synth_path._SKIP]}
    return synth_path._seal(body)  # at most synth_path.MAX_BYTES, or ValueError


def _distinct(words: Iterable[str]) -> list[str]:
    out: list[str] = []
    for w in words:
        if w not in out:
            out.append(w)
    return out
