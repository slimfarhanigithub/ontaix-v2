"""Set G6: eleven questions that average or count across groups, by the builder of the route,
written with their references before any of them was drafted and before the route was run on
them.

Each takes an average over places, regions or the things the rows belong to, or counts those above
such an average. Four say that only the groups with a matching record take part (`MATCHED`), four
that every group takes part at 0 (`EVERY`), and three say neither (`SILENT`); a silent question has
a reference for each reading (`OTHER` holds the one that counts every group).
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
_REGION_LIST = ("Iron Valley", "Basin", "Orchard", "Heath")
_ROOMS = _listed("portable_81_room_inspections", "wing", _WING_LIST)
_TESTS = _listed("portable_91_lab_tests", "clinic", _CLINIC_LIST)
_DYES = _listed("portable_51_dye_treatments", "dye_house", ("Amber", "Madder", "Lichen", "Flax"))
_LOANS = _listed("portable_94_book_loans", "branch", ("Central", "Harbour", "Hillside", "Station"))
_SCANS = _listed("portable_93_parcel_scans", "hub", ("Ashford", "Brixham", "Corby", "Dunmore"))
_ORDERS = _listed("portable_52_work_orders", "service_region", _REGION_LIST)
_YEAR = "request_day BETWEEN '2025-01-01' AND '2025-12-31'"


def _matched(source: str, group: str, test: str) -> str:
    """The rows of `test` per group, over the groups with at least one."""
    return f"(SELECT {group} AS g, COUNT(*) AS n FROM {source} WHERE {test} GROUP BY {group})"


def _every(source: str, group: str, listed: str, test: str) -> str:
    """The rows of `test` per group, over every listed group, one without any at 0."""
    return (
        f"(SELECT l.p AS g, (SELECT COUNT(*) FROM {source} AS x WHERE x.{group} = l.p AND "
        f"{test}) AS n FROM {listed} AS l)"
    )


def _things(source: str, thing: str, test: str) -> str:
    """The rows of `test` per thing, over every thing with any row, one without any at 0."""
    return (
        f"(SELECT {thing} AS g, SUM(CASE WHEN {test} THEN 1 ELSE 0 END) AS n FROM {source} GROUP BY {thing})"
    )


def _floor_average(counts: str) -> str:
    return f"SELECT COALESCE(CAST((SELECT AVG(n) FROM {counts}) AS INTEGER), 0)"


def _above(counts: str) -> str:
    return f"SELECT COUNT(*) FROM {counts} AS c WHERE c.n > (SELECT AVG(n) FROM {counts})"


SET_G6: tuple[Case, ...] = (
    Case(
        "G6-1",
        "hotel",
        "calc",
        "Among the wings with at least one Major issue inspection, what is the average number of Major issue "
        "inspections per wing, rounded down? Answer 0 if there is none.",
        "",
        _floor_average(_matched(_ROOMS, "wing", "result_code = 'J'")),
    ),
    Case(
        "G6-2",
        "hotel",
        "calc",
        "Over all four wings, a wing without any Major issue inspection counting 0, what "
        "is the average number "
        "of Major issue inspections per wing, rounded down?",
        "",
        _floor_average(_every(_ROOMS, "wing", _values(_WING_LIST), "x.result_code = 'J'")),
    ),
    Case(
        "G6-3",
        "hotel",
        "calc",
        "What is the average number of Major issue inspections per wing, rounded down?",
        "",
        _floor_average(_matched(_ROOMS, "wing", "result_code = 'J'")),
    ),
    Case(
        "G6-4",
        "clinic",
        "calc",
        "How many clinics ran more Abnormal tests than the average number of Abnormal tests per clinic, the "
        "average taken only over the clinics with at least one Abnormal test?",
        "",
        _above(_matched(_TESTS, "clinic", "result_code = 'A'")),
    ),
    Case(
        "G6-5",
        "clinic",
        "calc",
        "How many clinics ran more Abnormal tests than the average number of Abnormal tests per clinic, the "
        "average taken over all four clinics and a clinic with none counting 0?",
        "",
        _above(_every(_TESTS, "clinic", _values(_CLINIC_LIST), "x.result_code = 'A'")),
    ),
    Case(
        "G6-6",
        "clinic",
        "calc",
        "How many clinics ran more Abnormal tests than the average number of Abnormal tests per clinic?",
        "",
        _above(_matched(_TESTS, "clinic", "result_code = 'A'")),
    ),
    Case(
        "G6-7",
        "maintenance",
        "calc",
        "Among the service regions with at least one work order requested in 2025, what is "
        "the average number "
        "of such work orders per region, rounded down? Answer 0 if there is none.",
        "",
        _floor_average(_matched(_ORDERS, "service_region", _YEAR)),
    ),
    Case(
        "G6-8",
        "maintenance",
        "calc",
        "Over the four service regions, a region with no work order requested in 2025 "
        "counting 0, what is the "
        "average number of work orders requested in 2025 per region, rounded down?",
        "",
        _floor_average(_every(_ORDERS, "service_region", _values(_REGION_LIST), f"x.{_YEAR}")),
    ),
    Case(
        "G6-9",
        "textile",
        "calc",
        "Among the fabric batches with at least one Rinsed treatment, what is the average number of Rinsed "
        "treatments per batch, rounded down? Answer 0 if there is none.",
        "",
        _floor_average(_matched(_DYES, "batch_id", "process_code = 'R'")),
    ),
    Case(
        "G6-10",
        "library",
        "calc",
        "On average, how many Overdue loans did a library member have, rounded down?",
        "",
        _floor_average(_matched(_LOANS, "member_id", "status_code = 'O'")),
    ),
    Case(
        "G6-11",
        "parcel",
        "calc",
        "Counting every parcel that has any scan, a parcel without a Returned scan counting 0, what is the "
        "average number of Returned scans per parcel, rounded down?",
        "",
        _floor_average(_things(_SCANS, "parcel_id", "status_code = 'R'")),
    ),
)
MATCHED = ("G6-1", "G6-4", "G6-7", "G6-9")
EVERY = ("G6-2", "G6-5", "G6-8", "G6-11")
SILENT = ("G6-3", "G6-6", "G6-10")
OTHER: dict[str, str] = {
    "G6-3": _floor_average(_every(_ROOMS, "wing", _values(_WING_LIST), "x.result_code = 'J'")),
    "G6-6": _above(_every(_TESTS, "clinic", _values(_CLINIC_LIST), "x.result_code = 'A'")),
    "G6-10": _floor_average(_things(_LOANS, "member_id", "status_code = 'O'")),
}
# A digest of every key, question and reference in order, recorded before any question was drafted.
FROZEN = "66bf776288579c4a17a9dee23414e1f4916dab73041647ed1ea82fb1b5f24067"


def digest() -> str:
    text = "\n".join(f"{c.key}\t{c.question}\t{c.reference}\t{OTHER.get(c.key, '')}" for c in SET_G6)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_set_g6_holds_eleven_calculations_with_references() -> None:
    assert len(SET_G6) == 11 and len({c.key for c in SET_G6}) == 11
    assert sorted((*MATCHED, *EVERY, *SILENT)) == sorted(c.key for c in SET_G6)
    assert set(OTHER) == set(SILENT)


def test_set_g6_is_as_frozen_before_any_draft() -> None:
    assert digest() == FROZEN


def test_under_the_request_safe_every_stated_question_is_exact_and_every_silent_one_refused() -> None:
    from tests.span_draft_sets import judge
    from tests.test_span_evidence_breadth import RELEASES
    from trial.span_draft_model import Saved
    from trial.span_draft_path import CHOSEN, Path

    path = Path(Saved(), CHOSEN, repair=True, naming="safe")
    for case in SET_G6:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        if case.key in SILENT:
            assert found.kind == "refused" and found.reasons[0].startswith("spread: "), case.key
        else:
            assert found.kind == "sql" and found.compiled is not None, case.key
            assert judge(found.compiled.sql, case) == "exact", case.key
