"""Set G9: ten questions on pairs of two different places, regions or things, by the builder of the
route, written with their references before any of them was drafted and before the route was run
on them.

Each counts the pairs whose two members compare in a stated way on one or two figures. The members
are the listed places or regions (a member without a record at 0, `EVERY`), those with a matching
record (`MATCHED`), or the things the rows belong to; two questions say nothing of a member without
a matching record (`SILENT`) and have a second reference for the other reading (`OTHER`).
"""

from __future__ import annotations

import hashlib

from tests.test_span_evidence_breadth import Case


def _listed(table: str, column: str, values: tuple[str, ...]) -> str:
    return f"(SELECT * FROM {table} WHERE {column} IN ({','.join(repr(v) for v in values)}))"


def _values(values: tuple[str, ...]) -> str:
    return "(" + " UNION ALL ".join(f"SELECT '{v}' AS g" for v in values) + ")"


_HOUSES = ("Amber", "Madder", "Lichen", "Flax")
_WINGS = ("Garden", "Tower", "Lakeside", "Annex")
_CLINICS = ("Northside", "Riverside", "Hillcrest", "Oldtown")
_NETWORKS = ("Dune", "Marsh", "Ridge", "Prairie", "Estuary")
_BRANCHES = ("Central", "Harbour", "Hillside", "Station")
_REGIONS = ("Iron Valley", "Basin", "Orchard", "Heath")
_SEGMENTS = ("Construction", "Events", "Farming", "Municipal")
_DYES = _listed("portable_51_dye_treatments", "dye_house", _HOUSES)
_ROOMS = _listed("portable_81_room_inspections", "wing", _WINGS)
_TESTS = _listed("portable_91_lab_tests", "clinic", _CLINICS)
_CHECKS = _listed("portable_53_instrument_checks", "network_name", _NETWORKS)
_LOANS = _listed("portable_94_book_loans", "branch", _BRANCHES)
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_ORDERS = _listed("portable_52_work_orders", "service_region", _REGIONS)
_AGREEMENTS = _listed("portable_95_hire_agreements", "customer_segment", _SEGMENTS)
_MOVES = (
    "(SELECT m.*, s.trade_lane FROM portable_82_container_movements m JOIN portable_82_shipments s ON "
    "s.shipment_id = m.shipment_id WHERE m.terminal IN ('Quay','Railhead','Depot') AND s.trade_lane IN "
    "('Atlantic','Pacific','Baltic','Coastal'))"
)


def _every(listed: str, source: str, column: str, figures: dict[str, str]) -> str:
    """One row per listed value, each figure taken over its rows, 0 without any."""
    cols = ", ".join(
        f"COALESCE((SELECT {f} FROM {source} AS x WHERE x.{column} = l.g), 0) AS {n}"
        for n, f in figures.items()
    )
    return f"(SELECT l.g AS g, {cols} FROM {listed} AS l)"


def _occurring(source: str, column: str, test: str, figures: dict[str, str]) -> str:
    """One row per value with a row of `test`, each figure over those rows."""
    cols = ", ".join(f"{f} AS {n}" for n, f in figures.items())
    return f"(SELECT {column} AS g, {cols} FROM {source} WHERE {test} GROUP BY {column})"


def _pairs(members: str, test: str) -> str:
    return f"SELECT COUNT(*) FROM {members} AS a JOIN {members} AS b ON a.g < b.g WHERE {test}"


_ALIKE = "((a.n > b.n AND a.s > b.s) OR (a.n < b.n AND a.s < b.s))"

