"""The three invented businesses of the tenth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (72, 73, 74)
SEEDS = tuple(range(8))

_BENCHES = ("Beryl", "Cobalt", "Garnet", "Jasper")
_HALLS = ("Grange", "Pavilion", "Lyceum")
_TOWNS = ("Abbotsford", "Bramley", "Chesham", "Dorrington")
_STREETS = ("Arden", "Belmont", "Cranford", "Dalton", "Eskdale")

_SAMPLES = EventRelease(
    table="memory.ops.portable_72_sample_tests",
    revision="laboratory-01",
    scope="approved-benches",
    item="sample test",
    entity="sample",
    fields=(
        "test_id",
        "sample_id",
        "test_day",
        "result_code",
        "aliquot_count",
        "assay_cents",
        "analyst_note",
        "bench",
        "unattested",
    ),
    states=(("Pending", "P"), ("Passed", "S"), ("Failed", "F"), ("Retested", "R"), ("Voided", "V")),
    areas=_BENCHES,
    permitted_areas=_BENCHES,
    flag="unattested result",
    definition="absent",
)

_PARCELS = bind(
    EventRelease(
        table="memory.ops.portable_73_food_parcels",
        revision="foodbank-01",
        scope="approved-halls",
        item="food parcel",
        entity="donor pledge",
        fields=(
            "parcel_id",
            "pledge_id",
            "parcel_day",
            "parcel_code",
            "tin_count",
            "parcel_cents",
            "packer_note",
            "hall",
            "unlabelled",
        ),
        states=(("Packed", "K"), ("Collected", "C"), ("Delivered", "D"), ("Returned", "R"), ("Spoilt", "X")),
        areas=_HALLS,
        permitted_areas=_HALLS,
        flag="unlabelled parcel",
        definition="blank",
    ),
    "portable_73_donor_pledges",
    ("pledge_id", "pledge_day", "pledged_cents", "donor_town"),
    _TOWNS,
    "pledges-01",
)

_LAMPS = EventRelease(
    table="memory.ops.portable_74_lamp_repairs",
    revision="lighting-01",
    scope="approved-streets",
    item="lamp repair",
    entity="street lamp",
    fields=(
        "repair_id",
        "lamp_id",
        "repair_day",
        "fault_code",
        "bulb_count",
        "repair_cents",
        "engineer_note",
        "street_zone",
        "held_repair",
    ),
    states=(("Reported", "E"), ("Inspected", "I"), ("Replaced", "P"), ("Rewired", "W"), ("Deferred", "D")),
    areas=_STREETS,
    permitted_areas=_STREETS,
    flag="held repair",
    definition="line",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {72: _SAMPLES, 73: _PARCELS, 74: _LAMPS}[d]
