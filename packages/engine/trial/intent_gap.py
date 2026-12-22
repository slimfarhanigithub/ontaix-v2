"""Find essential business facts in complete release-linked questions.

Never infer a value from a missing name. Only the original admission path
can authorize a refusal, and the empty choice is always available.
"""

from __future__ import annotations

import re
from datetime import date

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import clause_gaps, field_path, relation_path, subject_output
from trial.portable_admission import eligible
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import _noun

_COUNT = r"how many (?:distinct |different |unique )?"
_SUBJECT = r"(?:[a-z]+ ){0,2}[a-z]+s"
_PLACE = r"@[ar]\d+(?: @area| @region)?"
_EVENT = r"(?:@s\d+ )?(?:@a\d+ )?@event"
_EMPTY = r" and (?:report|return) 0 if (?:there were none|nobody did|none qualified)"
_OPTIONAL = re.compile(
    r"\b(?:regardless|whether|disregard|irrelevant|ignoring|context|optional|even if|"
    r"even those|irrespective|no matter|with or without|not just|especially|"
    r"for example|even ones|even when|such as|or|not|if|else)\b"
)
_DERIVED = subject_output._NEW | field_path._VOCAB | {"amount", "amounts", "numbers", "values"}


def _counted(head: str, tail: str, subjects: tuple[str, ...]) -> str | None:
    """A count may specify empty-set behavior only for the same population."""
    worker = re.fullmatch(
        rf"{_COUNT}({_SUBJECT}) worked on (?:the )?{_EVENT}(?: for (?:@r\d+ )?@entity)?", head
    )
    if worker and worker[1] in subjects:
        (person,) = _noun(worker[1]) - {worker[1]}
        if len(person) >= len(worker[1]):
            return None
        if not tail or re.fullmatch(
            rf"count each {person} once(?: across all qualifying @entity)?(?:{_EMPTY})?", tail
        ):
            return person + " identity"
    attributed = re.fullmatch(
        rf"{_COUNT}@entity (?:in this release )?had (?:an? |at least [1-9]\d{{0,17}} )"
        r"([a-z]+(?: [a-z]+){1,2}) (?:attributed to|due to|caused by) (?:[a-z]+ ){0,3}[a-z]+",
        head,
    )
    if attributed:
        noun = attributed[1].split()[-1]
        forms = "|".join(sorted(_noun(noun)))
        if not tail or re.fullmatch(
            rf"count each @entity once(?: regardless of the number of (?:{forms}))?(?:{_EMPTY})?",
            tail,
        ):
            return attributed[1]
    return None


def _measure(head: str, r: Release) -> str | None:
    quantity = re.fullmatch(
        rf"how many (([a-z]+s) of (?:[a-z]+ ){{0,2}}[a-z]+) did {_PLACE} "
        rf"(?:use|consume|require|produce)(?: in total)? for (?:the )?{_EVENT}(?: in this release)?",
        head,
    )
    if quantity and quantity[2] not in _DERIVED:
        return quantity[1]
    money = re.fullmatch(
        rf"what (?:was|is) the {_PLACE} ((?:approved|planned|projected|estimated|forecast) "
        r"(?:[a-z]+ ){0,3}[a-z]+) in @cents(?: for (?:calendar |fiscal )?year \d{4})?",
        head,
    )
    # A parent release already has an authorized monetary amount.
    # An alternative wording of that field is insufficient evidence.
    if money and not isinstance(r, RelatedRelease) and set(money[1].split()[1:]) - _DERIVED:
        return money[1]
    cost = re.fullmatch(
        r"how much did (?:the )?[a-z]+ (?:actually )?pay in ([a-z]+ and [a-z]+) "
        r", in @cents , to [a-z]+ (?:the )?(?:@s\d+ detected during these )?@event",
        head,
    )
    if cost:
        return cost[1] + " cost"
    return None


def _dependency(question: str, r: Release) -> str | None:
    # Check for commands *after* binding. A released flag can itself be
    # called an instruction. Unlinked occurrences still block the request.
    text = link(_normalized(question), r).removesuffix(" ?").removesuffix(" .")
    head, _, tail = text.partition(" ? ")
    if clause_gaps._UNTRUSTED.search(head) or _OPTIONAL.search(head):
        return None
    subjects = subject_output.unresolved(question, r)
    if tail:
        return _counted(head, tail, subjects)
    membership = re.fullmatch(
        rf"{_COUNT}({_SUBJECT}) (?:were|are) on {_PLACE} ((?:[a-z]+ )?([a-z]+)) "
        r"(?:on \d{1,2} [a-z]+ \d{4}|in \d{4})(?: , including those who recorded no @event that day)?",
        head,
    )
    if membership and membership[1] in subjects and membership[3] not in _DERIVED:
        return membership[2]
    if " including " in head:
        return None
    required = re.fullmatch(
        rf"{_COUNT}(?:@r\d+ )?@entity received ([a-z]+ from an? [a-z]+(?: [a-z]+){{0,2}})"
        r"(?: (?:before|after) the first [a-z]+(?: [a-z]+){1,3})?",
        head,
    )
    if required:
        return required[1]
    if len(subjects) == 1 and not re.search(r"\b(?:led|and|print|write|say)\b", head):
        if re.fullmatch(
            _COUNT + re.escape(subjects[0]) + r" [a-z]+ed [a-z0-9@ ]+ with (?:a |an )?@flag(?: at @a\d+)?",
            head,
        ):
            return subjects[0]
    return _measure(head, r) or _counted(head, tail, subjects)


def names(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    try:
        if type(question) is not str or not 0 < len(question) <= 1500 or not eligible(question, r):
            return ()
        # A missing dependency does not resolve an impossible calendar day.
        months = (
            "january february march april may june july august september october november december".split()
        )
        for day, month, year in re.findall(r"\bon\s+(\d+)\s+([a-z]+)\s+(\d{4})\b", question.casefold()):
            date(int(year), months.index(month) + 1, int(day))
        found = clause_gaps.names(question, r)
    except relation_path._ERRORS:
        return ()
    try:
        name = _dependency(question, r)
        if name and name.endswith(" identity") and "@" not in link(name, r):
            # The older gap check strips only a final s for some plurals.
            # Require the exact released-question span and a round trip
            # through the noun inflector before proposing its singular.
            person = name.removesuffix(" identity")
            for noun in subject_output.unresolved(question, r):
                if (
                    person in _noun(noun)
                    and noun in _noun(person)
                    and relation_path._unavailable(question, noun, r)
                ):
                    return tuple(dict.fromkeys((name, *found)))
        if name and relation_path._unavailable(question, name, r):
            return tuple(dict.fromkeys((name, *found)))
    except relation_path._ERRORS:
        return found
    return found
