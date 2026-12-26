"""Offline checks for the six-place review comparison on synthetic catalogs."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from math import ceil
from statistics import median

from trial.suggestion_catalog import (
    ARMS,
    ROOT,
    SCHEMAS,
    Scope,
    check,
    compact,
    digest,
    measure,
    schedule,
    verified,
)


def require_order(arm: str, ids: object) -> None:
    check(arm in ARMS)
    if not isinstance(ids, list) or not all(type(v) is int and 0 <= v < 16 for v in ids):
        raise ValueError("Invalid catalog ranking.")
    check(len(ids) == len(set(ids)) and (arm == "llamaindex" or len(ids) == 16))


def score(ids: Sequence[int], wanted: set[int], empty: set[int], k: int) -> tuple[int, int, int, int, int]:
    chosen = set(ids[:k])
    check(len(chosen) == len(ids[:k]))
    return (
        len(chosen & wanted),
        len(chosen - wanted),
        len(wanted - chosen),
        k - len(chosen),
        len(chosen & wanted & empty),
    )


PROTOCOL = "f821873b5129ae9677d998e462132bd62faf8c0b82455f71a438de7f64506822"
PAIRS = [
    "7874b5a7e214441f6848337aaf7f59772301ecc8aa23d343e98f9204a0864a7d",
    "d4fdfacb6e2c7c19adba8cea5efeb9a109de558cb184394baed1f53f7601ece0",
    "5fa9ecfa97cd4eee4eeef697b9c7cba9114554f01f07275e1f03b27cb2a055f0",
]
JUDGMENTS = "d439a4318c2f277d82391c366258ec6679c8d302b8d5227ac16ea2fb4e323aad"
CALLS = "aa0c28cf9512fbc3f57ae18cfb9c90438a77d77a11f70eb456e87bd7feea2a65"
PROMPT_ORDER = "35ff027608fb5eb98fb1631a8fe1fa144cfa77cfd61e9d7ad6143b27900262e6"
MODEL = "gpt-6-sol-2026-09-22"
ARMS_WITH_NATIVE = ("native", *ARMS)


def labels() -> dict[tuple[str, str], int]:
    physical = {(s[0], s[1]): s for s in verified("catalogs.json", SCHEMAS)}
    judgments = verified("labels.json", JUDGMENTS)
    check(len(physical) == len(judgments) == 96)
    result = {}
    for i, expected in enumerate(PAIRS):
        original = []
        for domain, name, label, reason in judgments[32 * i : 32 * (i + 1)]:
            check((domain, name) in physical and type(label) is int and label in (0, 1))
            original.append([*physical[domain, name], label, reason])
            result[domain, name] = label
        check(digest(compact(original)) == expected)
    check(set(result) == set(physical))
    return result


@dataclass(frozen=True)
class Review:
    domain: str
    arm: str
    reverse: bool
    table_names: tuple[str, ...]
    hits: tuple[str, ...]
    wrong: tuple[str, ...]
    missed: tuple[str, ...]
    empty_hits: tuple[str, ...]
    ns: int
    cost: float
    failed: bool


def _review(scope: Scope, job: dict, event: dict, truth: dict[tuple[str, str], int], cost: float) -> Review:
    domain = job["domain"]
    wanted = {i for i, t in enumerate(scope.tables) if truth[domain, t.name]}
    empty = {i for i, t in enumerate(scope.tables) if t.rows == 0}
    ids = event["ids"]

    def names(group: Sequence[int]) -> tuple[str, ...]:
        return tuple(scope.tables[i].name for i in group)

    selected = ids[:6]
    hits = [i for i in selected if i in wanted]
    wrong = [i for i in selected if i not in wanted]
    missed = sorted(wanted - set(selected))
    empty_hits = [i for i in hits if i in empty]
    check(
        score(ids, wanted, empty, 6)
        == (len(hits), len(wrong), len(missed), 6 - len(selected), len(empty_hits))
    )
    check(type(event["ns"]) is int and event["ns"] > 0)
    return Review(
        domain,
        job["arm"],
        job["reverse"],
        names(ids),
        names(hits),
        names(wrong),
        names(missed),
        names(empty_hits),
        event["ns"],
        cost,
        event.get("failed", False),
    )


def load_calls() -> list[dict]:
    return verified("calls.json", CALLS)


def _cost(event: dict, index: int) -> float:
    check(set(event) == set("index action ns status model input cached output ids failed".split()))
    check(type(event["index"]) is int and event["index"] == index and event["action"] == "end")
    check(event["model"] == MODEL and type(event["status"]) is int and event["status"] == 200)
    check(type(event["failed"]) is bool)
    i, c, o = (event[k] for k in ("input", "cached", "output"))
    check(all(type(n) is int for n in (i, c, o)) and 0 <= c <= i <= 12000 and i > 0 and 0 <= o <= 800)
    return ((i - c) * 2.187685 + c * 0.218769 + o * 10.938426) / 1e6


def audit(scopes: dict[tuple[str, bool], Scope], events: list[dict]) -> list[Review]:
    rows = audit_records(
        scopes, events, schedule(scopes), verified("catalogs.json", SCHEMAS), labels(), PROMPT_ORDER
    )
    check(sum(r.cost for r in rows) < 1.50)
    check(compact(events) == compact(load_calls()))
    check(digest((ROOT / "protocol.md").read_text(encoding="utf-8")) == PROTOCOL)
    return rows


def audit_records(
    scopes: dict[tuple[str, bool], Scope],
    events: list[dict],
    jobs: list[dict],
    physical: list,
    truth: dict[tuple[str, str], int],
    prompt_order: str,
) -> list[Review]:
    check(len(events) == 12 + 2 * len(jobs) and len(scopes) == 12)
    rows = []
    for index, ((domain, reverse), scope) in enumerate(scopes.items()):
        expected = [(s[1], s[2]) for s in physical if s[0] == domain]
        if reverse:
            expected.reverse()
        check(len(expected) == 16 and compact([(t.name, t.rows) for t in scope.tables]) == compact(expected))
        event = events[index]
        check(set(event) == set("domain reverse arm ns sql ids scope_sha256".split()))
        check(event["domain"] == domain and event["reverse"] is reverse and event["arm"] == "native")
        check(type(event["sql"]) is int and event["sql"] == scope.sql_count == 32)
        check(event["scope_sha256"] == digest(compact(scope.descriptions)))
        check(compact(event["ids"]) == compact(scope.native))
        rows.append(_review(scope, event, event, truth, 0))
    hashes = []
    previous = None
    for index, job in enumerate(jobs):
        start, end = events[12 + 2 * index : 14 + 2 * index]
        keys = set("index action arm domain reverse scope_sha256 prompt_sha256 at".split())
        if "history" in job:
            keys.add("history")
            check(start.get("history") is job["history"])
        check(set(start) == keys)
        check(type(start["index"]) is int and start["index"] == index and start["action"] == "start")
        check(start["reverse"] is job["reverse"])
        check(all(start[k] == job[k] for k in ("arm", "domain", "scope_sha256")))
        stamp = datetime.fromisoformat(start["at"])
        check(stamp.tzinfo == UTC and (previous is None or stamp > previous))
        previous = stamp
        hashes.append(start["prompt_sha256"])
        cost = _cost(end, index)
        if end["failed"]:
            check(end["ids"] == [])
        else:
            require_order(job["arm"], end["ids"])
        rows.append(_review(scopes[job["domain"], job["reverse"]], job, end, truth, cost))
    check(digest(compact(hashes)) == prompt_order)
    return rows


def summary(rows: list[Review]) -> dict[str, dict]:
    return summarize(rows, labels())


def summarize(rows: list[Review], truth: dict[tuple[str, str], int]) -> dict[str, dict]:
    result = {}
    domains = sorted({d for d, _ in truth})
    for arm in ARMS_WITH_NATIVE:
        group = [r for r in rows if r.arm == arm]
        check(len(group) == 12)
        orders = [
            {(r.domain, name) for r in group if r.reverse == b for name in r.table_names[:6]}
            for b in (False, True)
        ]
        common = orders[0] & orders[1]
        times = sorted(r.ns / 1e6 for r in group)
        hits = {
            d: [sum(len(r.hits) for r in group if r.domain == d and r.reverse == b) for b in (False, True)]
            for d in domains
        }
        result[arm] = dict(
            hits=hits,
            sensitivity={
                k: sum(truth[r.domain, name] for r in group for name in r.table_names[:k]) for k in (4, 6, 8)
            },
            incorrect=sum(len(r.wrong) for r in group),
            missed=sum(len(r.missed) for r in group),
            vacant=sum(max(0, 6 - len(r.table_names)) for r in group),
            empty_hits=sum(len(r.empty_hits) for r in group),
            distinct_hits=sum(truth[t] for t in orders[0] | orders[1]),
            repeated_hits=sum(truth[t] for t in common),
            repeated_places=len(common),
            failed=sum(r.failed for r in group),
            median_ms=round(median(times), 2),
            p95_ms=round(times[ceil(0.95 * len(times)) - 1], 2),
            eur=round(sum(r.cost for r in group), 6),
        )
    return result


def main() -> None:
    scopes = measure()
    rows = audit(scopes, load_calls())
    print(compact(summary(rows)))


if __name__ == "__main__":
    main()
