"""Audit the two-shape comparison without executing archived proposals."""

from __future__ import annotations

import json
from collections.abc import Iterator

from trial.guided_score import paired, summarize
from trial.meter_score import DISTRIBUTED, VALIDATE, verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.shape_data import DOMAINS, SEEDS, fixture
from trial.shape_policy import prepare
from trial.shape_requests import ARMS, spec, verified
from trial.shape_rounds import rounds
from trial.shape_truth import answers
from trial.suggestion_catalog import compact
from trial.typed_audit import gap_result

CALLS = "e11f23ae591afd299bcf2b7be7de329d84b233879c33f254f5a108f4563d3275"
READS = "dc01e3eb6185dd013ab1745587d46db4a9fe0f53d532377667117c53cca2e39e"
SETUP = "1999a0b267718708eb8c7245f1b1495ccd622ce2921116b82df5bf81d678cae1"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def snapshot(row: dict, d: int, seed: int, seen: set[str], initial: bool, *, fixture=fixture) -> None:
    inputs, commands = fixture(d, seed)
    _check(row["seed"] == seed and row["domain"] == d and row["source"] == _sha(_strict(inputs)))
    stream = iter(row["audit"])
    for j, parts in enumerate(commands):
        if initial:
            for sql, extra in parts[:-3]:
                _statement(stream, seen, sql, extra)
        _statement(stream, seen, *parts[-3])
        _statement(stream, seen, *parts[-2], catalogs=("memory",))
        # One input per raw chunk, plus the parent source in the normalized task view.
        _statement(stream, seen, *parts[-1], catalogs=("memory",) * (len(parts) - 3 + j))
    _check(next(stream, None) is None)


def inspect(rec: dict, job: dict, end: dict, missing: bool, seen: set[str], *, prepare=prepare) -> dict:
    stream = iter(rec["audit"])

    def plan(sql):
        for prefix in (VALIDATE, DISTRIBUTED):
            event = next(stream)
            verify_event(event, seen, prefix + sql, error=event["error"])
            if event["error"]:
                return "planner"
        return None

    decision = prepare(job, end, missing, plan)
    _check(_sha(compact(decision)) == rec["draft"])
    if "sql" in decision:
        _check(not missing)
        event = next(stream)
        _check(event["inputs"] and set(event["inputs"]) == {"memory"})
        verify_event(event, seen, decision["sql"], catalogs=tuple(event["inputs"]))
    else:
        _check(rec["rows"] is None)
    if missing:
        _check(not rec["audit"])
    _check(next(stream, None) is None)
    return decision


def grade(
    job: dict,
    end: dict,
    drafts: list[dict],
    observations: list[dict],
    *,
    answers=answers,
    spec=spec,
    single=30,
) -> dict:
    expected = answers(job)
    n = len(expected)
    _check(n == len(drafts) == len(observations) and all(t == drafts[0] for t in drafts))
    draft = drafts[0]
    term = expected[0]
    missing = isinstance(term, str)
    if missing:
        _check("sql" not in draft and all(not rec["audit"] and rec["rows"] is None for rec in observations))
        result = "false_acceptance" if end["attempted"] else gap_result(end["reply"], draft, term)
    elif "unsupported" in draft:
        result = "unsupported_operation"
    else:
        result = verdict(job["id"], draft, [rec["rows"] for rec in observations], expected, populations=n)
    read_ms = [rec["audit"][-1]["ns"] / 1e6 for rec in observations if "sql" in draft]
    values = [rec["rows"] for rec in observations if "sql" in draft]
    return dict(
        job,
        verdict=result,
        metrics=end,
        read_ms=read_ms,
        expected=expected,
        observed=values,
        supported=not missing,
        excluded=term in [x.lower() for x in spec(job["domain"])["excluded"]],
        strict=None,
        family="events" if job["domain"] == single else "related",
    )


