"""Set V: twelve questions on a smallest value or an average over the listed places or regions, by
the builder of the route, written before any of them was drafted.

The reading of every question was decided from its words before any draft: a smallest value, a
fewest, a lowest or an average over places or regions is taken over those that have a qualifying
row, unless the question asks for those with none ("a house with none counts as 0", "including any
that cancelled nothing"), names them one by one ("Dune or Marsh") or names the whole list by its
size ("the four dye houses", "all three workshops"); then one with none takes part as 0. `ALL`
holds the questions of the second kind; the other six take only places or regions with a row.
"""

from __future__ import annotations

from tests.test_span_evidence_breadth import Case

_T = "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax'))"
_O = (
    "(SELECT o.*, w.service_region, w.authorised_cents, w.request_day FROM "
    "portable_52_maintenance_operations o JOIN portable_52_work_orders w ON w.work_order_id = "
    "o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND w.service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_W = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN "
    "('Iron Valley','Basin','Orchard','Heath'))"
)
_C = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN "
    "('Dune','Marsh','Ridge','Prairie','Estuary'))"
)
_HOUSES = "(SELECT 'Amber' AS p UNION ALL SELECT 'Madder' UNION ALL SELECT 'Lichen' UNION ALL SELECT 'Flax')"
_NETWORKS = (
    "(SELECT 'Dune' AS p UNION ALL SELECT 'Marsh' UNION ALL SELECT 'Ridge' UNION ALL SELECT 'Prairie' "
    "UNION ALL SELECT 'Estuary')"
)
_SHOPS = "(SELECT 'Spindle' AS p UNION ALL SELECT 'Pulley' UNION ALL SELECT 'Piston')"
_REGIONS = (
    "(SELECT 'Iron Valley' AS p UNION ALL SELECT 'Basin' UNION ALL SELECT 'Orchard' UNION ALL SELECT 'Heath')"
)


def _occurring(figure: str, source: str, column: str, where: str, outer: str = "MIN(v)") -> str:
    """A figure per place or region that has a matching row, then one figure over those."""
    return (
        f"SELECT COALESCE({outer}, 0) FROM (SELECT {figure} AS v FROM {source} WHERE {where} "
        f"GROUP BY {column})"
    )


def _listed(figure: str, source: str, column: str, where: str, listed: str, outer: str = "MIN(v)") -> str:
    """A figure per listed place or region, one with no matching row taking part as 0."""
    return (
        f"SELECT COALESCE({outer}, 0) FROM (SELECT COALESCE((SELECT {figure} FROM {source} x WHERE "
        f"x.{column} = l.p AND {where}), 0) AS v FROM {listed} l)"
    )


_Y25 = "treatment_day BETWEEN '2025-01-01' AND '2025-12-31'"
_C26 = "check_day BETWEEN '2026-01-01' AND '2026-12-31'"
_C25 = "check_day BETWEEN '2025-01-01' AND '2025-12-31'"
_R25 = "request_day BETWEEN '2025-01-01' AND '2025-12-31'"

