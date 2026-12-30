"""The name of a missing fact in the fifth comparison: one rule for all five configurations.

A configuration gives the names of a refusal. Each name is read with underscores as spaces. It is
then read two ways with the functions of the native route, the same for every configuration and
with no model and no data: as the business fact it names (`span_draft_name.fact`) and as the
words of the question it stands for (`span_draft_name.phrase`). A reading that finds nothing gives
the name as written. A refusal is credited when, for every name it gives, at least one of its two
readings is a registered name, by the exact matcher of the first study.
"""

from __future__ import annotations

from ontaix_engine.analytics.scoped_draft import Release
from trial import span_draft_name
from trial.end_score import correct_gap
from trial.end_to_end import require


def given(missing: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """The names of a refusal as a configuration gave them, with underscores read as spaces."""
    return tuple(" ".join(name.replace("_", " ").split()) or name for name in missing)


def readings(missing: tuple[str, ...] | list[str], question: str, release: Release) -> list[list[str]]:
    """The two readings of every name: the fact it names, then the words of the question."""
    return [
        [
            span_draft_name.fact(name, question, release) or name,
            span_draft_name.phrase(name, question, release) or name,
        ]
        for name in missing
    ]


def credited(read: list[list[str]], accepted: list[str]) -> bool:
    """Whether every name has a reading among the registered names."""
    require(all(type(pair) is list and len(pair) == 2 for pair in read))
    return bool(read) and all(any(correct_gap([reading], accepted) for reading in pair) for pair in read)
