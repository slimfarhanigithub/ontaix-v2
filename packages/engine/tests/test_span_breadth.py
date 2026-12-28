"""Breadth of ordinary business phrasing on two novel releases built here.

Each release has its own entity, item, five states, four areas, a quantity field and a signed
amount, unrelated to every fixture. For each of eight calculation categories there are at least
four wordings of my own per release, written as a manager would ask, in differently structured
forms (plain, fronted or existential, passive, detached clause, parenthetical restatement). The
wordings were written before any of them was run and are not tuned to the reader.

Every wording must either reach public options whose every admitted plan gives the right number
on directed rows, where plausible wrong readings give other numbers, or be refused with no
calculation. None may give a wrong number, and none may offer a missing fact: these wordings name
only data the release holds. The reach per category (exact or refused) is computed by
`reach`, which the last test checks for consistency with the per-wording outcomes.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from tests.test_span_normal import _admitted
from trial import span_path
from trial.span_eval import evaluate, holds, row

FERRY = EventRelease(
    table="memory.ops.portable_61_ferry_crossings",
    revision="crossings-01",
    scope="approved-piers",
    item="ferry crossing",
    entity="vessel",
    fields=(
        "crossing_id",
        "vessel_id",
        "crossing_day",
        "status_code",
        "passenger_count",
        "fare_cents",
        "crew_note",
        "pier_name",
        "manual_hold",
    ),
    states=(("On time", "T"), ("Delayed", "D"), ("Cancelled", "C"), ("Diverted", "V"), ("Weather hold", "W")),
    areas=("Northgate", "Southgate", "Eastgate", "Westgate"),
    permitted_areas=("Northgate", "Southgate", "Eastgate", "Westgate"),
    flag="manual hold",
    definition="marker",
)
LAB = EventRelease(
    table="memory.ops.portable_62_lab_tests",
    revision="tests-01",
    scope="approved-zones",
    item="lab test",
    entity="clinic",
    fields=(
        "test_id",
        "clinic_id",
        "test_day",
        "result_code",
        "sample_count",
        "fee_cents",
        "lab_note",
        "zone_name",
        "urgent_flag",
    ),
    states=(("Normal", "N"), ("Abnormal", "A"), ("Rejected", "R"), ("Haemolysed", "H"), ("Clotted", "K")),
    areas=("Alder", "Birch", "Cedar", "Maple"),
    permitted_areas=("Alder", "Birch", "Cedar", "Maple"),
    flag="urgent flag",
    definition="marker",
)


# Directed rows per category. x is the reported or counted state, y the other one; a and b are
# two areas. Each set is built so that the right reading has one number and every plausible
# wrong reading another (checked in `test_the_directed_rows_separate_the_readings`).


def _threshold(x: str, y: str, a: str, b: str) -> list[dict]:
    """More than three of x: e1 4, e2 3, e3 5, e4 2 of x and 3 of y."""
    return [
        *(row("e1", d, x, a) for d in range(1, 5)),
        *(row("e2", d, x, a) for d in range(1, 4)),
        *(row("e3", d, x, b) for d in range(1, 6)),
        *(row("e4", d, x, b) for d in range(1, 3)),
        *(row("e4", d, y, b) for d in range(3, 6)),
    ]


def _none_of(x: str, y: str, a: str, b: str) -> list[dict]:
    """At least two of x and none of y: e1 2x, e2 2x and 1y, e3 1x, e4 3x."""
    return [
        row("e1", 1, x, a),
        row("e1", 2, x, a),
        row("e2", 1, x, a),
        row("e2", 2, x, a),
        row("e2", 3, y, a),
        row("e3", 1, x, b),
        *(row("e4", d, x, b) for d in (1, 2, 3)),
    ]


def _same_day(x: str, y: str, a: str, b: str) -> list[dict]:
    """x more than once on one day: e1 twice on day 1, e2 once on two days, e3 three times on day 3,
    e4 one x and one y on day 1."""
    return [
        row("e1", 1, x, a),
        row("e1", 1, x, a),
        row("e2", 1, x, a),
        row("e2", 2, x, a),
        *(row("e3", 3, x, b) for _ in range(3)),
        row("e4", 1, x, b),
        row("e4", 1, y, b),
    ]


def _quantity(x: str, y: str, a: str, b: str) -> list[dict]:
    """Units of x at entities with at least two y."""
    return [
        row("e1", 1, y, a, units=1),
        row("e1", 2, y, a, units=1),
        row("e1", 3, x, a, units=5),
        row("e1", 4, x, b, units=7),
        row("e2", 1, y, a, units=1),
        row("e2", 2, x, a, units=9),
        *(row("e3", d, y, b, units=2) for d in (1, 2, 3)),
        row("e3", 4, x, b, units=4),
    ]


def _peak(x: str, y: str, a: str, b: str) -> list[dict]:
    """Events per day: day 1 has 2 at e1 (area a) and 2 at e2 (area b); day 2 has 3 at e1."""
    return [
        row("e1", 1, x, a),
        row("e1", 1, y, a),
        row("e2", 1, x, b),
        row("e2", 1, x, b),
        *(row("e1", 2, y, a) for _ in range(3)),
    ]


def _more(x: str, y: str, a: str, b: str) -> list[dict]:
    """More x than y: e1 2x 1y, e2 1x 2y, e3 1x, e4 1x 1y."""
    return [
        row("e1", 1, x, a),
        row("e1", 2, x, a),
        row("e1", 3, y, a),
        row("e2", 1, x, a),
        row("e2", 2, y, a),
        row("e2", 3, y, a),
        row("e3", 1, x, b),
        row("e4", 1, x, b),
        row("e4", 2, y, b),
    ]


def _signed(x: str, y: str, a: str, b: str) -> list[dict]:
    """Signed amount of x at area a, at entities with at least two y."""
    return [
        row("e1", 1, y, a),
        row("e1", 2, y, a),
        row("e1", 3, x, a, cents=-300),
        row("e1", 4, x, a, cents=100),
        row("e1", 5, x, b, cents=50),
        row("e2", 1, y, a),
        row("e2", 2, x, a, cents=999),
        *(row("e3", d, y, a, cents=7) for d in (1, 2, 3)),
        row("e3", 4, x, a, cents=40),
    ]


def _window(x: str, y: str, a: str, b: str) -> list[dict]:
    """x within 1 to 14 days after the entity's first y, both ends included."""
    return [
        row("e1", 10, y, a),
        row("e1", 11, x, a),  # 1 day after
        row("e2", 10, y, a),
        row("e2", 24, x, a),  # 14 days after
        row("e3", 10, y, b),
        row("e3", 25, x, b),  # 15 days after
        row("e4", 10, y, b),
        row("e4", 10, x, b),  # the same day
        row("e5", 10, y, a),
        row("e5", 5, x, a),  # before
        row("e6", 1, y, b),
        row("e6", 20, y, b),
        row("e6", 30, x, b),  # 29 days after the first, 10 after the last
    ]


