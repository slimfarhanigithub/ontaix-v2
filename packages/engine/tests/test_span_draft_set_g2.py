"""Set G2: thirteen multistage questions on the rental, freight and service releases, by the builder
of the route, written with their references before any of them was drafted.

Each question first picks one region or place by a figure of an earlier step, then reads a wider
or another scope of that one region or place, and compares each row with an average taken over
that scope, without rounding. The pick is taken over a value of the parent record, each record
once, over a count of records, or over detail rows. Every question says whether a region with no
qualifying record takes part as 0 (`ALL`) or only those with one take part: the reading is never
left to a convention. A comparison with an exact average is written in the references as a
comparison of whole numbers: a value times the number of rows against their sum.
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case

_H = (
    "(SELECT h.*, a.customer_segment, a.credit_limit_cents, a.signed_day FROM portable_95_equipment_hires h "
    "JOIN portable_95_hire_agreements a ON a.agreement_id = h.agreement_id WHERE h.yard IN "
    "('Quarry','Wharf','Mill') AND a.customer_segment IN ('Construction','Events','Farming','Municipal'))"
)
_A = (
    "(SELECT * FROM portable_95_hire_agreements WHERE customer_segment IN "
    "('Construction','Events','Farming','Municipal'))"
)
_SEGMENTS = (
    "(SELECT 'Construction' AS p UNION ALL SELECT 'Events' UNION ALL SELECT 'Farming' UNION ALL "
    "SELECT 'Municipal')"
)
_M = (
    "(SELECT m.*, s.trade_lane, s.insured_cents, s.booking_day FROM portable_82_container_movements m "
    "JOIN portable_82_shipments s ON s.shipment_id = m.shipment_id WHERE m.terminal IN "
    "('Quay','Railhead','Depot') AND s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal'))"
)
_S = "(SELECT * FROM portable_82_shipments WHERE trade_lane IN ('Atlantic','Pacific','Baltic','Coastal'))"
_LANES = (
    "(SELECT 'Atlantic' AS p UNION ALL SELECT 'Pacific' UNION ALL SELECT 'Baltic' UNION ALL SELECT 'Coastal')"
)
_V = (
    "(SELECT v.*, c.sales_region, c.annual_fee_cents, c.start_day FROM portable_92_service_visits v "
    "JOIN portable_92_service_contracts c ON c.contract_id = v.contract_id WHERE v.depot IN "
    "('Kestrel','Osprey','Heron') AND c.sales_region IN ('Highlands','Lowlands','Coast','Islands'))"
)
_C = (
    "(SELECT * FROM portable_92_service_contracts WHERE sales_region IN "
    "('Highlands','Lowlands','Coast','Islands'))"
)
_REGIONS = (
    "(SELECT 'Highlands' AS p UNION ALL SELECT 'Lowlands' UNION ALL SELECT 'Coast' UNION ALL "
    "SELECT 'Islands')"
)


def _year(column: str, year: int) -> str:
    return f"{column} BETWEEN '{year}-01-01' AND '{year}-12-31'"


def _every(listed: str, parents: str, column: str, figure: str, where: str, order: str = "DESC") -> str:
    """The pick among every listed region, one with no qualifying record taking part as 0."""
    return (
        f"pick AS (SELECT l.p AS k FROM {listed} l ORDER BY COALESCE((SELECT {figure} FROM {parents} x "
        f"WHERE x.{column} = l.p AND {where}), 0) {order}, l.p ASC LIMIT 1)"
    )


def _occurring(source: str, column: str, figure: str, where: str, order: str = "DESC") -> str:
    """The pick among the regions or places with a qualifying row or record."""
    return (
        f"pick AS (SELECT {column} AS k FROM {source} WHERE {where} GROUP BY {column} "
        f"ORDER BY {figure} {order}, {column} ASC LIMIT 1)"
    )


def _above(source: str, column: str, value: str, test: str, op: str = ">", figure: str = "COUNT(*)") -> str:
    """Over every row of the picked one: those of `test` whose value stands `op` the exact average."""
    return (
        f"r AS (SELECT * FROM {source} WHERE {column} = (SELECT k FROM pick)) "
        f"SELECT COALESCE((SELECT {figure} FROM r WHERE {test} AND {value} * (SELECT COUNT(*) FROM r) {op} "
        f"(SELECT SUM({value}) FROM r)), 0)"
    )


SET_G2: tuple[Case, ...] = (
    Case(
        "G2-1",
        "rental",
        "calc",
        "First find the customer segment whose hire agreements signed in 2025 add up to the largest total "
        "credit limit, each agreement counted once and negative limits as written; a segment with no "
        "agreement signed in 2025 counts as 0, and a tie goes to the segment whose name comes first "
        "alphabetically. Then, over every equipment hire on that segment's agreements, whatever year the "
        "agreement was signed, take the average machine hours. How many Damaged hires of that segment have "
        "more machine hours than that exact average? Answer 0 if the segment has no hire.",
        "",
        "WITH "
        + _every(_SEGMENTS, _A, "customer_segment", "SUM(credit_limit_cents)", _year("signed_day", 2025))
        + ", "
        + _above(_H, "customer_segment", "machine_hours", "condition_code = 'D'"),
    ),
    Case(
        "G2-2",
        "rental",
        "calc",
        "Among the customer segments that have at least one hire agreement signed in 2025, take the one "
        "whose 2025 agreements carry the highest total credit limit, each agreement once and credits as "
        "written; ties go to the alphabetically first segment. Over all hires of that segment, of any "
        "year and any yard, how many Worn hires have a damage amount at least as high as the average "
        "damage of those hires, unrounded? Answer 0 if no segment signed an agreement in 2025.",
        "",
        "WITH "
        + _occurring(_A, "customer_segment", "SUM(credit_limit_cents)", _year("signed_day", 2025))
        + ", "
        + _above(_H, "customer_segment", "damage_cents", "condition_code = 'W'", ">="),
    ),
    Case(
        "G2-3",
        "freight",
        "calc",
        "Which trade lane booked the most shipments in 2024, counting each shipment once whether or not "
        "it has any container movement? Only lanes with a shipment booked in 2024 take part, and a tie "
        "goes to the lane first in alphabetical order. Over all container movements of that lane's "
        "shipments, booked in any year, take the average pallet count: how many Held movements of the "
        "lane carry strictly more pallets than that average, without rounding it? 0 if no lane booked a "
        "shipment in 2024.",
        "",
        "WITH "
        + _occurring(_S, "trade_lane", "COUNT(*)", _year("booking_day", 2024))
        + ", "
        + _above(_M, "trade_lane", "pallet_count", "stage_code = 'H'"),
    ),
    Case(
        "G2-4",
        "freight",
        "calc",
        "Look at all four trade lanes, a lane with no shipment booked in 2025 counting as 0, and find the "
        "lane whose 2025 shipments have the largest total insured amount, each shipment once and negative "
        "amounts as written; ties go to the alphabetically first lane. Then count the container "
        "movements of that lane, whatever year their shipment was booked and whatever their stage, whose "
        "handling fee is above the average handling fee of all of that lane's movements, without "
        "rounding. 0 if the lane has no movement.",
        "",
        "WITH "
        + _every(_LANES, _S, "trade_lane", "SUM(insured_cents)", _year("booking_day", 2025))
        + ", "
        + _above(_M, "trade_lane", "handling_fee_cents", "1 = 1"),
    ),
    Case(
        "G2-5",
        "freight",
        "calc",
        "Take the trade lane whose Delivered movements of 2025 add up to the largest net handling fee, "
        "credits included; only lanes with a Delivered movement in 2025 take part, and ties go to the lane "
        "first alphabetically. Over every movement of that lane, any stage and any year, work out the "
        "average pallet count. How many Returned movements of that lane have fewer pallets than that "
        "exact average? Answer 0 if there was no Delivered movement in 2025.",
        "",
        "WITH "
        + _occurring(
            _M,
            "trade_lane",
            "SUM(handling_fee_cents)",
            "stage_code = 'D' AND " + _year("movement_day", 2025),
        )
        + ", "
        + _above(_M, "trade_lane", "pallet_count", "stage_code = 'R'", "<"),
    ),
    Case(
        "G2-6",
        "freight",
        "calc",
        "Among trade lanes with at least one shipment booked in 2025, pick the lane whose 2025 shipments "
        "have the highest average insured amount per shipment, each shipment once, negative amounts as "
        "written; a tie goes to the alphabetically first lane. Then, over all shipments of that lane "
        "booked in any year, including shipments without any movement, how many have an insured amount "
        "above the average insured amount of those shipments, not rounded? 0 if no shipment was booked "
        "in 2025.",
        "",
        "WITH "
        + _occurring(_S, "trade_lane", "AVG(insured_cents)", _year("booking_day", 2025))
        + ", "
        + _above(_S, "trade_lane", "insured_cents", "1 = 1"),
    ),
    Case(
        "G2-7",
        "service",
        "calc",
        "Find the sales region whose service contracts started in 2025 carry the largest total annual "
        "fee, every contract counted once, also one without any visit, and negative fees as written. A "
        "region with no contract started in 2025 counts as 0, and ties go to the region whose name comes "
        "first alphabetically. Over all service visits on that region's contracts, from contracts started "
        "in any year, compute the average number of parts. How many Unresolved or No access visits of "
        "that region used more parts than that exact average? 0 if the region has no visit.",
        "",
        "WITH "
        + _every(_REGIONS, _C, "sales_region", "SUM(annual_fee_cents)", _year("start_day", 2025))
        + ", "
        + _above(_V, "sales_region", "parts_count", "outcome_code IN ('U', 'N')"),
    ),
    Case(
        "G2-8",
        "service",
        "calc",
        "Of the sales regions that started at least one service contract in 2025, take the one that "
        "started the most, ties to the alphabetically first. What is the total invoiced amount, in "
        "cents and credits included, of that region's visits whose invoice is above the average invoice "
        "of all the region's visits, whatever year their contract started and whatever their outcome? "
        "Do not round the average. 0 if no contract started in 2025.",
        "",
        "WITH "
        + _occurring(_C, "sales_region", "COUNT(*)", _year("start_day", 2025))
        + ", "
        + _above(_V, "sales_region", "invoice_cents", "1 = 1", ">", "SUM(invoice_cents)"),
    ),
    Case(
        "G2-9",
        "service",
        "calc",
        "Which depot fitted the most parts on Resolved visits in 2025? Only depots with a Resolved visit "
        "in 2025 count, and a tie goes to the depot first in alphabetical order. Then, over every visit at "
        "that depot, any outcome and any year, take the average parts count, and count the visits of "
        "that depot with more parts than this exact average. Give 0 if there was no Resolved visit in "
        "2025.",
        "",
        "WITH "
        + _occurring(_V, "depot", "SUM(parts_count)", "outcome_code = 'R' AND " + _year("visit_day", 2025))
        + ", "
        + _above(_V, "depot", "parts_count", "1 = 1"),
    ),
    Case(
        "G2-10",
        "rental",
        "calc",
        "Find the customer segment with the smallest total credit limit over hire agreements signed in "
        "2024, each agreement once and negative limits as written; a segment without any agreement "
        "signed in 2024 counts as 0, and ties go to the alphabetically first segment. Over every hire on "
        "that segment's agreements, signed in any year, how many Missing hires have at most the "
        "average machine hours of those hires, the average not rounded? 0 if the segment has no hire.",
        "",
        "WITH "
        + _every(
            _SEGMENTS, _A, "customer_segment", "SUM(credit_limit_cents)", _year("signed_day", 2024), "ASC"
        )
        + ", "
        + _above(_H, "customer_segment", "machine_hours", "condition_code = 'M'", "<="),
    ),
    Case(
        "G2-11",
        "service",
        "calc",
        "Among the sales regions with a service contract started in 2024, take the one whose 2024 "
        "contracts have the largest total annual fee, each contract once and negative fees as written, "
        "ties to the alphabetically first region. Then, looking at every contract of that region started "
        "in any year, with or without visits, how many contracts have an annual fee above the average "
        "annual fee of those contracts, without rounding? 0 if no contract started in 2024.",
        "",
        "WITH "
        + _occurring(_C, "sales_region", "SUM(annual_fee_cents)", _year("start_day", 2024))
        + ", "
        + _above(_C, "sales_region", "annual_fee_cents", "1 = 1"),
    ),
    Case(
        "G2-12",
        "rental",
        "calc",
        "Which customer segment had the most equipment hires in 2025, counting the hires themselves at "
        "any yard? Only segments with a hire in 2025 take part, ties to the alphabetically first. Over "
        "every hire of that segment in any year, find the average damage amount; how many Good hires of "
        "the segment have less damage than that exact average? 0 if there was no hire in 2025.",
        "",
        "WITH "
        + _occurring(_H, "customer_segment", "COUNT(*)", _year("hire_day", 2025))
        + ", "
        + _above(_H, "customer_segment", "damage_cents", "condition_code = 'G'", "<"),
    ),
    Case(
        "G2-13",
        "freight",
        "calc",
        "Considering all four trade lanes, a lane with no shipment booked in 2024 counting as 0, find the "
        "lane whose 2024 shipments carry the largest total insured amount, each shipment once and "
        "negative amounts as written, ties going to the alphabetically first lane. Then look only at the "
        "movements of that lane made in 2025, whatever year their shipment was booked: how many In "
        "transit movements among them have more pallets than the exact average pallet count of those "
        "2025 movements? 0 if there is none.",
        "",
        "WITH "
        + _every(_LANES, _S, "trade_lane", "SUM(insured_cents)", _year("booking_day", 2024))
        + ", "
        + _above(
            f"(SELECT * FROM {_M} WHERE {_year('movement_day', 2025)})",
            "trade_lane",
            "pallet_count",
            "stage_code = 'T'",
        ),
    ),
)

# The questions where a region or place with no qualifying record takes part as 0.
ALL = ("G2-1", "G2-4", "G2-7", "G2-10", "G2-13")
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "d7b394cef6047e3602587a34bddda80fe7a139d7953573f9d34592afae81cbf3"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}" for c in SET_G2)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g2_holds_thirteen_calculations_with_references() -> None:
    assert len(SET_G2) == 13 and len({c.key for c in SET_G2}) == 13
    assert all(c.kind == "calc" and c.reference.startswith("WITH pick AS") for c in SET_G2)
    assert all(("UNION ALL SELECT" in c.reference.split("), r AS")[0]) == (c.key in ALL) for c in SET_G2)


def test_set_g2_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


# What the route made of each question in its one live run, replayed from the saved replies: the
# comparison refused G2-13, whose plan compares each movement with the average over every movement
# instead of the lane's movements of 2025.
REFUSED = ("G2-13",)


def test_the_route_admits_twelve_exact_statements_and_refuses_one_on_the_saved_replies() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="records")
    for case in SET_G2:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in REFUSED:
            assert found.kind == "refused" and found.reasons[0].startswith("same: "), case.key
            continue
        assert found.kind == "sql" and not found.turned, case.key
        assert found.compiled is not None and judge(found.compiled.sql, case) == "exact", case.key
