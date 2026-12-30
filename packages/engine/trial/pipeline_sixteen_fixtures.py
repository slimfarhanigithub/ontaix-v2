"""The three invented businesses of the twelfth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (78, 79, 80)
SEEDS = tuple(range(8))

_STOPS = ("Tanner", "Weaver", "Cooper", "Fletcher")
_SHEDS = ("Hilltop", "Lowfold", "Sheepwash")
_VALLEYS = ("Allendale", "Bowmont", "Coquet", "Derwent")
_BRANCHES = ("Northgate", "Southgate", "Eastgate", "Westgate", "Riverside")

_DEPARTURES = EventRelease(
    table="memory.ops.portable_78_tram_departures",
    revision="trams-01",
    scope="approved-stops",
    item="tram departure",
    entity="tramcar",
    fields=(
        "departure_id",
        "tramcar_id",
        "departure_day",
        "departure_code",
        "rider_count",
        "ticket_cents",
        "motorman_note",
        "tram_stop",
        "unlogged_departure",
    ),
    states=(("Boarding", "B"), ("Departed", "D"), ("Rerouted", "R"), ("Terminated", "T"), ("Withdrawn", "W")),
    areas=_STOPS,
    permitted_areas=_STOPS,
    flag="unlogged departure",
    definition="absent",
)

_SHEARINGS = bind(
    EventRelease(
        table="memory.ops.portable_79_sheep_shearings",
        revision="shearing-01",
        scope="approved-sheds",
        item="sheep shearing",
        entity="flock registration",
        fields=(
            "shearing_id",
            "flock_id",
            "shearing_day",
            "shearing_code",
            "fleece_count",
            "wool_cents",
            "shearer_note",
            "shed",
            "unchecked_fleece",
        ),
        states=(("Penned", "P"), ("Shorn", "S"), ("Graded", "G"), ("Rejected", "R"), ("Baled", "B")),
        areas=_SHEDS,
        permitted_areas=_SHEDS,
        flag="unchecked fleece",
        definition="blank",
    ),
    "portable_79_flock_registrations",
    ("flock_id", "flock_day", "grazing_cents", "valley"),
    _VALLEYS,
    "flocks-01",
)

_LOANS = EventRelease(
    table="memory.ops.portable_80_library_loans",
    revision="library-01",
    scope="approved-branches",
    item="library loan",
    entity="reader card",
    fields=(
        "loan_id",
        "card_id",
        "loan_day",
        "loan_code",
        "volume_count",
        "fine_cents",
        "librarian_note",
        "library_branch",
        "held_loan",
    ),
    states=(("Issued", "I"), ("Renewed", "N"), ("Returned", "R"), ("Overdue", "O"), ("Lost", "L")),
    areas=_BRANCHES,
    permitted_areas=_BRANCHES,
    flag="held loan",
    definition="marker",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {78: _DEPARTURES, 79: _SHEARINGS, 80: _LOANS}[d]
