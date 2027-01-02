"""The three invented businesses of the thirteenth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (81, 82, 83)
SEEDS = tuple(range(8))

_TOWERS = ("Ashby", "Blyth", "Crowle", "Dunham")
_VAULTS = ("Quince", "Tamarisk", "Sorrel")
_BIOMES = ("Upland", "Coastal", "Wetland", "Heathland")
_POOLS = ("Lido", "Plunge", "Shallows", "Deepend", "Splash")

_PEALS = EventRelease(
    table="memory.ops.portable_81_bell_peals",
    revision="belfry-01",
    scope="approved-towers",
    item="bell peal",
    entity="band of ringers",
    fields=(
        "peal_id",
        "band_id",
        "peal_day",
        "peal_code",
        "change_count",
        "peal_fee_cents",
        "conductor_note",
        "bell_tower",
        "held_peal",
    ),
    states=(("Called", "C"), ("Rung", "R"), ("Broken", "B"), ("Abandoned", "A"), ("Recorded", "E")),
    areas=_TOWERS,
    permitted_areas=_TOWERS,
    flag="held peal",
    definition="line",
)

_ACCESSIONS = bind(
    EventRelease(
        table="memory.ops.portable_82_seed_accessions",
        revision="seedbank-01",
        scope="approved-vaults",
        item="seed accession",
        entity="collecting expedition",
        fields=(
            "accession_id",
            "expedition_id",
            "accession_day",
            "accession_code",
            "packet_count",
            "storage_cents",
            "curator_note",
            "seed_vault",
            "held_accession",
        ),
        states=(("Received", "V"), ("Cleaned", "N"), ("Dried", "D"), ("Banked", "K"), ("Discarded", "X")),
        areas=_VAULTS,
        permitted_areas=_VAULTS,
        flag="held accession",
        definition="marker",
    ),
    "portable_82_collecting_expeditions",
    ("expedition_id", "expedition_day", "grant_cents", "biome"),
    _BIOMES,
    "expeditions-01",
)

_LESSONS = EventRelease(
    table="memory.ops.portable_83_swimming_lessons",
    revision="baths-01",
    scope="approved-pools",
    item="swimming lesson",
    entity="swimmer",
    fields=(
        "lesson_id",
        "swimmer_id",
        "lesson_day",
        "lesson_code",
        "lap_count",
        "lesson_cents",
        "instructor_note",
        "pool",
        "unassessed",
    ),
    states=(("Booked", "B"), ("Attended", "A"), ("Missed", "M"), ("Passed", "P"), ("Postponed", "O")),
    areas=_POOLS,
    permitted_areas=_POOLS,
    flag="unassessed lesson",
    definition="absent",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {81: _PEALS, 82: _ACCESSIONS, 83: _LESSONS}[d]
