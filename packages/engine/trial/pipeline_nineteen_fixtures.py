"""The three invented businesses of the fifteenth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (87, 88, 89)
SEEDS = tuple(range(8))

_SQUARES = ("Cornhill", "Haymarket", "Shambles", "Butterwalk")
_SITES = ("Thurso", "Berwick", "Tours")
_FEDERATIONS = ("Pennine", "Solway", "Severn", "Wessex")
_CATCHMENTS = ("Ure", "Swale", "Nidd", "Wharfe", "Aire")

_LETTINGS = EventRelease(
    table="memory.ops.portable_87_stall_lettings",
    revision="market-01",
    scope="approved-squares",
    item="stall letting",
    entity="market trader",
    fields=(
        "letting_id",
        "trader_id",
        "letting_day",
        "letting_code",
        "pitch_count",
        "pitch_fee_cents",
        "warden_note",
        "market_square",
        "held_letting",
    ),
    states=(("Requested", "Q"), ("Let", "L"), ("Vacated", "V"), ("Disputed", "D"), ("Forfeit", "F")),
    areas=_SQUARES,
    permitted_areas=_SQUARES,
    flag="held letting",
    definition="marker",
)

_RACES = bind(
    EventRelease(
        table="memory.ops.portable_88_pigeon_races",
        revision="pigeons-01",
        scope="approved-sites",
        item="pigeon race",
        entity="racing loft",
        fields=(
            "race_id",
            "loft_id",
            "race_day",
            "race_code",
            "bird_count",
            "pool_cents",
            "convoyer_note",
            "release_site",
            "unverified_race",
        ),
        states=(
            ("Basketed", "B"),
            ("Liberated", "I"),
            ("Clocked", "K"),
            ("Strayed", "S"),
            ("Scratched", "X"),
        ),
        areas=_SITES,
        permitted_areas=_SITES,
        flag="unverified race",
        definition="blank",
    ),
    "portable_88_racing_lofts",
    ("loft_id", "loft_day", "subscription_cents", "federation"),
    _FEDERATIONS,
    "lofts-01",
)

_READINGS = EventRelease(
    table="memory.ops.portable_89_gauge_readings",
    revision="hydrology-01",
    scope="approved-catchments",
    item="gauge reading",
    entity="river gauge",
    fields=(
        "reading_id",
        "gauge_id",
        "reading_day",
        "reading_code",
        "spot_count",
        "telemetry_cents",
        "hydrologist_note",
        "catchment",
        "held_reading",
    ),
    states=(("Logged", "G"), ("Flagged", "F"), ("Verified", "V"), ("Revised", "R"), ("Voided", "O")),
    areas=_CATCHMENTS,
    permitted_areas=_CATCHMENTS,
    flag="held reading",
    definition="line",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {87: _LETTINGS, 88: _RACES, 89: _READINGS}[d]
