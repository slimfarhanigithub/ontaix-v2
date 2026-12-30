"""The three invented businesses of the ninth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (69, 70, 71)
SEEDS = tuple(range(8))

_SITES = ("Cirrus", "Nimbus", "Stratus", "Cumulus")
_FIELDS = ("Upper", "Lower", "Spring")
_PARISHES = ("Ashcombe", "Burleigh", "Copthorne", "Dunstan")
_ROOMS = ("Vellum", "Folio", "Quarto", "Octavo", "Parchment")

_BALLOONS = EventRelease(
    table="memory.ops.portable_69_balloon_flights",
    revision="balloons-01",
    scope="approved-sites",
    item="balloon flight",
    entity="balloon",
    fields=(
        "flight_id",
        "balloon_id",
        "flight_day",
        "flight_code",
        "passenger_count",
        "gas_cents",
        "pilot_note",
        "launch_site",
        "unreported",
    ),
    states=(("Launched", "L"), ("Tethered", "T"), ("Grounded", "G"), ("Diverted", "V"), ("Landed hard", "H")),
    areas=_SITES,
    permitted_areas=_SITES,
    flag="unreported flight",
    definition="blank",
)

_ALLOTMENTS = bind(
    EventRelease(
        table="memory.ops.portable_70_plot_harvests",
        revision="allotments-01",
        scope="approved-fields",
        item="plot harvest",
        entity="plot tenancy",
        fields=(
            "harvest_id",
            "tenancy_id",
            "harvest_day",
            "crop_code",
            "kilo_count",
            "produce_cents",
            "gardener_note",
            "plot_field",
            "held_harvest",
        ),
        states=(("Sown", "S"), ("Weeded", "W"), ("Picked", "K"), ("Blighted", "B"), ("Composted", "C")),
        areas=_FIELDS,
        permitted_areas=_FIELDS,
        flag="held harvest",
        definition="line",
    ),
    "portable_70_plot_tenancies",
    ("tenancy_id", "tenancy_day", "rent_cents", "parish"),
    _PARISHES,
    "tenancies-01",
)

_SCANS = EventRelease(
    table="memory.ops.portable_71_document_scans",
    revision="archive-01",
    scope="approved-rooms",
    item="document scan",
    entity="archive box",
    fields=(
        "scan_id",
        "box_id",
        "scan_day",
        "scan_code",
        "page_count",
        "scan_cents",
        "archivist_note",
        "reading_room",
        "held_scan",
    ),
    states=(("Queued", "Q"), ("Scanned", "N"), ("Rescanned", "R"), ("Damaged", "D"), ("Indexed", "I")),
    areas=_ROOMS,
    permitted_areas=_ROOMS,
    flag="held scan",
    definition="marker",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {69: _BALLOONS, 70: _ALLOTMENTS, 71: _SCANS}[d]
