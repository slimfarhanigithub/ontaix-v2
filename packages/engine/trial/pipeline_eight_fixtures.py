"""The three invented businesses of the fourth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (54, 55, 56)
SEEDS = tuple(range(8))

_APIARIES = ("Clover", "Heather", "Linden", "Sage")
_KITCHENS = ("Saffron", "Juniper", "Fennel")
_DISTRICTS = ("North Bank", "Old Town", "Riverside", "Harbour")
_TERMINALS = ("Gull", "Saltmarsh", "Kestrel", "Shingle", "Tern")

_HIVES = EventRelease(
    table="memory.ops.portable_54_hive_inspections",
    revision="apiary-01",
    scope="approved-apiaries",
    item="hive inspection",
    entity="hive",
    fields=(
        "inspection_id",
        "hive_id",
        "inspection_day",
        "finding_code",
        "frame_count",
        "treatment_cents",
        "keeper_note",
        "apiary",
        "silent_visit",
    ),
    states=(("Healthy", "H"), ("Queenless", "Q"), ("Swarming", "S"), ("Diseased", "D"), ("Robbed", "R")),
    areas=_APIARIES,
    permitted_areas=_APIARIES,
    flag="silent visit",
    definition="absent",
)

_CATERING = bind(
    EventRelease(
        table="memory.ops.portable_55_catering_services",
        revision="catering-01",
        scope="approved-kitchens",
        item="catering service",
        entity="booking",
        fields=(
            "service_id",
            "booking_id",
            "service_day",
            "service_code",
            "guest_count",
            "invoice_cents",
            "chef_note",
            "kitchen",
            "chef_hold",
        ),
        states=(("Booked", "K"), ("Prepared", "P"), ("Served", "S"), ("Refunded", "F"), ("Voided", "V")),
        areas=_KITCHENS,
        permitted_areas=_KITCHENS,
        flag="chef hold",
        definition="marker",
    ),
    "portable_55_bookings",
    ("booking_id", "booking_day", "deposit_cents", "client_district"),
    _DISTRICTS,
    "bookings-01",
)

_FERRIES = EventRelease(
    table="memory.ops.portable_56_ferry_crossings",
    revision="ferries-01",
    scope="approved-terminals",
    item="ferry crossing",
    entity="vessel",
    fields=(
        "crossing_id",
        "vessel_id",
        "crossing_day",
        "crossing_code",
        "vehicle_count",
        "fare_cents",
        "deck_note",
        "terminal",
        "manifest_hold",
    ),
    states=(("On time", "T"), ("Delayed", "L"), ("Diverted", "D"), ("Turned back", "B"), ("Cancelled", "X")),
    areas=_TERMINALS,
    permitted_areas=_TERMINALS,
    flag="manifest hold",
    definition="line",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {54: _HIVES, 55: _CATERING, 56: _FERRIES}[d]