def replay(*, peers: bool = True) -> tuple[list, list, dict]:
    initial, final, meters = rounds(list(records("calls.jsonl", CALLS)), peers=peers)
    return replay_trial(
        initial,
        final,
        meters,
        records("setup.jsonl", SETUP),
        records("reads.jsonl", READS),
        DOMAINS,
        SEEDS,
        fixture,
        prepare,
        answers,
        grade,
    )


def replay_trial(
    initial, final, meters, setup, reads, domains, seeds, fixture, prepare, answers, grade
) -> tuple[list, list, dict]:
    row = next(setup)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    seen: set[str] = set()
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    queries: dict[int, list[dict]] = {}
    decisions: dict[int, list[dict]] = {}
    for d in domains:
        for seed in seeds:
            snapshot(next(setup), d, seed, seen, True, fixture=fixture)
            snapshot(next(reads), d, seed, seen, False, fixture=fixture)
            for i, (job, end) in enumerate(final):
                if job["domain"] != d:
                    continue
                rec = next(reads)
                _check(rec["seed"] == seed and rec["index"] == i and rec["call"] == end["index"])
                missing = isinstance(answers(job)[0], str)
                decisions.setdefault(i, []).append(inspect(rec, job, end, missing, seen, prepare=prepare))
                queries.setdefault(i, []).append(rec)
    _check(next(setup, None) is None and next(reads, None) is None)
    meters["events"] = len(seen)
    completed = [grade(j, e, decisions[i], queries[i]) for i, (j, e) in enumerate(final)]
    original = []

    def forbidden(sql):
        raise ValueError("An initial revision candidate reached planning")

    for i, (job, end) in enumerate(initial):
        if end["hint"] is None:
            _check(completed[i]["metrics"] == end)
            original.append(completed[i])
        else:
            draft = prepare(job, end, isinstance(answers(job)[0], str), forbidden)
            _check(draft.get("failed") in ("blocked", "unusable"))
            original.append(grade(job, end, [draft] * len(seeds), [dict(rows=None, audit=[])] * len(seeds)))
    return original, completed, meters


def summary(
    scores: list[dict],
    first: list[dict] | None = None,
    *,
    domains=DOMAINS,
    seeds=SEEDS,
    per_domain=32,
    absent=12,
    excluded=4,
) -> dict:
    paths = summarize(
        scores,
        first,
        supported=per_domain * len(domains),
        populations=len(seeds),
        absent=absent,
        locations=excluded,
    )
    for arm, result in paths.items():
        group = [r for r in scores if r["arm"] == arm and r["supported"]]
        _check(all(result["domains"][d]["supported"] == per_domain for d in domains))
        result["executed"] = sum(len(r["read_ms"]) == len(seeds) for r in group)
        result["by_seed"] = {
            str(seed): sum(
                bool(r["observed"])
                and r["observed"][i] == [[r["expected"][i]]]
                and type(r["observed"][i][0][0]) in (int, float)
                for r in group
            )
            for i, seed in enumerate(seeds)
        }
        result["misses"] = {
            r["id"]: dict(expected=r["expected"], observed=r["observed"])
            for r in group
            if r["verdict"] in ("wrong_number", "shape")
        }
        result["constant"] = {r["id"]: r["verdict"] for r in group if len(set(r["expected"])) == 1}
    return paths


def qualifies(first: dict, final: dict) -> bool:
    candidate = final["composed"]
    return (
        candidate["correct"] >= 58
        and all(candidate["correct"] > final[k]["correct"] for k in ("langchain", "llamaindex"))
        and all(not row["misses"] and not row["false_acceptance"] for row in (candidate, first["composed"]))
    )


def report(initial: list, completed: list, meters: dict) -> dict:
    first = summary(initial)
    final = summary(completed, initial)
    _check(abs(sum(p["eur"] for p in final.values()) - meters["eur"]) < 1e-8)
    _check(sum(p["http_ms"]["count"] for p in final.values()) == meters["requests"])
    return dict(
        meters=meters,
        first=first,
        final=final,
        passed=qualifies(first, final),
        comparison={arm: paired(final["composed"], final[arm]) for arm in ARMS if arm != "composed"},
    )


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
