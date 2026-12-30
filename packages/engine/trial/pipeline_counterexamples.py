"""Hand-built raw histories for the frozen pipeline questions."""

from datetime import date, timedelta

from ontaix_engine.analytics.related import RelatedRelease
from trial.portable_fixtures import binding
from trial.typed_reference import is_flag


def _day(offset: int) -> str:
    # Days 2 and 3 straddle the end of February in a leap year.
    return (date(2024, 2, 27) + timedelta(days=offset)).isoformat()


# Detail columns omit the generated row ID and verified flag. Days are offsets.
_TREATMENTS = (
    # Two holds, a same-day fix and a later fix surround a split net posting.
    (101, 2, "T", 87, 510, "review\nHOLD\nrepeat", "Lichen"),
    (101, 2, "T", 87, 510, "review\nHOLD\nrepeat", "Lichen"),
    (101, 3, "R", 50, 200, None, "Lichen"),
    (101, 3, "R", 50, 200, None, "Lichen"),
    (101, 2, "X", 73, 300, None, "Amber"),
    (101, 3, "X", 51, 311, None, "Madder"),
    (101, 3, "X", -6, -45, None, "Flax"),
    (101, 3, "X", 24, 126, None, "Flax"),
    (101, 4, "T", 4, 80, "HOLD", "Lichen"),
    (101, 5, "R", 3, 70, None, "Lichen"),
    (101, 6, "X", 99, 395, None, "Amber"),
    # Lichen leads in rows but ties Amber in days. Both rinses miss the rule.
    (102, 0, "S", 70, 220, "HOLD ", "Lichen"),
    (102, 0, "B", 5, 65, None, "Lichen"),
    (102, 0, "T", 25, 115, None, "Lichen"),
    (102, 1, "R", 1, 13, None, "Amber"),
    (102, 1, "X", 24, 120, None, "Amber"),
    (102, 2, "R", 12, 31, None, "Lichen"),
    (102, 2, "X", 25, 125, "HOLD\r\n", "Amber"),
    # The first eligible day is entirely negative.
    (103, 0, "B", 11, 94, "HOLD", "Madder"),
    (103, 1, "T", 30, 115, None, "Amber"),
    (103, 2, "R", 40, 211, None, "Amber"),
    (103, 2, "T", 50, 230, None, "Amber"),
    (103, 3, "R", 80, 305, None, "Amber"),
    (103, 2, "X", -27, -101, None, "Flax"),
    (103, 4, "X", 50, 255, None, "Madder"),
    # One active house, with no visible fix after the hold.
    (104, 2, "X", 49, 225, "HOLD", "Lichen"),
    (104, 3, "R", 100, 435, None, "Lichen"),
    (104, 4, "X", 550, 1700, None, "Woad"),
    (105, 0, "T", 30, 125, None, "Lichen"),
    (105, 0, "R", 30, 130, None, "Lichen"),
    (105, 0, "X", 0, 0, "HOLD", "Flax"),
    (105, 0, "T", 70, 320, None, "Woad"),
    (105, 1, "R", 70, 390, None, "Woad"),
    # Two matching houses on one batch, with three houses tied on days.
    (106, 0, "T", 77, 302, None, "Madder"),
    (106, 1, "R", 23, 100, None, "Madder"),
    (106, 2, "T", 29, 122, None, "Flax"),
    (106, 3, "R", 18, 91, None, "Flax"),
    (106, 2, "B", 11, 62, None, "Lichen"),
    (106, 3, "X", 27, 119, None, "Lichen"),
    (106, 5, "X", 22, 107, None, "Amber"),
)

_ORDERS = (
    (201, 0, 1700, "Iron Valley"),
    (202, 0, 1100, "Iron Valley"),
    (203, 0, 1300, "Basin"),
    (204, 0, 1400, "Orchard"),
    (207, 0, 2750, "Iron Valley"),
    (208, 1, 3250, "Basin"),
    (209, 2, 2250, "Orchard"),
    (210, 3, 3150, "Heath"),
    (211, 0, 1800, "Heath"),
    (212, 0, 3900, "Heath"),
    (213, 1, 2000, "Orchard"),
    (214, 0, 6200, "Foothills"),
    (215, 3, 1200, "Iron Valley"),
)

