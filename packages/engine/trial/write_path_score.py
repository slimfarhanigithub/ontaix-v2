"""Audit discovery observations with two independently sealed business judgments."""

from __future__ import annotations

import json

from trial import write_paths as paths
from trial.history_study import changes
from trial.suggestion_catalog import Scope, check, compact, digest
from trial.suggestion_study import ARMS_WITH_NATIVE, Review, _review, audit_records, summarize

WORKFLOWS = "f42325e793f6b6c52e9fb2cb52916ffecccf1f19a823067c086bae6947211024"
JUDGMENTS = "a097ad3a8d57ad1b4e1ab7664d372091c4906519eed51b7acb94fc6164abe3b9"
BUSINESS = "ecbbd3437dee1dd169be5a8aff542a6167917c409a7788fc32e312b956206d14"
PACKETS = [
    (
        {"festival", "foundry", "freight"},
        "daea95314ff9ef778b7061957ab5e68acc37276ef4469710f232fd752613d2c1",
        "9d09b7461e343909b8b98f7f03b6f4fec44b7faa8558f50b536f9220cb766a41",
    ),
    (
        {"bakery", "marina", "orchestra"},
        "d821b9881e6231ec8fd3d3f6fbb59aaf60aa5939a4a2adc93952beff8d38b086",
        "989bea4bc11870252395363b66272765b466f633d4eda57d8be44f5d71c2bb47",
    ),
]
RATERS = [
    "d691d91dcf14a34015b71a2e79d359666b8d3f7c616abeb2357613f036a802b1",
    "f4c92d81c79c44a77a711f85782bb98f9465421c31e611b7142dc9c34e9b3075",
]
BLIND = "85879d28dc7c2e75198ecb231bf0551ea6111120cbdc287b367921817506ce0c"
PROMPT_ORDER = "9f7a63735640cd72b8260359c5993e2e385fd583bda4c63c10b90a9a515be928"
CALLS = "4097d082b16094e4a4a02d97adc007256a6e308c6253b58e31a1da067cb2a64e"

type Truth = dict[tuple[str, str], int]
type Scopes = dict[tuple[str, bool], Scope]


def labels() -> tuple[Truth, Truth]:
    schemas = paths.verified("catalogs.json", paths.SCHEMAS)
    workflows = paths.verified("workflows.json", WORKFLOWS)
    judgments = paths.verified("labels.json", JUDGMENTS)
    readers = paths.verified("readers.json", paths.READERS)
    other = paths.verified("business.json", BUSINESS)
    keys = [s[:2] for s in schemas]
    check(len(keys) == 96 and len(set(map(tuple, keys))) == 96)
    for packet in (workflows, judgments, readers, other):
        check([s[:2] for s in packet] == keys)
    for domains, fact, truth in PACKETS:
        original = [[*s, w[2]] for s, w in zip(schemas, workflows, strict=True) if s[0] in domains]
        check(digest(compact(original)) == fact)
        check(digest(compact([j for j in judgments if j[0] in domains])) == truth)
    for i, pin in enumerate(RATERS, 2):
        check(digest(compact([[r[0], r[1], r[i]] for r in readers])) == pin)
    check(digest(compact(other)) == BLIND)
    check(all(type(r[2]) is int and r[2] in (0, 1) for r in judgments + other))
    return {(d, t): v for d, t, v, _ in judgments}, {(d, t): v for d, t, v in other}


def load_calls() -> list[dict]:
    raw = (paths.ROOT / "events.jsonl").read_text(encoding="utf-8")
    check(digest(raw) == CALLS)
    return list(map(json.loads, raw.splitlines()))


def audit(scopes: Scopes, events: list[dict], truth: Truth) -> tuple[list[Review], list[Review]]:
    jobs = paths.schedule(scopes)
    rows = audit_records(
        scopes, events, jobs, paths.verified("catalogs.json", paths.SCHEMAS), truth, PROMPT_ORDER
    )
    check(len(rows) == 84 and sum(r.cost for r in rows) < 3.00 and compact(events) == compact(load_calls()))
    plain = rows[:12]
    extra = []
    evidence = paths.evidence()
    for i, ((domain, reverse), scope) in enumerate(scopes.items()):
        event = events[i]
        check((event["domain"], event["reverse"]) == (domain, reverse))
        ids = paths.tiers([evidence[domain, t.name] for t in scope.tables])
        check(sorted(ids) == list(range(16)))
        # Retain only the measured common profile time. Local sorting was not timed here.
        extra.append(_review(scope, event, dict(event, ids=ids), truth, 0))
    for job, row in zip(jobs, rows[12:], strict=True):
        (extra if job["history"] else plain).append(row)
    return plain, extra


def results(scopes: Scopes, events: list[dict], truth: Truth) -> dict:
    flags = paths.evidence()
    sets = audit(scopes, events, truth)
    result = {}
    for key, rows in zip(("schema", "paths"), sets, strict=True):
        summary = summarize(rows, truth)
        for arm, values in summary.items():
            group = [r for r in rows if r.arm == arm]
            selected = [(r.domain, t) for r in group for t in r.hits]
            values.update(
                orders=[sum(len(r.hits) for r in group if r.reverse == b) for b in (False, True)],
                unknown=sum(flags[k] == "unknown" for k in selected),
                conflict=sum(flags[k] == "conflict" for k in selected),
                distinct_empty=len({(r.domain, t) for r in group for t in r.empty_hits}),
                omitted=sum(16 - len(r.table_names) for r in group),
            )
            if arm == "native" and key == "paths":
                del values["median_ms"], values["p95_ms"]
        result[key] = summary
    comparison = {}
    for arm in ARMS_WITH_NATIVE:
        before, after = result["schema"][arm], result["paths"][arm]
        old, new = ([r for r in rows if r.arm == arm] for rows in sets)
        changed = changes(old, new)
        checks = dict(
            orders=all(b > a for a, b in zip(before["orders"], after["orders"], strict=True)),
            domains=all(sum(after["hits"][d]) >= sum(h) for d, h in before["hits"].items()),
            incorrect=changed["added_wrong"] == 0,
            empty=not changed["lost_empty"],
            unknown=after["unknown"] >= before["unknown"],
            conflict=after["conflict"] >= before["conflict"],
        )
        comparison[arm] = dict(**changed, checks=checks, advance=all(checks.values()))
    result["comparison"] = comparison
    return result


def compare() -> dict:
    scopes = paths.measure()
    events = load_calls()
    reports = {
        k: results(scopes, events, truth) for k, truth in zip(("authors", "blind"), labels(), strict=True)
    }
    return dict(
        reports,
        advance={
            arm: all(r["comparison"][arm]["advance"] for r in reports.values()) for arm in ARMS_WITH_NATIVE
        },
    )


def check_transports() -> None:
    jobs = paths.schedule(paths.measure())
    prompts = paths.render(jobs)
    check([digest(compact(p)) for p in prompts] == [r["prompt_sha256"] for r in load_calls()[12::2]])
    paths.protocol.verify_mappings(jobs, prompts)


if __name__ == "__main__":
    print(compact(compare()))
