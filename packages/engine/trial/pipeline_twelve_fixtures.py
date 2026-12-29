"""The three invented businesses of the eighth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (66, 67, 68)
SEEDS = tuple(range(8))

_CELLARS = ("Hopfield", "Maltby", "Barrow", "Kilnsey")
_WALLS = ("Crag", "Ledge", "Summit")
_WARDS = ("Elmfield", "Fernside", "Glenrock", "Holloway")
_ZONES = ("Highmoor", "Lowfell", "Ridgeway", "Saltgate", "Wolds")

_CASKS = EventRelease(
    table="memory.ops.portable_66_cask_fills",
    revision="brewery-01",
    scope="approved-cellars",
    item="cask fill",
    entity="cask",
    fields=(
        "fill_id",
        "cask_id",
        "fill_day",
        "cellar_code",
        "litre_count",
        "duty_cents",
        "cellar_note",
        "cellar",
        "flagged_fill",
    ),
    states=(("Filled", "F"), ("Conditioned", "C"), ("Racked", "K"), ("Spoiled", "S"), ("Shipped", "P")),
    areas=_CELLARS,
    permitted_areas=_CELLARS,
    flag="flagged fill",
    definition="line",
)

_CLIMBS = bind(
    EventRelease(
        table="memory.ops.portable_67_climb_sessions",
        revision="climbing-01",
        scope="approved-walls",
        item="climb session",
        entity="membership",
        fields=(
            "climb_id",
            "member_id",
            "climb_day",
            "route_code",
            "route_count",
            "climb_cents",
            "belayer_note",
            "wall",
            "unsigned",
        ),
        states=(("Bouldered", "B"), ("Lead", "L"), ("Top-roped", "T"), ("Fell", "F"), ("Abandoned", "A")),
        areas=_WALLS,
        permitted_areas=_WALLS,
        flag="unsigned climb",
        definition="absent",
    ),
    "portable_67_memberships",
    ("member_id", "join_day", "fee_paid_cents", "home_ward"),
    _WARDS,
    "memberships-01",
)

_GRITTING = EventRelease(
    table="memory.ops.portable_68_gritting_runs",
    revision="gritting-01",
    scope="approved-zones",
    item="gritting run",
    entity="gritter",
    fields=(
        "run_id",
        "gritter_id",
        "run_day",
        "grit_code",
        "tonne_count",
        "grit_cents",
        "route_log",
        "zone_name",
        "held_run",
    ),
    states=(("Spread", "S"), ("Pretreated", "P"), ("Ploughed", "W"), ("Aborted", "X"), ("Standby", "Y")),
    areas=_ZONES,
    permitted_areas=_ZONES,
    flag="held run",
    definition="marker",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {66: _CASKS, 67: _CLIMBS, 68: _GRITTING}[d]
