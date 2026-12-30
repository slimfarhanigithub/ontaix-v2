"""The three invented businesses of the fourteenth multistage study, each one release.

They are of the family of the earlier businesses: two releases of one detail table and one of a
parent and a detail table. A detail row holds its identifier, the identifier of its entity, a day,
a status code of five values, a signed quantity, signed cents, a free note that may be absent, a
place and one verified boolean condition defined on the note. A parent row holds its identifier,
its opening day, signed cents and a region. Each business has its own verified condition.
"""

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from trial.related_data import bind

DOMAINS = (84, 85, 86)
SEEDS = tuple(range(8))

_AUDITORIA = ("Odeum", "Regal", "Lyric", "Palace")
_DOMES = ("Kepler", "Halley", "Herschel")
_PROGRAMMES = ("Galactic", "Stellar", "Planetary", "Cosmology")
_HALLS = ("Ruy", "Sicilian", "Caro", "Petrov", "Nimzo")

_SCREENINGS = EventRelease(
    table="memory.ops.portable_84_film_screenings",
    revision="cinema-01",
    scope="approved-auditoria",
    item="film screening",
    entity="film print",
    fields=(
        "screening_id",
        "print_id",
        "screening_day",
        "screening_code",
        "seat_count",
        "takings_cents",
        "projectionist_note",
        "auditorium",
        "unchecked_screening",
    ),
    states=(("Programmed", "P"), ("Shown", "S"), ("Sold out", "O"), ("Pulled", "U"), ("Refunded", "R")),
    areas=_AUDITORIA,
    permitted_areas=_AUDITORIA,
    flag="unchecked screening",
    definition="blank",
)

_OBSERVATIONS = bind(
    EventRelease(
        table="memory.ops.portable_85_telescope_observations",
        revision="observatory-01",
        scope="approved-domes",
        item="telescope observation",
        entity="observing proposal",
        fields=(
            "observation_id",
            "proposal_id",
            "observation_day",
            "observation_code",
            "exposure_count",
            "observing_cents",
            "astronomer_note",
            "dome",
            "held_observation",
        ),
        states=(("Queued", "Q"), ("Exposed", "E"), ("Clouded", "D"), ("Calibrated", "C"), ("Discarded", "J")),
        areas=_DOMES,
        permitted_areas=_DOMES,
        flag="held observation",
        definition="line",
    ),
    "portable_85_observing_proposals",
    ("proposal_id", "proposal_day", "allocation_cents", "programme"),
    _PROGRAMMES,
    "proposals-01",
)

_GAMES = EventRelease(
    table="memory.ops.portable_86_tournament_games",
    revision="chess-01",
    scope="approved-halls",
    item="tournament game",
    entity="chess player",
    fields=(
        "game_id",
        "player_id",
        "game_day",
        "game_code",
        "move_count",
        "prize_cents",
        "arbiter_note",
        "chess_hall",
        "unscored",
    ),
    states=(("Paired", "A"), ("Won", "W"), ("Drawn", "D"), ("Lost", "L"), ("Forfeited", "F")),
    areas=_HALLS,
    permitted_areas=_HALLS,
    flag="unscored game",
    definition="absent",
)


def binding(d: int) -> EventRelease | RelatedRelease:
    """The release of one business, holding only its approved places."""
    if type(d) is not int or d not in DOMAINS:
        raise ValueError("Unknown fixture domain")
    return {84: _SCREENINGS, 85: _OBSERVATIONS, 86: _GAMES}[d]