SET_V: tuple[Case, ...] = (
    Case(
        "V-1",
        "textile",
        "calc",
        "Which dye house had the fewest Bleached treatments in 2025, and how many did it have? Ties go to "
        "the alphabetically first house; 0 if there were no Bleached treatments.",
        "",
        _occurring("COUNT(*)", _T, "dye_house", f"process_code = 'B' AND {_Y25}"),
    ),
    Case(
        "V-2",
        "weather",
        "calc",
        "What is the lowest number of Leak checks recorded by a network in 2026? Only networks that "
        "recorded a Leak check that year count. 0 if none did.",
        "",
        _occurring("COUNT(*)", _C, "network_name", f"diagnosis_code = 'W' AND {_C26}"),
    ),
    Case(
        "V-3",
        "maintenance",
        "calc",
        "Among the workshops that cancelled at least one operation, what is the smallest number of "
        "cancellations? 0 if nothing was cancelled.",
        "",
        _occurring("COUNT(*)", _O, "workshop", "outcome_code = 'K'"),
    ),
    Case(
        "V-4",
        "maintenance",
        "calc",
        "What's the smallest total authorised amount, in cents, of a service region over its work "
        "orders requested in 2025? Credits count as they stand; 0 if no work order was requested in 2025.",
        "",
        _occurring("SUM(authorised_cents)", _W, "service_region", _R25),
    ),
    Case(
        "V-5",
        "weather",
        "calc",
        "On average, how many Drift checks did a network log in 2025, counting the networks that logged "
        "any? Round down; 0 if there were none.",
        "",
        _occurring(
            "COUNT(*)", _C, "network_name", f"diagnosis_code = 'D' AND {_C25}", "CAST(AVG(v) AS INTEGER)"
        ),
    ),
    Case(
        "V-6",
        "textile",
        "calc",
        "For each dye house that ran a Fixed treatment, total its Fixed fabric metres. What is the lowest "
        "such total? 0 if there was no Fixed treatment.",
        "",
        _occurring("SUM(fabric_metres)", _T, "dye_house", "process_code = 'X'"),
    ),
    Case(
        "V-7",
        "textile",
        "calc",
        "Which of the four dye houses had the fewest Bleached treatments in 2025? A house with none "
        "counts as 0. Give that number.",
        "",
        _listed("COUNT(*)", _T, "dye_house", f"x.process_code = 'B' AND x.{_Y25}", _HOUSES),
    ),
    Case(
        "V-8",
        "weather",
        "calc",
        "Put the five networks side by side on Leak checks in 2026: what is the lowest count among them, "
        "a network with no Leak check counting as 0?",
        "",
        _listed("COUNT(*)", _C, "network_name", f"x.diagnosis_code = 'W' AND x.{_C26}", _NETWORKS),
    ),
    Case(
        "V-9",
        "maintenance",
        "calc",
        "Across all three workshops, including any that cancelled nothing, what is the smallest number "
        "of Cancelled operations?",
        "",
        _listed("COUNT(*)", _O, "workshop", "x.outcome_code = 'K'", _SHOPS),
    ),
    Case(
        "V-10",
        "maintenance",
        "calc",
        "Of the four service regions, which had the smallest total authorised amount on work orders "
        "requested in 2025, counting a region with no such work order as 0? Give the amount in cents, "
        "credits included.",
        "",
        _listed("SUM(authorised_cents)", _W, "service_region", f"x.{_R25}", _REGIONS),
    ),
    Case(
        "V-11",
        "weather",
        "calc",
        "Dune or Marsh, whichever logged fewer Drift checks in 2025: how many did it log?",
        "",
        "SELECT MIN(v) FROM (SELECT COALESCE((SELECT COUNT(*) FROM "
        f"{_C} x WHERE x.network_name = l.p AND x.diagnosis_code = 'D' AND x.{_C25}), 0) AS v FROM "
        "(SELECT 'Dune' AS p UNION ALL SELECT 'Marsh') l)",
    ),
    Case(
        "V-12",
        "textile",
        "calc",
        "What is the average number of Rinsed treatments per dye house over all four dye houses (a house "
        "with none counts as 0), rounded down?",
        "",
        _listed("COUNT(*)", _T, "dye_house", "x.process_code = 'R'", _HOUSES, "CAST(AVG(v) AS INTEGER)"),
    ),
)

ALL = ("V-7", "V-8", "V-9", "V-10", "V-11", "V-12")


def test_set_v_holds_six_questions_over_places_with_a_row_and_six_over_every_listed_one() -> None:
    assert len(SET_V) == 12 and len({c.key for c in SET_V}) == 12
    assert all(c.kind == "calc" and c.reference for c in SET_V)
    assert all(("UNION ALL" in c.reference) == (c.key in ALL) for c in SET_V)