def _count(rows: list[dict], e: str, s: str, **kw) -> int:
    return sum(
        1 for x in rows if x["entity"] == e and x["status"] == s and all(x[k] == v for k, v in kw.items())
    )


def _entities(rows: list[dict]) -> list[str]:
    return sorted({x["entity"] for x in rows})


def _truths(cat: str, rows: list[dict], x: str, y: str, a: str) -> dict[str, int]:
    """The right number ("right") and plausible wrong ones of a category, computed directly."""
    es = _entities(rows)
    if cat == "threshold":
        return dict(
            right=sum(_count(rows, e, x) > 3 for e in es),
            at_least=sum(_count(rows, e, x) >= 3 for e in es),
            any_state=sum(sum(1 for r in rows if r["entity"] == e) > 3 for e in es),
        )
    if cat == "none_of":
        return dict(
            right=sum(_count(rows, e, x) >= 2 and _count(rows, e, y) == 0 for e in es),
            no_absence=sum(_count(rows, e, x) >= 2 for e in es),
        )
    if cat == "same_day":
        days = {(r["entity"], r["day"]) for r in rows}
        return dict(
            right=len({e for e, d in days if _count(rows, e, x, day=d) > 1}),
            all_time=sum(_count(rows, e, x) > 1 for e in es),
        )
    if cat == "quantity":
        ok = [e for e in es if _count(rows, e, y) >= 2]
        return dict(
            right=sum(r["units"] for r in rows if r["entity"] in ok and r["status"] == x),
            unqualified=sum(r["units"] for r in rows if r["status"] == x),
            every_state=sum(r["units"] for r in rows if r["entity"] in ok),
        )
    if cat == "peak":
        per_day: dict[int, int] = {}
        per_key: dict[tuple, int] = {}
        per_area: dict[tuple, int] = {}
        for r in rows:
            per_day[r["day"]] = per_day.get(r["day"], 0) + 1
            per_key[(r["entity"], r["day"])] = per_key.get((r["entity"], r["day"]), 0) + 1
            per_area[(r["area"], r["day"])] = per_area.get((r["area"], r["day"]), 0) + 1
        return dict(
            right=max(per_day.values()), per_entity=max(per_key.values()), per_area=max(per_area.values())
        )
    if cat == "more":
        return dict(
            right=sum(_count(rows, e, x) > _count(rows, e, y) for e in es),
            at_least=sum(_count(rows, e, x) >= _count(rows, e, y) for e in es),
            reversed=sum(_count(rows, e, y) > _count(rows, e, x) for e in es),
        )
    if cat == "signed":
        ok = [e for e in es if _count(rows, e, y) >= 2]
        return dict(
            right=sum(r["cents"] for r in rows if r["entity"] in ok and r["status"] == x and r["area"] == a),
            any_area=sum(r["cents"] for r in rows if r["entity"] in ok and r["status"] == x),
            unqualified=sum(r["cents"] for r in rows if r["status"] == x and r["area"] == a),
            positive=sum(
                max(r["cents"], 0) for r in rows if r["entity"] in ok and r["status"] == x and r["area"] == a
            ),
        )
    assert cat == "window"

    def after(e: str, lo: int, hi: int, last: bool = False) -> bool:
        anchors = [r["day"] for r in rows if r["entity"] == e and r["status"] == y]
        if not anchors:
            return False
        anchor = max(anchors) if last else min(anchors)
        return any(lo <= r["day"] - anchor <= hi for r in rows if r["entity"] == e and r["status"] == x)

    return dict(
        right=sum(after(e, 1, 14) for e in es),
        exclusive=sum(after(e, 2, 13) for e in es),
        from_zero=sum(after(e, 0, 14) for e in es),
        last_anchor=sum(after(e, 1, 14, last=True) for e in es),
    )