SET_G9: tuple[Case, ...] = (
    Case(
        "G9-1",
        "textile",
        "calc",
        "Take the four dye houses, a house with no treatment counting 0 treatments and 0 cents. Of the six "
        "pairs of two different houses, in how many does the house with strictly more treatments also have "
        "the strictly higher total dye cost? A pair that ties on either figure does not count.",
        "",
        _pairs(
            _every(_values(_HOUSES), _DYES, "dye_house", {"n": "COUNT(*)", "s": "SUM(x.dye_cost_cents)"}),
            _ALIKE,
        ),
    ),
    Case(
        "G9-2",
        "hotel",
        "calc",
        "For how many pairs of two different wings do both wings have the same number of Major issue "
        "inspections? A wing with no Major issue inspection has 0, and all four wings take part.",
        "",
        _pairs(
            _every(
                _values(_WINGS), _ROOMS, "wing", {"n": "SUM(CASE WHEN x.result_code = 'J' THEN 1 ELSE 0 END)"}
            ),
            "a.n = b.n",
        ),
    ),
    Case(
        "G9-3",
        "clinic",
        "calc",
        "Among the clinics with at least one Abnormal test, how many pairs of two different clinics differ "
        "by more than 2 in their number of Abnormal tests?",
        "",
        _pairs(_occurring(_TESTS, "clinic", "result_code = 'A'", {"n": "COUNT(*)"}), "ABS(a.n - b.n) > 2"),
    ),
    Case(
        "G9-4",
        "maintenance",
        "calc",
        "Take the four service regions, a region with no work order having a total of 0. How many pairs of "
        "two different regions have total authorised amounts that differ by more than 10,000 cents, amounts "
        "counted as written?",
        "",
        _pairs(
            _every(_values(_REGIONS), _ORDERS, "service_region", {"n": "SUM(x.authorised_cents)"}),
            "ABS(a.n - b.n) > 10000",
        ),
    ),
    Case(
        "G9-5",
        "weather",
        "calc",
        "How many pairs of two different networks have the same number of Drift checks?",
        "",
        _pairs(_occurring(_CHECKS, "network_name", "diagnosis_code = 'D'", {"n": "COUNT(*)"}), "a.n = b.n"),
    ),
    Case(
        "G9-6",
        "textile",
        "calc",
        "How many pairs of two different fabric batches have the same total of fabric metres over all "
        "their treatments?",
        "",
        _pairs(_occurring(_DYES, "batch_id", "1 = 1", {"n": "SUM(fabric_metres)"}), "a.n = b.n"),
    ),
    Case(
        "G9-7",
        "parcel",
        "calc",
        "How many pairs of two different parcels have the same number of scans?",
        "",
        _pairs(_occurring(_SCANS, "parcel_id", "1 = 1", {"n": "COUNT(*)"}), "a.n = b.n"),
    ),
    Case(
        "G9-8",
        "library",
        "calc",
        "In how many pairs of two different branches does one branch have more than twice as many Overdue "
        "loans as the other?",
        "",
        _pairs(
            _occurring(_LOANS, "branch", "status_code = 'O'", {"n": "COUNT(*)"}),
            "(a.n > 2 * b.n OR b.n > 2 * a.n)",
        ),
    ),
    Case(
        "G9-9",
        "rental",
        "calc",
        "Take the four customer segments, a segment with no agreement signed in 2025 having a 2025 total of "
        "0. How many pairs of two different segments have 2025 credit limit totals within 1,000 cents of "
        "each "
        "other, both ends included, limits counted as written?",
        "",
        _pairs(
            _every(
                _values(_SEGMENTS),
                _AGREEMENTS,
                "customer_segment",
                {
                    "n": "SUM(CASE WHEN x.signed_day BETWEEN '2025-01-01' AND '2025-12-31' "
                    "THEN x.credit_limit_cents ELSE 0 END)"
                },
            ),
            "ABS(a.n - b.n) <= 1000",
        ),
    ),
    Case(
        "G9-10",
        "freight",
        "calc",
        "Among the trade lanes with at least one Held movement, how many pairs of two different lanes have "
        "the same number of Held movements?",
        "",
        _pairs(_occurring(_MOVES, "trade_lane", "stage_code = 'H'", {"n": "COUNT(*)"}), "a.n = b.n"),
    ),
)
EVERY = ("G9-1", "G9-2", "G9-4", "G9-9")
MATCHED = ("G9-3", "G9-10")
SILENT = ("G9-5", "G9-8")
OTHER: dict[str, str] = {
    "G9-5": _pairs(
        _every(
            _values(_NETWORKS),
            _CHECKS,
            "network_name",
            {"n": "SUM(CASE WHEN x.diagnosis_code = 'D' THEN 1 ELSE 0 END)"},
        ),
        "a.n = b.n",
    ),
    "G9-8": _pairs(
        _every(
            _values(_BRANCHES),
            _LOANS,
            "branch",
            {"n": "SUM(CASE WHEN x.status_code = 'O' THEN 1 ELSE 0 END)"},
        ),
        "(a.n > 2 * b.n OR b.n > 2 * a.n)",
    ),
}
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "68113daed17a52ce7418b78dac01f9462ebea44d5f7d94f21f733af7cbf6d98b"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G9)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g9_holds_ten_calculations_with_references() -> None:
    assert len(SET_G9) == 10 and len({c.key for c in SET_G9}) == 10
    assert set(OTHER) == set(SILENT)


def test_set_g9_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_spans_every_stated_question_is_exact_and_every_silent_one_refused() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="spans")
    for case in SET_G9:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in SILENT:
            assert found.kind != "sql", case.key
        else:
            assert found.kind == "sql" and found.compiled is not None, case.key
            assert judge(found.compiled.sql, case) == "exact", case.key
