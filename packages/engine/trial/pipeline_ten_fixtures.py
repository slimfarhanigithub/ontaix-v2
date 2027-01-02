"""The three invented businesses of the sixth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (60, 61, 62)
SEEDS = tuple(range(8))

_BAKERIES = ("Barley", "Spelt", "Millet", "Emmer")
_KENNELS = ("Birch", "Hazel", "Rowan")
_SUBURBS = ("Ashgrove", "Kingsmead", "Redhill", "Thornbury")
_DISTRICTS = ("Tannery", "Chapel", "Market", "Foundry", "Mill")

_BAKES = EventRelease(
    table="memory.ops.portable_60_oven_bakes",
    revision="bakery-01",
    scope="approved-bakeries",
    item="oven bake",
    entity="oven",
    fields=(
        "bake_id",
        "oven_id",
        "bake_day",
        "crust_code",
        "loaf_count",
        "flour_cents",
        "baker_note",
        "bakery",
        "held_bake",
    ),
    states=(("Proofed", "P"), ("Baked", "B"), ("Scorched", "S"), ("Underbaked", "U"), ("Discarded", "D")),
    areas=_BAKERIES,
    permitted_areas=_BAKERIES,
    flag="held bake",
    definition="marker",
)

_KENNEL = bind(
    EventRelease(
        table="memory.ops.portable_61_kennel_visits",
        revision="kennels-01",
        scope="approved-kennels",
        item="kennel visit",
        entity="stay",
        fields=(
            "visit_id",
            "stay_id",
            "visit_day",
            "care_code",
            "walk_minutes",
            "visit_cents",
            "carer_note",
            "kennel",
            "unlogged",
        ),
        states=(("Fed", "F"), ("Walked", "W"), ("Groomed", "G"), ("Treated", "T"), ("Missed", "M")),
        areas=_KENNELS,
        permitted_areas=_KENNELS,
        flag="unlogged visit",
        definition="blank",
    ),
    "portable_61_stays",
    ("stay_id", "stay_day", "prepaid_cents", "owner_suburb"),
    _SUBURBS,
    "stays-01",
)

_ROUNDS = EventRelease(
    table="memory.ops.portable_62_cleaning_rounds",
    revision="cleaning-01",
    scope="approved-districts",
    item="cleaning round",
    entity="building",
    fields=(
        "round_id",
        "building_id",
        "round_day",
        "clean_code",
        "pane_count",
        "round_cents",
        "crew_note",
        "district",
        "flagged_round",
    ),
    states=(("Cleaned", "C"), ("Partial", "P"), ("Skipped", "K"), ("Rained off", "R"), ("Complaint", "Q")),
    areas=_DISTRICTS,
    permitted_areas=_DISTRICTS,
    flag="flagged round",
    definition="line",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {60: _BAKES, 61: _KENNEL, 62: _ROUNDS}[d]
