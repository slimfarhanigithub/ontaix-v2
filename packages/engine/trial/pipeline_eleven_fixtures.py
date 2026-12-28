"""The three invented businesses of the seventh multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (63, 64, 65)
SEEDS = tuple(range(8))

_ARENAS = ("Glacier", "Frost", "Aurora", "Boreal")
_MARINAS = ("Gannet", "Puffin", "Cormorant")
_COUNTIES = ("Avonshire", "Brackley", "Cresswell", "Dunholme")
_STUDIOS = ("Allegro", "Largo", "Presto", "Adagio", "Vivace")

_ICE = EventRelease(
    table="memory.ops.portable_63_ice_sessions",
    revision="rinks-01",
    scope="approved-arenas",
    item="ice session",
    entity="skating club",
    fields=(
        "session_id",
        "club_id",
        "session_day",
        "ice_code",
        "skater_count",
        "ice_cents",
        "coach_note",
        "arena",
        "unbriefed",
    ),
    states=(
        ("Opened", "O"),
        ("Resurfaced", "Z"),
        ("Coached", "H"),
        ("Closed early", "E"),
        ("Cancelled", "N"),
    ),
    areas=_ARENAS,
    permitted_areas=_ARENAS,
    flag="unbriefed session",
    definition="absent",
)

_HARBOUR = bind(
    EventRelease(
        table="memory.ops.portable_64_harbour_calls",
        revision="harbour-01",
        scope="approved-marinas",
        item="harbour call",
        entity="mooring lease",
        fields=(
            "call_id",
            "lease_id",
            "call_day",
            "berth_code",
            "crew_count",
            "dues_cents",
            "harbourmaster_note",
            "marina",
            "held_call",
        ),
        states=(
            ("Arrived", "A"),
            ("Moored", "M"),
            ("Refuelled", "R"),
            ("Departed", "D"),
            ("Overstayed", "O"),
        ),
        areas=_MARINAS,
        permitted_areas=_MARINAS,
        flag="held call",
        definition="marker",
    ),
    "portable_64_mooring_leases",
    ("lease_id", "lease_day", "bond_cents", "owner_county"),
    _COUNTIES,
    "leases-01",
)

_TUNING = EventRelease(
    table="memory.ops.portable_65_piano_tunings",
    revision="tuning-01",
    scope="approved-studios",
    item="piano tuning",
    entity="piano",
    fields=(
        "tuning_id",
        "piano_id",
        "tuning_day",
        "pitch_code",
        "string_count",
        "tuning_cents",
        "tuner_note",
        "studio",
        "unrecorded",
    ),
    states=(("Tuned", "T"), ("Voiced", "V"), ("Repaired", "R"), ("Deferred", "F"), ("Refused", "X")),
    areas=_STUDIOS,
    permitted_areas=_STUDIOS,
    flag="unrecorded tuning",
    definition="blank",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {63: _ICE, 64: _HARBOUR, 65: _TUNING}[d]
