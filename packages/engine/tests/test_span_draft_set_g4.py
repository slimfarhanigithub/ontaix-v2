"""Set G4: twelve questions that give each thing a home place, by the builder of the route, written
with their references before any of them was drafted and before the route was run on them.

The home place of a thing (a room, a patient, a work order) is the place where it has the most
rows or the largest total, with a tie going to a name or leaving the thing without a home; a later
step counts the things at home somewhere, reads their rows at home or away, or takes the largest
count of homes. Ten questions state, or need not state, which places take part; G4-11 says that
every listed place takes part at 0; G4-12 says nothing of a place without a row and has two
references, one per reading (`OTHER`).
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _listed(table: str, column: str, values: tuple[str, ...]) -> str:
    return f"(SELECT * FROM {table} WHERE {column} IN ({','.join(repr(v) for v in values)}))"


def _values(values: tuple[str, ...]) -> str:
    return "(" + " UNION ALL ".join(f"SELECT '{v}' AS p" for v in values) + ")"


_WING_LIST = ("Garden", "Tower", "Lakeside", "Annex")
_CLINIC_LIST = ("Northside", "Riverside", "Hillcrest", "Oldtown")
_ROOMS = _listed("portable_81_room_inspections", "wing", _WING_LIST)
_TESTS = _listed("portable_91_lab_tests", "clinic", _CLINIC_LIST)
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_CHECKS = _listed(
    "portable_53_instrument_checks", "network_name", ("Dune", "Marsh", "Ridge", "Prairie", "Estuary")
)
_DYES = _listed("portable_51_dye_treatments", "dye_house", ("Amber", "Madder", "Lichen", "Flax"))
_OPS = (
    "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)
_HIRES = (
    "(SELECT h.* FROM portable_95_equipment_hires h JOIN portable_95_hire_agreements a ON "
    "a.agreement_id = h.agreement_id WHERE h.yard IN ('Quarry','Wharf','Mill') AND "
    "a.customer_segment IN ('Construction','Events','Farming','Municipal'))"
)
_MOVES = (
    "(SELECT m.* FROM portable_82_container_movements m JOIN portable_82_shipments s ON "
    "s.shipment_id = m.shipment_id WHERE m.terminal IN ('Quay','Railhead','Depot') AND "
    "s.trade_lane IN ('Atlantic','Pacific','Baltic','Coastal'))"
)
_VISITS = (
    "(SELECT v.* FROM portable_92_service_visits v JOIN portable_92_service_contracts c ON "
    "c.contract_id = v.contract_id WHERE v.depot IN ('Kestrel','Osprey','Heron') AND "
    "c.sales_region IN ('Highlands','Lowlands','Coast','Islands'))"
)


def _first(source: str, thing: str, place: str, figure: str) -> str:
    """The home of each thing: the place first by `figure` descending, then by name."""
    return (
        f"h AS (SELECT e, p FROM (SELECT {thing} AS e, {place} AS p, ROW_NUMBER() OVER (PARTITION BY "
        f"{thing} ORDER BY {figure} DESC, {place} ASC) AS r FROM {source} GROUP BY {thing}, {place}) "
        "WHERE r = 1)"
    )


def _unique(source: str, thing: str, place: str, figure: str) -> str:
    """The home of each thing: the one place whose `figure` is strictly the largest; none on a tie."""
    return (
        f"c AS (SELECT {thing} AS e, {place} AS p, {figure} AS s FROM {source} GROUP BY {thing}, {place}), "
        "t AS (SELECT e, MAX(s) AS m FROM c GROUP BY e), "
        "h AS (SELECT c.e, c.p FROM c JOIN t ON c.e = t.e AND c.s = t.m WHERE (SELECT COUNT(*) FROM c AS d "
        "WHERE d.e = c.e AND d.s = t.m) = 1)"
    )


def _every(source: str, thing: str, place: str, listed: str, value: str) -> str:
    """The home of each thing with a row among every listed place, a place without a row at 0."""
    return (
        f"g AS (SELECT x.e, l.p, COALESCE((SELECT SUM({value}) FROM {source} AS y WHERE y.{thing} = x.e AND "
        f"y.{place} = l.p), 0) AS s FROM (SELECT DISTINCT {thing} AS e FROM {source}) AS x "
        f"CROSS JOIN {listed} AS l), "
        "h AS (SELECT e, p FROM (SELECT e, p, ROW_NUMBER() OVER (PARTITION BY e ORDER BY s DESC, p ASC) AS r "
        "FROM g) WHERE r = 1)"
    )


SET_G4: tuple[Case, ...] = (
    Case(
        "G4-1",
        "hotel",
        "calc",
        "Give each room a home wing: the wing where it had the most inspections, of any result; a tie goes "
        "to the wing whose name comes first alphabetically. How many rooms have Tower as their home wing?",
        "",
        f"WITH {_first(_ROOMS, 'room_id', 'wing', 'COUNT(*)')} SELECT COUNT(*) FROM h WHERE p = 'Tower'",
    ),
    Case(
        "G4-2",
        "clinic",
        "calc",
        "For each patient, the home clinic is the clinic where they had the most lab tests of any result, "
        "ties going to the clinic first in alphabetical order. Count, for each of the four clinics, the "
        "patients whose home it is, a clinic that is home to nobody counting 0. What is the largest of "
        "these four counts?",
        "",
        f"WITH {_first(_TESTS, 'patient_id', 'clinic', 'COUNT(*)')}, k AS (SELECT l.p, "
        "(SELECT COUNT(*) FROM h "
        f"WHERE h.p = l.p) AS n FROM {_values(_CLINIC_LIST)} AS l) SELECT MAX(n) FROM k",
    ),
    Case(
        "G4-3",
        "parcel",
        "calc",
        "Each parcel's home hub is the hub where it has the most scans; ties go to the hub first "
        "alphabetically. How many scans in total were made at a hub other than the scanned parcel's home "
        "hub?",
        "",
        f"WITH {_first(_SCANS, 'parcel_id', 'hub', 'COUNT(*)')} SELECT COUNT(*) FROM {_SCANS} AS x JOIN h ON "
        "h.e = x.parcel_id WHERE x.hub <> h.p",
    ),
    Case(
        "G4-4",
        "library",
        "calc",
        "A member's home branch is the branch where the member's loans carry the largest total fine, fines "
        "added as written, at each branch where the member has at least one loan. A member whose largest "
        "total is shared by two or more branches has no home branch and is left out. What is the total "
        "fine in cents of the loans that members with a home branch took out at their other branches?",
        "",
        f"WITH {_unique(_LOANS, 'member_id', 'branch', 'SUM(fine_cents)')} "
        "SELECT COALESCE(SUM(x.fine_cents), 0) "
        f"FROM {_LOANS} AS x JOIN h ON h.e = x.member_id WHERE x.branch <> h.p",
    ),
    Case(
        "G4-5",
        "weather",
        "calc",
        "A station's home network is the network where its Drift checks carry the largest total adjustment "
        "in cents, counted only at networks where the station has at least one Drift check, with ties going "
        "to the network first alphabetically. Stations without any Drift check have no home network. How "
        "many stations have Marsh as their home network?",
        "",
        "WITH "
        + _first(
            f"(SELECT * FROM {_CHECKS} WHERE diagnosis_code = 'D')",
            "station_id",
            "network_name",
            "SUM(adjustment_cents)",
        )
        + " SELECT COUNT(*) FROM h WHERE p = 'Marsh'",
    ),
    Case(
        "G4-6",
        "textile",
        "calc",
        "Each fabric batch's home dye house is the house with the most treatments of that batch, counting "
        "every process; if two houses tie, the one first alphabetically. For the batches whose home is "
        "Madder, what is the total of fabric metres over all their treatments, at any house?",
        "",
        f"WITH {_first(_DYES, 'batch_id', 'dye_house', 'COUNT(*)')} SELECT COALESCE(SUM(x.fabric_metres), 0) "
        f"FROM {_DYES} AS x JOIN h ON h.e = x.batch_id WHERE h.p = 'Madder'",
    ),
    Case(
        "G4-7",
        "maintenance",
        "calc",
        "For each work order with at least one operation, its home workshop is the workshop with the most "
        "of its operations, ties going to the workshop first alphabetically. How many work orders have "
        "Pulley as their home workshop?",
        "",
        f"WITH {_first(_OPS, 'work_order_id', 'workshop', 'COUNT(*)')} "
        "SELECT COUNT(*) FROM h WHERE p = 'Pulley'",
    ),
    Case(
        "G4-8",
        "rental",
        "calc",
        "Every hire agreement with at least one hire gets a home yard: the yard where its hires add up to "
        "the most machine hours, considering only yards where the agreement has at least one hire. A tie at "
        "the top leaves the agreement without a home yard. Among the agreements that have a home yard, how "
        "many have it at Quarry?",
        "",
        f"WITH {_unique(_HIRES, 'agreement_id', 'yard', 'SUM(machine_hours)')} SELECT COUNT(*) FROM h WHERE "
        "p = 'Quarry'",
    ),
    Case(
        "G4-9",
        "freight",
        "calc",
        "For each shipment, take the terminal where it has the most container movements as its home "
        "terminal, ties going to the terminal first alphabetically; a shipment without any movement has no "
        "home terminal. What is the total handling fee in cents of the movements made at their shipment's "
        "home terminal?",
        "",
        f"WITH {_first(_MOVES, 'shipment_id', 'terminal', 'COUNT(*)')} "
        "SELECT COALESCE(SUM(x.handling_fee_cents), "
        f"0) FROM {_MOVES} AS x JOIN h ON h.e = x.shipment_id WHERE x.terminal = h.p",
    ),
    Case(
        "G4-10",
        "service",
        "calc",
        "Each service contract's home depot is the depot where its visits carry the largest total invoiced "
        "amount, invoices as written, among the depots where the contract has at least one visit, ties "
        "going to the depot first in alphabetical order. Contracts without visits have no home depot. How "
        "many contracts have Heron as their home depot?",
        "",
        f"WITH {_first(_VISITS, 'contract_id', 'depot', 'SUM(invoice_cents)')} SELECT COUNT(*) FROM h WHERE "
        "p = 'Heron'",
    ),
    Case(
        "G4-11",
        "hotel",
        "calc",
        "Give each inspected room a home wing among all four wings, a wing where the room had no inspection "
        "counting as a repair total of 0: the wing where its repair costs add up to the most, costs as "
        "written, ties going to the wing first alphabetically. How many rooms have Garden as their home "
        "wing?",
        "",
        f"WITH {_every(_ROOMS, 'room_id', 'wing', _values(_WING_LIST), 'repair_cost_cents')} "
        "SELECT COUNT(*) FROM h "
        "WHERE p = 'Garden'",
    ),
    Case(
        "G4-12",
        "clinic",
        "calc",
        "For each patient, the home clinic is the clinic where the patient's tests add up to the largest "
        "total fee, fees as written, ties going to the clinic first in alphabetical order. How many patients "
        "have Riverside as their home clinic?",
        "",
        f"WITH {_first(_TESTS, 'patient_id', 'clinic', 'SUM(fee_cents)')} SELECT COUNT(*) FROM h WHERE "
        "p = 'Riverside'",
    ),
)
# The reference of the question that says nothing of a place without a row, in the reading that
# counts every listed place at 0.
OTHER: dict[str, str] = {
    "G4-12": f"WITH {_every(_TESTS, 'patient_id', 'clinic', _values(_CLINIC_LIST), 'fee_cents')} SELECT "
    "COUNT(*) FROM h WHERE p = 'Riverside'",
}
SILENT = ("G4-12",)
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "ed48fe01d525a87adab093e59fbbd9cc8a700c09f06b166da57e3f977867f17a"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G4)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g4_holds_twelve_calculations_with_references() -> None:
    assert len(SET_G4) == 12 and len({c.key for c in SET_G4}) == 12
    assert all(c.kind == "calc" and c.reference for c in SET_G4)
    assert set(OTHER) == set(SILENT)


def test_set_g4_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_near_every_home_place_is_exact_or_refused() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="near")
    for case in SET_G4:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in SILENT:
            assert found.kind == "refused" and found.reasons[0].startswith("groups: "), case.key
        elif case.key == "G4-11":
            # Every listed wing for every room is no grouping the plan language holds.
            assert found.kind == "invalid", case.key
        else:
            assert found.kind == "sql" and found.compiled is not None, case.key
            assert judge(found.compiled.sql, case) == "exact", case.key
