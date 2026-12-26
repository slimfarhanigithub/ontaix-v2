"""Cross-study summary of the original, digest-checked first-pass labels. Offline only."""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from dataclasses import dataclass
from math import ceil
from statistics import median

from trial import (
    aggregate_holdout,
    definition_comparison,
    event_comparison,
    inspection_holdout,
    mark_comparison,
    mark_holdout,
    market_confirm,
    market_factory,
    market_library,
    paired_benchmark,
    parcel_comparison,
    parcel_holdout,
    press_comparison,
    press_holdout,
    press_release,
    rental_comparison,
    rental_holdout,
    repair_holdout,
    route_comparison,
    route_holdout,
    visit_holdout,
)
from trial.evidence_json import read_object

PATHS = ("native", "langchain", "llamaindex")
SETS: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "confirmation": (market_confirm.QUESTIONS, market_confirm.GAPS),
    "library": (market_library.QUESTIONS, market_library.GAPS),
    "manufacturing": (market_factory.QUESTIONS, market_factory.GAPS),
    "aggregates": (aggregate_holdout.QUESTIONS, aggregate_holdout.GAPS),
    "visits": (visit_holdout.QUESTIONS, visit_holdout.GAPS),
    "parcels": (parcel_holdout.QUESTIONS, parcel_holdout.GAPS),
    "repairs": (repair_holdout.QUESTIONS, repair_holdout.GAPS),
    "inspections": (inspection_holdout.QUESTIONS, inspection_holdout.GAPS),
    "rentals": (rental_holdout.QUESTIONS, rental_holdout.GAPS),
    "press": (press_holdout.QUESTIONS, press_release.gaps("native")),
    "marks": (mark_holdout.QUESTIONS, mark_holdout.GAPS),
    "fares": (route_holdout.QUESTIONS, route_holdout.GAPS),
}
GAPS = {(name, q) for name, (_, gaps) in SETS.items() for q in gaps}
REPLACED = {"rentals", "press", "marks"}
# Each of these historical wrong_value records represents the wrong shape, not a figure.
SHAPES = {("manufacturing", "final", "A10"), ("manufacturing", "langchain", "A09")}
Rows = dict[tuple[str, str], dict]


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent first-pass comparison.")


def _machine(name: str, digest: str) -> list[dict]:
    raw = (paired_benchmark.ROOT / f"{name}.json").read_text(encoding="utf-8")
    _check(hashlib.sha256(raw.encode()).hexdigest() == digest)
    return read_object(name, raw)["rows"]


def _archives() -> Iterator[tuple[str, list[dict]]]:
    initial = paired_benchmark.load()
    yield "confirmation", initial["confirmation"]
    yield "library", initial["library"]
    yield (
        "manufacturing",
        _machine("manufacturing", "48504a9b9dc39d0de0d780e4cb5d39ef79a027660681fd7baec4e22e20b8e184"),
    )
    yield (
        "aggregates",
        _machine("aggregates", "dce11eecee3df3c139416248cbdab1a08298989b53ded5d79059ac02d9bda76a"),
    )
    yield "visits", event_comparison.load()["visits"]["rows"]
    yield "parcels", parcel_comparison.load()["first"]
    for name in ("repairs", "inspections"):
        yield name, definition_comparison.load(name)["rows"]
    yield "rentals", rental_comparison.load()["observations"]
    yield "press", press_comparison.load()["observations"]
    yield "marks", mark_comparison.load()["observations"]
    yield "fares", route_comparison.load()["observations"]


def pairs(name: str, rows: list[dict], *, bound: bool) -> dict[str, Rows]:
    """Take one recorded pass, with the same treatment and released questions on every path."""
    suffix = {"repairs": "_glossary", "inspections": "_linked"}.get(name, "")
    if bound and name in REPLACED:
        suffix = "_bound"
    arms = {path: path + suffix for path in PATHS}
    if name in ("confirmation", "library"):
        arms["native"] = "revised"
    elif name in ("manufacturing", "aggregates", "visits", "parcels"):
        arms["native"] = "final"
    turn = "forward" if name in REPLACED or name == "fares" else None
    questions, gaps = SETS[name]
    result: dict[str, Rows] = {}
    for path, arm in arms.items():
        group = [r for r in rows if r["arm"] == arm and r.get("pass") == turn]
        _check(len(group) == len(questions) and {r["id"] for r in group} == set(questions))
        for row in group:
            _check(row["model"] == paired_benchmark.MODEL and row["status"] == 200)
            if row["id"] in gaps:
                _check(row["answers"] == [] and row["verdict"] in ("correct", "wrong_gap"))
        result[path] = {(name, r["id"]): r for r in group}
    return result


