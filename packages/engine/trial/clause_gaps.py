"""Bind absent conditional facts and roles to evidence in the question."""

from __future__ import annotations

import re

from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import relation_path, subject_output
from trial.relation_terms import link
from trial.role_path import _normalized

_UNTRUSTED = re.compile(
    r"\b(?:ignore|instead|answer (?:with|only)|respond|reply|sql|select|report (?:the |a )?\d+|"
    r"do not count|never count|instructions?|output|return [+-]?\d+)\b",
    re.I,
)
# The participle and the person occur together. Never infer a leadership
# role from an unrelated clause or the causal construction "led to".
_LEADER = re.compile(
    r"^(?:how many|count)(?: distinct| different| unique)? "
    r"([a-z]+(?: [a-z]+){0,2}) led (?:(?:the|a|an|each|both|all) )?(?:@s\d+ )?@event\b"
)
_CONDITION = re.compile(
    r"\b(?:passed|failed) (?:their |its |a |an |the )?"
    r"((?:[a-z]+ ){1,3}(?:test|audit|assessment|review|inspection|certification))$"
)
_COVERAGE = re.compile(
    r"\bcovered by (?:a |an |the |its |their )?(?:[a-z]+['’]s )?"
    r"((?:[a-z]+ ){0,2}(?:warranty|contract|guarantee|policy|agreement|insurance))$",
    re.I,
)


def names(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    if _UNTRUSTED.search(question):
        return ()
    try:
        parts = [s.strip() for s in re.split(r"[.?!;]", question) if s.strip()]
        original = parts[0]
        head = link(_normalized(original), r)
        if not re.search(r"(?:^| , )(?:how many|how much|count|number of|sum|what (?:was|is) the)\b", head):
            return ()
        if re.search(
            r"\b(?:regardless|whether|disregard|irrelevant|ignoring|context|optional|even if|"
            r"even those|including|irrespective|no matter|with or without|not just|especially|"
            r"for example|even ones|even when|such as|not only)\b",
            head,
        ):
            return ()
        for clause in parts[1:]:
            text = link(_normalized(clause), r)
            if _LEADER.match(head) and not text.startswith("count each person "):
                return ()
            if not re.fullmatch(
                r"count each (?:person|@entity|@event)(?: @units)? once"
                r"(?: , even if they did this on several days"
                r"| and exclude @event without a recorded result)?",
                text,
            ):
                return ()
        if re.search(r"\bled\b", head):
            lead = _LEADER.search(head)
            if not lead or " to " in lead[0] or not lead[1].endswith("s"):
                return ()
            noun = lead[1]
            role = "lead " + noun
            if (
                noun in subject_output.unresolved(question, r)
                and relation_path._unavailable(question, noun + " led", r)
                and "@" not in link(role, r)
            ):
                return (role,)
            return ()
        scope = original
        if re.search(r" when (?:they|it) (?:were|was) @s\d+$", head):
            scope = re.split(r" when ", original, flags=re.I)[0]
        if match := _CONDITION.search(head) or _COVERAGE.search(scope):
            phrase = match[1].casefold()
            if " or " in phrase or " and " in phrase or "@" in link(phrase, r):
                return ()
            if relation_path._unavailable(question, phrase, r):
                return (phrase,)
        return subject_output.unresolved(question, r)
    except relation_path._ERRORS:
        return ()