_OPERATIONS = (
    (202, 7, "C", -1, 2000, None, "Gasket"),
    # Pulley leads on starts by row count. The first valid completion is on day seven.
    (207, 0, "A", -1, 0, None, "Spindle"),
    (207, 1, "A", 0, -1, " ", "Spindle"),
    (207, 0, "A", 2, 90, "ok", "Pulley"),
    (207, 0, "A", 2, 90, "ok", "Pulley"),
    (207, 0, "A", 2, 90, "ok", "Pulley"),
    (207, -1, "C", -1, -30, None, "Pulley"),
    (207, 7, "C", 0, 0, "", "Spindle"),
    (207, 8, "C", 1, -8, None, "Piston"),
    # A tie in started days and an initial six-day wait.
    (208, 1, "A", -10, 100, None, "Piston"),
    (208, 1, "A", -10, 100, None, "Piston"),
    (208, 2, "A", -5, -50, "\t", "Spindle"),
    (208, 7, "C", 0, 0, None, "Pulley"),
    (208, 10, "C", 10, 10, None, "Pulley"),
    (209, 11, "C", 7, 110, None, "Pulley"),
    (209, 11, "C", 7, 110, None, "Pulley"),
    (209, 1, "C", 1, 40, None, "Piston"),
    # Same-day completion, then a late repeat at the leading workshop.
    (210, 3, "A", -2, 10, "log", "Pulley"),
    (210, 3, "C", 2, 30, None, "Pulley"),
    (210, 12, "C", 2, 30, None, "Pulley"),
    # A completion before the request still counts for workshop comparisons.
    (211, 0, "A", 1, -9, None, "Spindle"),
    (211, -1, "C", 1, 9, None, "Piston"),
    (212, 1, "A", 3, 99, None, "Piston"),
    (212, 2, "A", 9, 165, None, "Piston"),
    (212, 2, "A", 1, 44, None, "Pulley"),
    (212, 10, "C", 14, 400, None, "Piston"),
    # Independent child and parent restrictions each hide a late completion.
    (213, 1, "A", 21, 390, None, "Pulley"),
    (213, 9, "C", 31, -750, None, "Gasket"),
    (214, 0, "A", 10, 210, None, "Piston"),
    (214, 7, "C", 45, -810, None, "Spindle"),
    (215, 4, "A", 4, 210, None, "Piston"),
    (215, 12, "C", 8, 320, None, "Pulley"),
    (215, 12, "C", 6, 290, None, "Spindle"),
)

_CHECKS = (
    # Three stations share a diagnosis set despite differences in multiplicity.
    (301, 0, "D", 1, 700, "HOLD", "Dune"),
    (301, 1, "D", 1, -100, "HOLD", "Dune"),
    (301, 2, "W", 2, 100, "HOLD ", "Dune"),
    (301, 3, "W", 3, 200, None, "Dune"),
    (302, 1, "D", 4, 501, "HOLD", "Dune"),
    (302, 2, "W", 2, 399, None, "Dune"),
    (302, 3, "W", 2, 0, None, "Dune"),
    (302, 3, "W", 2, 0, None, "Dune"),
    (303, 1, "D", 1, 850, "hold", "Dune"),
    (303, 4, "W", 1, 49, None, "Dune"),
    # Tied leaders at zero. Consecutive leaks can span networks.
    (301, 0, "D", 2, 600, "HOLD\n", "Marsh"),
    (301, 1, "D", 4, -700, None, "Marsh"),
    (301, 4, "W", 5, 0, None, "Marsh"),
    (303, 6, "W", 2, -501, "HOLD", "Marsh"),
    (303, 2, "D", 1, 501, "HOLD", "Marsh"),
    (307, 2, "D", 7, 0, None, "Marsh"),
    (307, 3, "V", 2, 0, None, "Marsh"),
    # Both net adjustments are negative.
    (302, 0, "D", 4, -250, None, "Ridge"),
    (302, 4, "W", 2, 200, None, "Ridge"),
    (308, 1, "D", 3, -100, None, "Ridge"),
    (308, 2, "D", 3, -1, None, "Ridge"),
    (308, 3, "E", 2, 20, None, "Ridge"),
    (308, 5, "W", 5, 30, None, "Ridge"),
    (304, 0, "E", 1, 500, "HOLD", "Prairie"),
    (304, 1, "V", 2, 900, " HOLD", "Prairie"),
    (305, 0, "E", 3, 1400, "HOLDER", "Prairie"),
    (305, 1, "V", 4, 0, None, "Prairie"),
    (305, 1, "V", 4, 0, None, "Prairie"),
    (306, 7, "W", 1, 700, "HOLD\r\n", "Prairie"),
    (306, 8, "L", 3, 699, None, "Prairie"),
    (308, 0, "E", 2, 699, "HOLD", "Estuary"),
    (308, 1, "D", 3, 600, "check\nHOLD\nrepeat", "Estuary"),
    (308, 3, "D", 2, 0, None, "Estuary"),
    (307, 1, "D", 6, 1298, "HOLD\t", "Estuary"),
    # These would change a diagnosis set, bridge a leak gap and add a drift.
    (301, 0, "L", 1, 7300, "HOLD", "Mesa"),
    (303, 5, "W", 1, 0, None, "Mesa"),
    (309, 1, "D", 1, 9100, "HOLD", "Mesa"),
)


def population(d: int) -> tuple[list[tuple], list[tuple]]:
    """Return fresh raw tables, including the rows outside the release scope."""
    source = binding(d)
    event = source.detail if isinstance(source, RelatedRelease) else source
    parents = [(key, _day(day), cents, region) for key, day, cents, region in _ORDERS] if d == 52 else []
    rows = {51: _TREATMENTS, 52: _OPERATIONS, 53: _CHECKS}[d]
    details = [
        (i, key, _day(day), code, units, cents, note, area, is_flag(note, event.definition))
        for i, (key, day, code, units, cents, note, area) in enumerate(rows, start=1000 * d)
    ]
    return parents, details