def select(*, bound: bool) -> dict[str, Rows]:
    selected: dict[str, Rows] = {path: {} for path in PATHS}
    seen = set()
    for name, rows in _archives():
        _check(name not in seen)
        seen.add(name)
        for path, part in pairs(name, rows, bound=bound).items():
            selected[path].update(part)
    _check(seen == set(SETS))
    return selected


@dataclass(frozen=True)
class Score:
    exact: int
    wrong: int
    shape: int
    false_refusals: int
    blocked: int
    declined: int
    named: int
    guesses: int
    other: int
    median_ms: float
    p95_ms: int
    eur: float


def score(rows: Rows) -> Score:
    """Keep archived gap labels. Count actual SELECT guesses separately from non-SQL text."""
    supported = [r for k, r in rows.items() if k not in GAPS]
    missing = [r for k, r in rows.items() if k in GAPS]
    shape = sum(
        (name, r["arm"], q) in SHAPES and r["verdict"] == "wrong_value" for (name, q), r in rows.items()
    )
    wrong = sum(r["verdict"] == "wrong_value" for r in supported) - shape
    exact = sum(r["verdict"] == "correct" for r in supported)
    false = sum(r["verdict"] == "false_refusal" for r in supported)
    blocked = len(supported) - exact - wrong - shape - false
    declined = sum("gap" in r for r in missing)
    named = sum("gap" in r and r["verdict"] == "correct" for r in missing)
    guesses = sum(r.get("sql", "").lstrip().upper().startswith("SELECT ") for r in missing)
    other = len(missing) - declined - guesses
    times = sorted(r["ms"] for r in rows.values())
    _check(bool(times))
    cost = sum(
        (r["input"] - r["cached"]) * 2.187685 + r["cached"] * 0.218769 + r["output"] * 10.938426
        for r in rows.values()
    )
    return Score(
        exact,
        wrong,
        shape,
        false,
        blocked,
        declined,
        named,
        guesses,
        other,
        median(times),
        times[ceil(0.95 * len(times)) - 1],
        cost / 1_000_000,
    )


def changes(before: Rows, after: Rows) -> tuple[int, int]:
    """Supported answers gained and lost on exactly the same questions."""
    _check(before.keys() == after.keys())
    wins = [
        {k for k, r in rows.items() if k not in GAPS and r["verdict"] == "correct"}
        for rows in (before, after)
    ]
    return len(wins[1] - wins[0]), len(wins[0] - wins[1])


def agreements(chosen: dict[str, Rows]) -> Rows:
    """Compare all three integer answer vectors. Exclude refusals, empty results and missing scalars."""
    _check(set(chosen) == set(PATHS))
    native = chosen["native"]
    _check(all(rows.keys() == native.keys() for rows in chosen.values()))
    result = {}
    for key, row in native.items():
        answers = row["answers"]
        if (
            key in GAPS
            or len(answers) != 3
            or not all(type(a) is int for path in chosen.values() for a in path[key]["answers"])
        ):
            continue
        if all(rows[key]["answers"] == answers for rows in chosen.values()):
            _check(all(rows[key]["verdict"] == row["verdict"] for rows in chosen.values()))
            result[key] = row
    return result


def omit_one(native: Rows, peer: Rows) -> tuple[int, int]:
    """Range of the peer's net gain after leaving out one set at a time."""
    _check(native.keys() == peer.keys())
    diffs = []
    for name in SETS:
        left, right = ({k: r for k, r in rows.items() if k[0] != name} for rows in (native, peer))
        won, lost = changes(left, right)
        diffs.append(won - lost)
    return min(diffs), max(diffs)


def after_rejection(native: Rows, peer: Rows) -> Score:
    """Retrospective overlap on technical rejections. Never use the expected answer to choose a draft."""
    _check(native.keys() == peer.keys())
    return score({k: peer[k] for k, r in native.items() if r.get("failed") == "rejected"})


if __name__ == "__main__":
    baseline = select(bound=False)
    for label, chosen in (("original", baseline), ("verified fields", select(bound=True))):
        print(label, PATHS)
        for name, (qs, gaps) in SETS.items():
            results = [score({k: r for k, r in rows.items() if k[0] == name}) for rows in chosen.values()]
            print(name, len(qs) - len(gaps), "supported, exact", [s.exact for s in results])
        common = agreements(chosen)
        print(
            "Three matching vectors",
            len(common),
            "including these errors",
            [k for k, r in common.items() if r["verdict"] != "correct"],
        )
        for path, records in chosen.items():
            print(path, score(records))
            print("Gains and losses vs original fields", changes(baseline[path], records))
            print("Gains and losses vs native", changes(chosen["native"], records))
            if path != "native":
                print("Net vs native excluding one set", omit_one(chosen["native"], records))
                print("Peer outcomes on native rejections", after_rejection(chosen["native"], records))
