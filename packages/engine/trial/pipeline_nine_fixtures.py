"""The three invented businesses of the fifth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (57, 58, 59)
SEEDS = tuple(range(8))

_LAUNDRIES = ("Alder", "Briar", "Cobble", "Dunmore")
_DEPOTS = ("Larch", "Moss", "Quarry")
_AREAS = ("Eastgate", "Millbrook", "Southfield", "Westcliff")
_ATELIERS = ("Linnet", "Wren", "Plover", "Siskin", "Finch")

_LAUNDRY = EventRelease(
    table="memory.ops.portable_57_laundry_loads",
    revision="laundry-01",
    scope="approved-laundries",
    item="laundry load",
    entity="washer",
    fields=(
        "load_id",
        "washer_id",
        "wash_day",
        "cycle_code",
        "item_count",
        "laundry_cents",
        "operator_note",
        "laundry",
        "unremarked",
    ),
    states=(("Soaked", "S"), ("Washed", "W"), ("Pressed", "P"), ("Rewashed", "R"), ("Damaged", "D")),
    areas=_LAUNDRIES,
    permitted_areas=_LAUNDRIES,
    flag="unremarked load",
    definition="blank",
)

_REMOVALS = bind(
    EventRelease(
        table="memory.ops.portable_58_removal_trips",
        revision="removals-01",
        scope="approved-depots",
        item="removal trip",
        entity="removal job",
        fields=(
            "trip_id",
            "job_id",
            "trip_day",
            "trip_code",
            "box_count",
            "trip_cents",
            "driver_note",
            "depot",
            "held_trip",
        ),
        states=(("Loaded", "L"), ("In transit", "T"), ("Unloaded", "U"), ("Stored", "G"), ("Returned", "N")),
        areas=_DEPOTS,
        permitted_areas=_DEPOTS,
        flag="held trip",
        definition="line",
    ),
    "portable_58_removal_jobs",
    ("job_id", "job_day", "quote_cents", "customer_area"),
    _AREAS,
    "jobs-01",
)

_TAILORING = EventRelease(
    table="memory.ops.portable_59_alterations",
    revision="tailoring-01",
    scope="approved-ateliers",
    item="alteration",
    entity="garment",
    fields=(
        "alteration_id",
        "garment_id",
        "alteration_day",
        "stage_code",
        "seam_count",
        "fee_cents",
        "tailor_note",
        "atelier",
        "unnoted",
    ),
    states=(("Measured", "M"), ("Cut", "C"), ("Sewn", "W"), ("Fitted", "F"), ("Rejected", "J")),
    areas=_ATELIERS,
    permitted_areas=_ATELIERS,
    flag="unnoted alteration",
    definition="absent",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {57: _LAUNDRY, 58: _REMOVALS, 59: _TAILORING}[d]
