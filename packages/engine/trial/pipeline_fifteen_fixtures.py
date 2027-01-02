"""The three invented businesses of the eleventh multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (75, 76, 77)
SEEDS = tuple(range(8))

_LOCKS = ("Anchor", "Beacon", "Capstan", "Davit")
_KILNS = ("Ember", "Flint", "Slate")
_DISTRICTS = ("Alderton", "Beckford", "Calloway", "Dunsfold")
_REACHES = ("Millrace", "Weirside", "Fordham", "Brookend", "Holloway")

_PASSAGES = EventRelease(
    table="memory.ops.portable_75_lock_passages",
    revision="canal-01",
    scope="approved-locks",
    item="lock passage",
    entity="narrowboat",
    fields=(
        "passage_id",
        "narrowboat_id",
        "passage_day",
        "passage_code",
        "boater_count",
        "toll_cents",
        "lockkeeper_note",
        "canal_lock",
        "held_passage",
    ),
    states=(("Waiting", "W"), ("Entered", "E"), ("Cleared", "C"), ("Stranded", "S"), ("Turned back", "T")),
    areas=_LOCKS,
    permitted_areas=_LOCKS,
    flag="held passage",
    definition="marker",
)

_FIRINGS = bind(
    EventRelease(
        table="memory.ops.portable_76_kiln_firings",
        revision="pottery-01",
        scope="approved-kilns",
        item="kiln firing",
        entity="studio lease",
        fields=(
            "firing_id",
            "studio_id",
            "firing_day",
            "firing_code",
            "piece_count",
            "glaze_cents",
            "potter_note",
            "kiln",
            "held_firing",
        ),
        states=(("Loaded", "L"), ("Fired", "F"), ("Cracked", "K"), ("Glazed", "G"), ("Unloaded", "U")),
        areas=_KILNS,
        permitted_areas=_KILNS,
        flag="held firing",
        definition="line",
    ),
    "portable_76_studio_leases",
    ("studio_id", "lease_day", "lease_cents", "district"),
    _DISTRICTS,
    "leases-01",
)

_SURVEYS = EventRelease(
    table="memory.ops.portable_77_bridge_surveys",
    revision="bridges-01",
    scope="approved-reaches",
    item="bridge survey",
    entity="footbridge",
    fields=(
        "survey_id",
        "bridge_id",
        "survey_day",
        "survey_code",
        "bolt_count",
        "survey_cents",
        "inspector_note",
        "river_reach",
        "unsigned_survey",
    ),
    states=(("Planned", "P"), ("Surveyed", "S"), ("Patched", "H"), ("Closed", "C"), ("Waived", "V")),
    areas=_REACHES,
    permitted_areas=_REACHES,
    flag="unsigned survey",
    definition="blank",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {75: _PASSAGES, 76: _FIRINGS, 77: _SURVEYS}[d]
