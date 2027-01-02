"""Regression checks for the release linker, before rendering or planning."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from trial.portable_fixtures import binding
from trial.semantic_terms import atom, terms


@pytest.mark.parametrize(
    ("domain", "question", "expected"),
    [
        (
            51,
            "How many distinct batches had both a rinse and Bleached treatments at Amber?",
            "how many distinct @entity had both a @s3 and @s1 @event at @a0 ?",
        ),
        (
            51,
            "Across dye houses, sum dye costs in cents for one batch's bleaching runs.",
            "across @area , sum @cents for 1 @entity @s1 runs .",
        ),
        (
            52,
            "Iron Valley work orders and Piston operations with over -1,000 labour minutes",
            "@r0 @entity and @a2 @event with over -1000 @units",
        ),
        (
            53,
            "Weather stations with at least two passing checks after their first power fault",
            "@entity with at least 2 @s0 @event after their first @s3",
        ),
        (53, "How many readings on days of Signal loss?", "how many @units on days of @s1 ?"),
        (52, "Technicians and technician notes", "technicians and @note"),
        (52, "Authorised amount and undocumented operations", "@budget and @flag @event"),
        (51, "batches without a hold instruction", "@entity without a @flag"),
    ],
)
def test_phrase_spans(domain, question, expected):
    assert terms(question, binding(domain)) == expected


def test_names_change_with_the_authorized_release():
    release = binding(51)
    assert isinstance(release, EventRelease)
    renamed = EventRelease.model_validate(
        dict(
            release.model_dump(),
            entity="fabric roll",
            fields=(release.fields[0], "roll_id", *release.fields[2:]),
        )
    )
    assert terms("batches or rolls", renamed) == "batches or @entity"
    assert atom("@s2", renamed) == ["eq", "status", ["state", "T"]]
    assert atom("@a2", renamed) == ["eq", "area", ["place", "Lichen"]]
    assert atom("@r2", binding(52)) == ["eq", "region", ["zone", "Orchard"]]
    for v in ("@s02", "@r0", "@a4", "@r-1", "@s", "@s1 ", "@a1x"):
        with pytest.raises(ValueError):
            atom(v, renamed)


@pytest.mark.parametrize(
    "text", ["@s0", "£40", "7.2", "a/b", "1,45", "{skip}", "5%", "00-00-00", "an\x00item"]
)
def test_unhandled_symbols_are_never_silently_removed(text):
    with pytest.raises(ValueError):
        terms(text, binding(51))
