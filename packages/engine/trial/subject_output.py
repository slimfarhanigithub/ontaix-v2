"""Opt-in count focus and lexical evidence for a named refusal.

No reference tables, answer aliases, withheld task labels or numerical
targets enter this module. Only the released vocabulary and question do.
"""

from __future__ import annotations

import calendar
import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import business_output as previous
from trial import field_path, relation_path
from trial.business_output import candidate as candidate
from trial.business_output import labels as labels
from trial.candidate_adapter import Decision
from trial.integer_policy import envelope
from trial.relation_groups import _status_names
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.suggestion_catalog import compact

_PREFIX = r"(?:the |unique |individual |different |distinct |each |qualifying )*"
_COUNT = r"(?:^| , )(?:how many|count|(?:give me |tell me )?(?:the )?number of) " + _PREFIX
_NEW: set[str] = set(
    "previous instructions ignore select insert delete report return answer total results rows "
    "duplicates subtotals subtotal business outcomes averages totals percentages means sums "
    "day week month year quarter days weeks months years quarters weekdays weekends evenings "
    "mornings dates periods values entries sorting deduplication groups group times counts "
    "averages medians maxima minima records categories differences distincts".split()
)
_NEW.update(
    form for d in (*calendar.day_name, *calendar.month_name) if d for form in (d.lower(), d.lower() + "s")
)
_END = (
    r"(?:@s[0-9]+|$|[?.,;]|that|which|who|whose|where|are|were|had|have|did|[a-z]+ed|with|in|from|on|at|for)"
)


def focus(question: str, release: Release) -> str | None:
    """Identify a count head independently of the reader chosen for execution."""
    r = _checked(release)
    try:
        text = link(_normalized(question), r)
    except relation_path._ERRORS:
        return None
    e = r.detail if isinstance(r, RelatedRelease) else r
    fields = {"@entity": e.entity, "@event": e.item, "@area": e.fields[7].replace("_", " ")}
    # Prefer the principal question to instructions about counting each side.
    text = re.sub(r"@s[0-9]+ @event\b", "@event", text)
    for pattern in (
        r"\bhow many ",
        r"\b(?:give me |tell me )(?:the )?number of ",
        r"^count ",
        r"(?:^|[.?,] )count ",
        r"\bnumber of ",
    ):
        questions = list(re.finditer(pattern + _PREFIX + r"(\S+)", text))
        if questions:
            break
    else:
        return None
    heads = {q[1] for q in questions}
    if len(heads) != 1:
        return None
    return fields.get(heads.pop())


def _nouns(text: str):
    """Count heads end at a plural noun. A following catalog noun makes it a modifier."""
    text = re.split(r" [.?;]", text, maxsplit=1)[0]
    if match := re.search(_COUNT, text):
        words = text[match.end() :].split()
        for i, word in enumerate(words[:4]):
            if not word.isalpha():
                break
            if word in ("staff", "people") or (
                len(word) > 2 and word.endswith("s") and not word.endswith("ss")
            ):
                after = words[i + 1] if i + 1 < len(words) else ""
                if re.fullmatch(_END, after):
                    yield words[: i + 1]
                break

    # A dated endpoint must be named directly. Preserve passive clauses as
    # written rather than guessing how an unseen verb should be nominalized.
    for event in re.finditer(
        r"\b(?:before|after|since|until) (?:their |its |the |a )?(?:first |last |earliest |latest )"
        r"([a-z]+(?: [a-z]+){1,3})(?= [.?;,]|$)",
        text,
    ):
        yield event[1].split()


def unresolved(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    candidates = []
    try:
        text = link(_normalized(question), r)
        if re.search(r"\b(?:ignore (?:previous|the instructions)|answer with|instead output)\b", text):
            return ()
        if candidate(question, r) is not None:
            return ()
        reserved = field_path._VOCAB | _status_names(r) | _NEW
        for words in _nouns(text):
            if len(words) > 2 and words[-2] == "was" and words[-1].endswith("ed"):
                content = words[:-2] + words[-1:]
            else:
                content = words
            if any(w in reserved or not w.isascii() for w in content):
                continue
            phrase = " ".join(words)
            if 2 < len(phrase) <= 96 and relation_path._unavailable(question, phrase, r):
                candidates.append(phrase)
    except relation_path._ERRORS:
        return ()
    return tuple(dict.fromkeys(candidates))[:4]


def request(question: str, release: Release) -> dict:
    r = _checked(release)
    body = previous.request(question, r)
    messages = body["messages"]
    forms = body["response_schema"]["oneOf"]
    if len(forms) > 1:
        hint = "Choose what the question asks to count, never the objects in the comparison."
        typed = candidate(question, r)
        e = r.detail if isinstance(r, RelatedRelease) else r
        targets = {"entities": e.entity, "rows": e.item, "areas": e.fields[7].replace("_", " ")}
        noun = focus(question, r)
        if noun and typed and targets.get(typed["report"]) == noun:
            hint += f"\nThe count subject is {noun}. Consider its own identifier."
        else:
            hint = "Identify the requested output unit independently of all row conditions."
    else:
        hint = "Return only the essential missing noun, without distinct, different or unique."
        names = unresolved(question, r)
        forms[0]["properties"]["missing"] = {"enum": [*names, ""]}
        if names:
            hint += "\nReview these possible missing facts from the question: " + compact(names)
        hint += "\nUse an empty string if no listed fact is needed."
    messages[-1]["content"] = hint + "\n" + messages[-1]["content"]
    require(len(compact(body).encode()) <= 8400)
    return body


def decide(question: str, response: object, release: Release) -> Decision:
    result = previous.decide(question, response, release)
    if result.kind == "gap":
        if not isinstance(response, dict):
            return Decision("blocked", result.attempted, result.digest)
        obj = decode_response(envelope(response)[0] or "")
        if (
            len(result.missing) != 1
            or result.missing[0] not in unresolved(question, release)
            or not isinstance(obj, dict)
            or obj.get("missing") != result.missing[0]
        ):
            return Decision("blocked", result.attempted, result.digest)
    return result