_ROWS = dict(
    threshold=_threshold,
    none_of=_none_of,
    same_day=_same_day,
    quantity=_quantity,
    peak=_peak,
    more=_more,
    signed=_signed,
    window=_window,
)

# (category, x, y, a, b, wordings) per release.
_FERRY_CASES = (
    (
        "threshold",
        "D",
        "T",
        "Northgate",
        "Southgate",
        (
            "How many vessels had more than three Delayed crossings?",
            "For how many vessels were there more than three Delayed crossings?",
            "How many vessels had a Delayed crossing recorded more than three times?",
            "How many vessels had more than three Delayed crossings in total?",
        ),
    ),
    (
        "none_of",
        "C",
        "V",
        "Northgate",
        "Southgate",
        (
            "How many vessels had at least two Cancelled crossings and no Diverted crossings?",
            "On how many vessels were there at least two Cancelled crossings but no Diverted crossing at "
            "all?",
            "How many vessels had two or more crossings Cancelled and none Diverted?",
            "How many vessels recorded at least two Cancelled crossings, counting only vessels that never "
            "had a "
            "Diverted crossing?",
        ),
    ),
    (
        "same_day",
        "D",
        "T",
        "Northgate",
        "Southgate",
        (
            "How many vessels had more than one Delayed crossing on the same day?",
            "On how many vessels did a Delayed crossing happen more than once on a single day?",
            "At how many vessels was a Delayed crossing recorded twice or more on one calendar day?",
            "How many vessels had two or more Delayed crossings on any single day (at least once)?",
        ),
    ),
    (
        "quantity",
        "T",
        "W",
        "Northgate",
        "Southgate",
        (
            "What is the total passenger count of On time crossings at vessels that had at least two Weather "
            "hold crossings?",
            "What is the total number of passengers on On time crossings, counting only vessels that had at "
            "least two Weather hold crossings?",
            "Considering only vessels with at least two Weather hold crossings, what is the total passenger "
            "count of their On time crossings?",
            "For vessels that had at least two Weather hold crossings, what is the total passenger count of "
            "On "
            "time crossings (summed across those vessels)?",
        ),
    ),
    (
        "peak",
        "T",
        "D",
        "Northgate",
        "Southgate",
        (
            "What is the highest number of crossings recorded on a single day across all piers?",
            "What is the highest number of crossings recorded on any one day across the whole fleet?",
            "What was the largest number of crossings on any single calendar day, fleet-wide?",
            "Across all vessels and piers, what is the highest number of crossings recorded on a single day?",
        ),
    ),
    (
        "more",
        "D",
        "T",
        "Northgate",
        "Southgate",
        (
            "How many vessels had more Delayed crossings than On time crossings?",
            "For how many vessels did the number of Delayed crossings exceed the number of On time "
            "crossings?",
            "How many vessels recorded more Delayed than On time crossings?",
            "How many vessels had more Delayed crossings than On time crossings overall?",
        ),
    ),
    (
        "signed",
        "C",
        "V",
        "Northgate",
        "Southgate",
        (
            "What is the total fare of Cancelled crossings at Northgate at vessels that had at least two "
            "Diverted crossings?",
            "What is the net total of fares in cents for Cancelled crossings at Northgate, counting only "
            "vessels with at least two Diverted crossings?",
            "For vessels with at least two Diverted crossings, what is the total fare, including refunds as "
            "negative amounts, of their Cancelled crossings at Northgate?",
            "What is the total fare of Cancelled crossings at Northgate (in cents, with refunds "
            "subtracting), "
            "limited to vessels that had at least two Diverted crossings?",
        ),
    ),
    (
        "window",
        "W",
        "D",
        "Northgate",
        "Southgate",
        (
            "How many vessels had a Weather hold crossing between 1 and 14 days after their first Delayed "
            "crossing?",
            "On how many vessels did a Weather hold crossing take place between 1 and 14 days after that "
            "vessel's first Delayed crossing, counting both the 1st and the 14th day?",
            "At how many vessels was a Weather hold crossing recorded within 1 to 14 days of their first "
            "Delayed crossing, both ends included?",
            "How many vessels had a Weather hold crossing from 1 to 14 days after their earliest Delayed "
            "crossing, inclusive?",
        ),
    ),
)
_LAB_CASES = (
    (
        "threshold",
        "R",
        "N",
        "Alder",
        "Birch",
        (
            "How many clinics recorded more than three Rejected tests?",
            "At how many clinics were more than three tests Rejected?",
            "In how many clinics did a Rejected test occur more than three times?",
            "How many clinics had more than three Rejected tests across the whole network?",
        ),
    ),
    (
        "none_of",
        "A",
        "K",
        "Alder",
        "Birch",
        (
            "How many clinics recorded at least two Abnormal tests and no Clotted tests?",
            "How many clinics had at least two Abnormal tests without any Clotted test?",
            "At how many clinics were there two or more Abnormal tests and no Clotted test whatsoever?",
            "Among clinics with no Clotted tests, how many recorded at least two Abnormal tests?",
        ),
    ),
    (
        "same_day",
        "H",
        "N",
        "Alder",
        "Birch",
        (
            "How many clinics had more than one Haemolysed test on a single day?",
            "At how many clinics did a Haemolysed test happen more than once on the same calendar day?",
            "In how many clinics were there at least two Haemolysed tests on one day?",
            "How many clinics recorded a Haemolysed test on a single day more than once?",
        ),
    ),
    (
        "quantity",
        "N",
        "R",
        "Alder",
        "Birch",
        (
            "What is the total sample count of Normal tests at clinics that recorded at least two Rejected "
            "tests?",
            "What is the total number of samples from Normal tests, restricted to clinics that had at least "
            "two "
            "Rejected tests?",
            "For clinics with at least two Rejected tests, what is the total sample count of Normal tests?",
            "What is the total sample count of Normal tests (summed over all such tests), counting only "
            "clinics "
            "with at least two Rejected tests?",
        ),
    ),
    (
        "peak",
        "N",
        "A",
        "Alder",
        "Birch",
        (
            "What is the highest number of tests recorded on any one day across all clinics?",
            "What was the peak number of tests on a single calendar day across the entire network?",
            "What is the highest daily number of tests, network-wide?",
            "On any single day, what is the largest number of tests recorded overall?",
        ),
    ),
    (
        "more",
        "A",
        "N",
        "Alder",
        "Birch",
        (
            "How many clinics had more Abnormal tests than Normal tests?",
            "In how many clinics did Abnormal tests outnumber Normal tests?",
            "How many clinics recorded more Abnormal than Normal tests in total?",
            "How many clinics had a count of Abnormal tests that exceeded their count of Normal tests?",
        ),
    ),
    (
        "signed",
        "R",
        "K",
        "Birch",
        "Alder",
        (
            "What is the total fee of Rejected tests at Birch at clinics that recorded at least two Clotted "
            "tests?",
            "What is the net total of fees for Rejected tests at Birch, considering only clinics with at "
            "least "
            "two Clotted tests?",
            "What is the total fee, net of credits, of Rejected tests at Birch at clinics that had at least "
            "two "
            "Clotted tests?",
            "Restricted to clinics with at least two Clotted tests, what is the total fee in cents of "
            "Rejected "
            "tests at Birch, with negative amounts included?",
        ),
    ),
    (
        "window",
        "A",
        "R",
        "Alder",
        "Birch",
        (
            "How many clinics recorded an Abnormal test between 1 and 14 days after their first Rejected "
            "test?",
            "At how many clinics did an Abnormal test take place between 1 and 14 days after that clinic's "
            "first Rejected test, counting both the 1st and the 14th day as inside the window?",
            "In how many clinics was an Abnormal test recorded between 1 and 14 calendar days after the "
            "clinic's first Rejected test, inclusive?",
            "How many clinics had an Abnormal test 1 to 14 days after their first Rejected test, both "
            "endpoints "
            "included?",
        ),
    ),
)
RELEASES = dict(ferry=(FERRY, _FERRY_CASES), lab=(LAB, _LAB_CASES))
CASES = [
    (name, cat, x, y, a, b, q)
    for name, (_, cases) in RELEASES.items()
    for cat, x, y, a, b, wordings in cases
    for q in wordings
]


