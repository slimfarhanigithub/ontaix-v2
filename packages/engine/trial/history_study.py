"""Paired history experiment. Request assembly uses physical descriptions and metadata only."""

from __future__ import annotations

import json

from trial import suggestion_catalog as catalog
from trial import suggestion_protocol as protocol
from trial.suggestion_catalog import Scope, check, compact, digest
from trial.suggestion_study import Review, audit_records, summarize

ROOT = catalog.ROOT.parent / "source-history"
SCHEMAS = "39d21065c553a87223f43cbe730d23b89a346777262eb072ca384971736df5dd"
HISTORY = "ab1852d11833a1f2853e8eafa86b95ed588d92fda823c034b35bc33e9e036cbe"
PLAN = "e14adb8210c3c8c1e4f4b37210d569c701e3e2d9bff463e0bb4a99803dfd40ac"


def verified(file: str, expected: str) -> list:
    text = (ROOT / file).read_text(encoding="utf-8")
    check(digest(text) == expected)
    return json.loads(text)


def measure() -> dict[tuple[str, bool], Scope]:
    check(digest((ROOT / "protocol.md").read_text(encoding="utf-8")) == PLAN)
    return catalog.measure_catalog(verified("catalogs.json", SCHEMAS))


def schedule(scopes: dict[tuple[str, bool], Scope]) -> list[dict]:
    history = {}
    for domain, table, owner, producer, count in verified("history.json", HISTORY):
        readers = "unknown" if count is None else str(count)
        history[domain, table] = (
            f" | owner {owner or 'unknown'} | producer {producer or 'unknown'}"
            f" | distinct readers in 30 days {readers}"
        )
    check(len(history) == 96)
    jobs = []
    for i, job in enumerate(catalog.schedule(scopes)):
        domain = job["domain"]
        tables = scopes[domain, job["reverse"]].tables
        docs = [t.line + history[domain, t.name] for t in tables]
        plain = dict(job, history=False)
        rich = dict(job, history=True, documents=docs, scope_sha256=digest(compact(docs)))
        jobs.extend((rich, plain) if i % 2 else (plain, rich))
    return jobs


PROMPTS = "7a08ac52f012d990042fe26cfdd5fc19a8343114181891424d75642b6cb0d216"


def render(jobs: list[dict]) -> list[dict]:
    check(len(jobs) == 72)
    bodies = protocol.render_templates(jobs)
    protocol.verify_context(jobs, bodies, PROMPTS, 7000)
    return bodies


# Open the sealed judgment files only for offline evaluation.
PAIRS = [
    "a358642224845c58cac63ad787ab819bd0037c95ef912de4f66cede80d851caa",
    "bb406e8a07085fd3e8a63a73ae3bf05c5486d86e4b1ef56d73769f90ae3bae53",
    "a29368acb00877a1233c5914742314c99d8d4013e87caef3209f691a5bef7eea",
]
JUDGMENTS = "53490dec9ae40c33331ada0762c2719e5e01012a687be5edcb272356a6927bab"
CALLS = "eeefd3178018f72422296a2e6022ebb7b2ab50f6289e4d30baa847ecbc4b96cc"
PROMPT_ORDER = "ac8398a5cf0678327ffd059eb36ae33310317aee198705fa36b69e65a65e9688"


def labels() -> dict[tuple[str, str], int]:
    physical = {(s[0], s[1]): s for s in verified("catalogs.json", SCHEMAS)}
    history = {(h[0], h[1]): h[2:] for h in verified("history.json", HISTORY)}
    judgments = verified("labels.json", JUDGMENTS)
    check(len(physical) == len(history) == len(judgments) == 96 and physical.keys() == history.keys())
    truth = {}
    for i, expected in enumerate(PAIRS):
        original = []
        for d, t, label, reason in judgments[32 * i : 32 * (i + 1)]:
            check((d, t) in physical and type(label) is int and label in (0, 1))
            original.append([*physical[d, t], *history[d, t], label, reason])
            truth[d, t] = label
        check(digest(compact(original)) == expected)
    check(truth.keys() == physical.keys())
    return truth


def load_calls() -> list[dict]:
    return verified("calls.json", CALLS)


def audit(scopes: dict[tuple[str, bool], Scope], events: list[dict]) -> dict[bool, list[Review]]:
    jobs = schedule(scopes)
    check(len(jobs) == 72 and len(events) == 156)
    check(digest((ROOT / "protocol.md").read_text(encoding="utf-8")) == PLAN)
    rows = audit_records(scopes, events, jobs, verified("catalogs.json", SCHEMAS), labels(), PROMPT_ORDER)
    check(sum(r.cost for r in rows) < 3.00 and compact(events) == compact(load_calls()))
    # Both summaries use the same twelve native control observations.
    return {
        flag: rows[:12] + [row for job, row in zip(jobs, rows[12:], strict=True) if job["history"] is flag]
        for flag in (False, True)
    }


def summary(sets: dict[bool, list[Review]]) -> dict:
    truth = labels()
    missing = {(d, t) for d, t, _, _, n in verified("history.json", HISTORY) if n is None}
    result = {}
    for flag in (False, True):
        groups = sets[flag]
        report = summarize(groups, truth)
        for arm, values in report.items():
            group = [r for r in groups if r.arm == arm]
            selected = [(r.domain, t) for r in group for t in r.hits]
            values.update(
                unknown_hits=sum(t in missing for t in selected),
                distinct_unknown=len(missing.intersection(selected)),
                distinct_empty=len({(r.domain, t) for r in group for t in r.empty_hits}),
                orders=[sum(len(r.hits) for r in group if r.reverse == b) for b in (False, True)],
            )
        result["history" if flag else "schema"] = report
    comparison = {}
    for arm in catalog.ARMS:
        before, after = result["schema"][arm], result["history"][arm]
        old, new = ([r for r in sets[b] if r.arm == arm] for b in (False, True))
        changed = changes(old, new)
        gates = dict(
            both_orders=all(b > a for a, b in zip(before["orders"], after["orders"], strict=True)),
            domains=all(sum(after["hits"][d]) >= sum(h) for d, h in before["hits"].items()),
            incorrect=changed["added_wrong"] == 0,
            empty=changed["lost_empty"] == [],
            unknown=after["unknown_hits"] >= before["unknown_hits"],
        )
        comparison[arm] = dict(**changed, checks=gates, advance=all(gates.values()))
    result["comparison"] = comparison
    return result


def changes(old: list[Review], new: list[Review]) -> dict:
    def hits(rows: list[Review]) -> set[tuple[str, bool, str]]:
        return {(r.domain, r.reverse, t) for r in rows for t in r.hits}

    def empty(rows: list[Review]) -> set[tuple[str, str]]:
        return {(r.domain, t) for r in rows for t in r.empty_hits}

    def wrong(rows: list[Review]) -> set[tuple[str, bool, str]]:
        return {(r.domain, r.reverse, t) for r in rows for t in r.wrong}

    return dict(
        gained=len(hits(new) - hits(old)),
        lost=len(hits(old) - hits(new)),
        added_wrong=len(wrong(new) - wrong(old)),
        removed_wrong=len(wrong(old) - wrong(new)),
        lost_empty=sorted(empty(old) - empty(new)),
    )


def check_transports() -> None:
    jobs = schedule(measure())
    prompts = render(jobs)
    check([digest(compact(p)) for p in prompts] == [r["prompt_sha256"] for r in load_calls()[12::2]])
    protocol.verify_mappings(jobs, prompts)


if __name__ == "__main__":
    print(compact(summary(audit(measure(), load_calls()))))
