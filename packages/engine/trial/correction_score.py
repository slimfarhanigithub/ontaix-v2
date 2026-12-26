"""Audit without running model calls or executing any saved proposal."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from statistics import median

import sqlglot
from sqlglot import exp

from ontaix_engine.draft_sources import logical_tables
from trial.correction_data import fields, inputs, metadata, reference, seeds, statements
from trial.event_correction import (
    DOMAINS,
    native_body,
    originals,
    proposal,
    render,
    schedule,
    verified,
)
from trial.meter_score import DISTRIBUTED, VALIDATE, check_call, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.trino_source import _CORRECTABLE

SETUP = "12c750b1a9c3b7493efd1728736d4e92778452147560e9c095629fdc11b68886"
EVENTS = "4d97d86a7cae23cfe29f00baa831a876bd320b6b6d1ce892721934eff6bf2d5b"
OBSERVED = "51485b59a5bce3070e828ed510dd519c4f36a802361ebb8a28125711e97b49d2"


def events() -> list[dict]:
    return [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()]


def observations() -> list[dict]:
    return [json.loads(line) for line in verified("observed.jsonl", OBSERVED).splitlines()]


def confirm(item: dict, domain: str, seed: int, seen: set[str], initial: bool) -> None:
    _check(item["domain"] == domain and item["seed"] == seed)
    stream = iter(item["audit"])
    hashes = {}
    for ref in fields(domain):
        body, ctas, select, view, fetch = statements(domain, seed, ref)
        if initial:
            _statement(stream, seen, body, ctas)
        _statement(stream, seen, select, view)
        for sql in (metadata(domain, ref), fetch):
            _statement(stream, seen, sql, catalogs=(ref.source,))
        hashes[ref.qualified] = _sha(_strict(inputs(domain, seed, ref)))
    _check(next(stream, None) is None and hashes == item["checked"])


def verify_setup(seen: set[str]) -> None:
    setup = iter(json.loads(line) for line in verified("setup.jsonl", SETUP).splitlines())
    for name in ("memory", "assets"):
        item = next(setup)
        _check(item["schema"] == name)
        (event,) = item["audit"]
        verify_event(event, seen, f"CREATE SCHEMA {name}.ops", "t001_setup")
    for domain in DOMAINS:
        for seed in seeds(domain):
            confirm(next(setup), domain, seed, seen, True)
    _check(next(setup, None) is None and len(seen) == 302)


def verify_read(rec: dict, job: dict, reply: dict, seen: set[str]) -> None:
    stream = iter(rec["audit"])

    def plan(sql: str) -> str | None:
        for prefix in (VALIDATE, DISTRIBUTED):
            item = next(stream)
            error = item["error"]
            _check(error is None or error in _CORRECTABLE | {"NOT_SUPPORTED"})
            verify_event(item, seen, prefix + sql, error=error)
            if error:
                return "planner"
        return None

    draft = proposal(job, reply, plan)
    _check(_strict(draft) == _strict(rec["draft"]))
    if "sql" in draft:
        sql = draft["sql"]
        _check(DOMAINS[job["domain"]].allowed(sql))
        tree = sqlglot.parse_one(sql, read="trino")
        logical = logical_tables(tree)
        sources = tuple(sorted(t.catalog for t in tree.find_all(exp.Table) if id(t) not in logical))
        verify_event(next(stream), seen, sql, catalogs=sources)
    else:
        _check(rec["rows"] is None)
    _check(next(stream, None) is None)


def group_rows(
    stream: Iterator[dict], jobs: list[dict], calls: list[dict], seen: set[str]
) -> dict[int, list[dict]]:
    groups: dict[int, list[dict]] = {i: [] for i in range(len(jobs))}
    for domain in DOMAINS:
        for seed in seeds(domain):
            confirm(next(stream), domain, seed, seen, False)
            for i, job in enumerate(jobs):
                if job["domain"] != domain:
                    continue
                rec = next(stream)
                _check(rec["domain"] == domain and rec["seed"] == seed and rec["index"] == i)
                verify_read(rec, job, calls[2 * i + 1]["reply"], seen)
                groups[i].append(rec)
    _check(next(stream, None) is None and len(seen) == 1812)
    return groups


def replay() -> list[dict]:
    jobs = schedule()
    calls = events()
    _check(len(calls) == 2 * len(jobs))
    for i, (job, start, end) in enumerate(zip(jobs, calls[::2], calls[1::2], strict=True)):
        check_call(start, end, job, i, native_body)
        _check(start["domain"] == job["domain"] and start["origin"] == job["origin"])
    seen: set[str] = set()
    verify_setup(seen)
    groups = group_rows(iter(observations()), jobs, calls, seen)
    expected = {(d, s): reference(d, s) for d in DOMAINS for s in seeds(d)}
    previous = {d: originals(d) for d in DOMAINS}
    scores = []
    for i, job in enumerate(jobs):
        group = groups[i]
        draft = group[0]["draft"]
        _check(len(group) == 5 and all(r["draft"] == draft for r in group))
        domain = job["domain"]
        key = job["id"]
        answers = [r["rows"] for r in group]
        gold = [expected[domain, s][key] for s in seeds(domain)]
        primary = verdict(key, draft, answers[:3], gold[:3])
        stress = verdict(key, draft, answers[3:], gold[3:], populations=2)
        original = previous[domain][job["origin"] * 2 + 1]
        scores.append(
            dict(
                **job,
                primary=primary,
                stress=stress,
                expected=gold,
                answers=answers,
                original=original,
                metrics=calls[2 * i + 1],
                read_ms=[r["audit"][-1]["ns"] / 1e6 for r in group if "sql" in draft],
            )
        )
    return scores


def changes(scores: list[dict], split: str) -> dict[str, list]:
    delta: dict[str, list] = {"gains": [], "losses": [], "new_wrong": []}
    for a, b in zip(scores[::2], scores[1::2], strict=True):
        base, ranked = sorted((a, b), key=lambda r: r["arm"])
        ident = (a["domain"], a["id"], a["order"], a.get("defined"))
        _check(a["origin"] == b["origin"] and a["domain"] == b["domain"])
        if (base[split] == "correct") != (ranked[split] == "correct"):
            delta["gains" if ranked[split] == "correct" else "losses"].append(ident)
        if ranked[split] in {"wrong_number", "shape"} and ranked[split] != base[split]:
            delta["new_wrong"].append(ident)
    return delta


def continue_testing(scores: list[dict]) -> bool:
    """The frozen protocol permits only a new holdout."""
    for scored, job in zip(scores, schedule(), strict=True):
        _check(all(scored[k] == v for k, v in job.items()))
    for split in ("primary", "stress"):
        delta = changes(scores, split)
        if delta["losses"] or delta["new_wrong"] or (split == "primary" and len(delta["gains"]) < 5):
            return False
        counts = Counter((r["arm"], r[split]) for r in scores)
        if counts["ranked", "false_refusal"] > counts["native", "false_refusal"]:
            return False
        right = Counter((r["arm"], r["domain"]) for r in scores if r[split] == "correct")
        if any(right["ranked", d] < right["native", d] for d in DOMAINS):
            return False
    return True


def cost(sample: list[dict], key: str) -> float:
    return sum(
        (
            (s[key]["input"] - s[key]["cached"]) * 2.187685
            + s[key]["cached"] * 0.218769
            + s[key]["output"] * 10.938426
        )
        / 1e6
        for s in sample
    )


if __name__ == "__main__":
    scores = replay()
    _check(
        all(
            r["prompt_sha256"] == _sha(_strict(body)) for r, body in zip(events()[::2], render(), strict=True)
        )
    )
    print("Original cost", cost(scores[::2], "original"))
    for arm in ("native", "ranked"):
        sample = [s for s in scores if s["arm"] == arm]
        times = [s["metrics"]["ns"] / 1e6 for s in sample]
        reads = [ms for s in sample for ms in s["read_ms"]]
        print(arm, median(times), max(times), cost(sample, "metrics"), len(reads), median(reads), max(reads))
        for domain in DOMAINS:
            print(
                domain,
                [Counter(s[k] for s in sample if s["domain"] == domain) for k in ("primary", "stress")],
            )
    for key in ("primary", "stress"):
        print(key, {k: len(v) for k, v in changes(scores, key).items()})
    print("New holdout warranted", continue_testing(scores))