def _run(plan: dict, rows: list[dict]) -> int:
    """The plan's number over the rows, with its leading per-row and per-entity windows and row
    definitions computed first (span_eval reads the rest)."""
    rows = [dict(x) for x in rows]
    steps = list(plan["steps"])
    while steps and steps[0][0] in ("window", "derive"):
        step = steps.pop(0)
        if step[0] == "derive":
            for x in rows:
                for name, (_, pred, yes, no) in step[1].items():
                    pick = yes if holds(pred, x) else no
                    x[name] = x[pick] if isinstance(pick, str) else pick
            continue
        keys, specs = step[1], step[2]
        for name, (kind, inner) in specs.items():
            groups: dict[tuple, list[dict]] = {}
            for x in rows:
                groups.setdefault(tuple(x[k] for k in keys), []).append(x)
            for members in groups.values():
                assert kind in ("min", "max") and inner[0] == "if"
                picked = [x[inner[2]] for x in members if holds(inner[1], x)]
                value = (min(picked) if kind == "min" else max(picked)) if picked else None
                for x in members:
                    x[name] = value
    rows = [x for x in rows if all(v is not None for v in x.values())]
    if plan["result"] == ["distinct", "entity"] and not any(s[0] == "group" for s in steps):
        # Row filters only: the entities that keep a row.
        for s in steps:
            assert s[0] == "filter"
            rows = [x for x in rows if holds(s[1], x)]
        return len({x["entity"] for x in rows})
    return evaluate(dict(plan, steps=steps), rows)


def _outcome(r, cat: str, x: str, y: str, a: str, b: str, q: str) -> str:
    """'exact' when public options are reached and every admitted plan gives the right number,
    'refused' when no calculation is admitted, 'wrong' otherwise."""
    rows = _ROWS[cat](x, y, a, b)
    right = _truths(cat, rows, x, y, a)["right"]
    plans = _admitted(q, r)
    if not plans:
        return "refused"
    return "exact" if all(_run(p, rows) == right for p in plans) else "wrong"


def _missing(q: str, r) -> list[str]:
    names: list[str] = []
    for branch in span_path.request(q, r)["response_schema"]["oneOf"]:
        spec = branch.get("properties", {}).get("missing")
        if isinstance(spec, dict):
            names += list(spec.get("enum", []))
    return names


@pytest.mark.parametrize("name,cat,x,y,a,b", sorted({c[:6] for c in CASES}))
def test_the_directed_rows_separate_the_readings(name, cat, x, y, a, b):
    rows = _ROWS[cat](x, y, a, b)
    truths = _truths(cat, rows, x, y, a)
    right = truths.pop("right")
    assert truths and all(v != right for v in truths.values()), truths


@pytest.mark.parametrize("name,cat,x,y,a,b,q", CASES)
def test_a_wording_is_exact_or_refused_and_never_names_a_non_fact(name, cat, x, y, a, b, q):
    r = RELEASES[name][0]
    assert _outcome(r, cat, x, y, a, b, q) in ("exact", "refused")
    # The wordings name only data the release holds: no missing fact may be offered.
    assert _missing(q, r) == []


def reach() -> dict[tuple[str, str], dict[str, int]]:
    """The outcome counts per release and category."""
    out: dict[tuple[str, str], dict[str, int]] = {}
    for name, cat, x, y, a, b, q in CASES:
        counts = out.setdefault((name, cat), dict(wordings=0, exact=0, refused=0, wrong=0))
        counts["wordings"] += 1
        counts[_outcome(RELEASES[name][0], cat, x, y, a, b, q)] += 1
    return out


def test_every_category_has_four_wordings_per_release_and_no_wrong_number():
    found = reach()
    assert len(found) == 16
    assert all(c["wordings"] >= 4 and c["wrong"] == 0 for c in found.values()), found
