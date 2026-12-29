"""Replay the three releases and both references with the recorded attempt order."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from trial import composed_score
from trial.guided_data import DOMAINS, EXCLUDED, SEEDS, inputs, statements
from trial.guided_policy import sql_job
from trial.guided_requests import ARMS, schedule, verified
from trial.guided_rounds import CALLS, ORIGINAL, assemble_rounds, effective, prepare, verify
from trial.guided_truth import answers
from trial.ledger_score import audit_spend
from trial.meter_score import verdict, verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.typed_audit import gap_result, verify_read
from trial.typed_data import metadata
from trial.typed_requests import release
from trial.typed_stats import _timings, metrics

READS = "beb6cc7012bc5d0da9ceced7c9c6f97307f246d10038fa3f142b9cf2e0acc5d8"
SETUP = "00de8676ba8eed28eca7324146bd8fa9ac0561463ba0baf491f2eccaef4181e6"


def records(name: str, pin: str) -> Iterator[dict]:
    return (json.loads(line) for line in verified(name, pin).splitlines())


def samples(a: list[dict], b: list[dict], *, peers: bool = True) -> tuple[list, list, dict]:
    original = schedule()
    a_ends = verify(a, original, peers=peers)
    jobs, ends = assemble_rounds(b, peers=peers)
    paid_a, peak_a = audit_spend(a, size=len(original))
    paid_b, peak_b = audit_spend(b, size=len(jobs))
    peak = max(peak_a, paid_a + peak_b)
    _check(peak <= 2)
    meters = dict(a=paid_a, b=paid_b, peak=peak, requests=len(original) + len(jobs))
    return [list(zip(original, a_ends, strict=True)), effective(jobs, ends)], ends[: len(original)], meters


def fixture(row: dict, d: int, seed: int, seen: set[str], initial: bool) -> None:
    _check(row["seed"] == seed and row["domain"] == d)
    _check(row["source"] == _sha(_strict(inputs(d, seed))))
    stream = iter(row["audit"])
    tables, joined, view = statements(d, seed)
    if initial:
        for query, ctas in tables:
            _statement(stream, seen, query, ctas)
    _statement(stream, seen, joined, view)
    _statement(stream, seen, metadata(d), catalogs=("memory",))
    _statement(stream, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",) * len(tables))
    _check(next(stream, None) is None)


def grade(
    job: dict,
    end: dict,
    drafts: list[dict],
    observations: list[dict],
    expected: list[int] | str | None = None,
) -> dict:
    want = answers(job) if expected is None else expected
    n = 3 if expected is None else 2
    _check(len(drafts) == len(observations) == n and all(t == drafts[0] for t in drafts))
    draft = drafts[0]
    if "unsupported" in draft:
        result = "unsupported_operation"
    elif isinstance(want, str):
        result = "false_acceptance" if end["attempted"] else gap_result(end["reply"], draft, want)
    else:
        result = verdict(job["id"], draft, [rec["rows"] for rec in observations], want, populations=n)
    reads = [rec["audit"][-1]["ns"] / 1e6 for rec in observations if "sql" in draft]
    excluded = want in [x.lower() for x in EXCLUDED[job["domain"]]]
    return dict(
        job,
        verdict=result,
        metrics=end,
        read_ms=reads,
        supported=isinstance(want, list),
        excluded=excluded,
        strict=None,
        family="events",
    )


def read(rec: dict, job: dict, end: dict, seen: set[str]) -> dict:
    missing = isinstance(answers(job), str)
    reply = end["reply"]
    if "rejected" in reply:
        draft = {"failed": "blocked"}
        from trial.suggestion_catalog import compact

        _check(rec["draft"] == _sha(compact(draft)) and rec["rows"] is None and not rec["audit"])
        return draft
    if job["arm"] == "composed":
        return composed_score.inspect(rec, job, reply, missing, seen)
    return verify_read(rec, sql_job(job), reply, missing, seen)


def replay(*, peers: bool = True) -> tuple[list, list, list, dict]:
    a = list(records("original.jsonl", ORIGINAL))
    b = list(records("calls.jsonl", CALLS))
    arms, first, meters = samples(a, b, peers=peers)
    setup = records("setup.jsonl", SETUP)
    row = next(setup)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    seen: set[str] = set()
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    reads = records("reads.jsonl", READS)
    queries: dict[tuple[int, int], list[dict]] = {}
    decisions: dict[tuple[int, int], list[dict]] = {}
    for d in DOMAINS:
        for seed in SEEDS:
            fixture(next(setup), d, seed, seen, True)
            fixture(next(reads), d, seed, seen, False)
            for phase, batch in enumerate(arms):
                for i, (job, end) in enumerate(batch):
                    if job["domain"] != d:
                        continue
                    rec = next(reads)
                    _check(
                        rec["seed"] == seed
                        and rec["phase"] == phase
                        and rec["index"] == i
                        and rec["call"] == end["index"]
                    )
                    key = (phase, i)
                    decisions.setdefault(key, []).append(read(rec, job, end, seen))
                    queries.setdefault(key, []).append(rec)
    _check(next(setup, None) is None and next(reads, None) is None)
    meters["events"] = len(seen)
    recorded = [
        [grade(job, end, decisions[phase, i], queries[phase, i]) for i, (job, end) in enumerate(batch)]
        for phase, batch in enumerate(arms)
    ]
    completed = recorded[1]
    initial = []
    for i, job in enumerate(schedule()):
        end = first[i]
        if end["hint"] is None:
            _check(completed[i]["metrics"] == end)
            initial.append(completed[i])
            continue

        def forbidden(sql):
            raise ValueError("An initial revision candidate reached planning")

        draft = prepare(job, end["reply"], isinstance(answers(job), str), forbidden)
        _check(draft.get("failed") in ("blocked", "unusable"))
        initial.append(grade(job, end, [draft] * 3, [{"rows": None, "audit": []}] * 3))
    return recorded[0], initial, completed, meters


def summarize(
    scores: list[dict],
    first: list[dict] | None = None,
    *,
    supported: int = 60,
    populations: int = 3,
    absent: int = 12,
    locations: int = 4,
) -> dict:
    """Summarize four paths and verify each has the required numbers of gap cases."""
    size = supported + absent + locations
    counts = Counter(s["id"] for s in scores if s["supported"] and len(s["read_ms"]) == populations)
    paths = {}
    _check(len({(s["arm"], s["id"]) for s in scores}) == len(scores) == 4 * size)
    for arm in ARMS:
        group = [s for s in scores if s["arm"] == arm]
        _check(len(group) == size and sum(s["supported"] for s in group) == supported)
        base = {s["id"]: s for s in first or [] if s["arm"] == arm}
        model_calls = []
        weighted = []
        for s in group:
            data = dict(s["metrics"])
            model_calls.append(data)
            if "parent" in s:
                old = base[s["id"]]["metrics"]
                model_calls.append(old)
                data = dict(data)
                for k in ("input", "output", "cached", "ns"):
                    data[k] += old[k]
            weighted.append(dict(s, metrics=data))
        values = metrics(weighted, arm)
        for key in ("strict", "strict_correct", "families"):
            values.pop(key)
        paths[arm] = values
        values["http_ms"] = _timings([c["ns"] / 1e6 for c in model_calls])
        if any("category" in s["metrics"] for s in group):
            values["categories"] = dict(
                Counter(s["metrics"]["category"] for s in group if s["metrics"]["category"])
            )
        values["preflight"] = dict(
            Counter(s["metrics"]["reply"]["rejected"] for s in group if "rejected" in s["metrics"]["reply"])
        )
        for label, excluded in (("locations", True), ("absent_facts", False)):
            cases = [s for s in group if not s["supported"] and s["excluded"] == excluded]
            _check(len(cases) == (locations if excluded else absent))
            values[label] = dict(Counter(s["verdict"] for s in cases))
        values["shared"] = dict(Counter(s["verdict"] for s in group if counts[s["id"]] == 4))
        values["outcomes"] = {s["id"]: s["verdict"] for s in group}
        values["revisions"] = {s["id"]: s["verdict"] for s in group if "parent" in s}
    return paths


def paired(a: dict, b: dict) -> dict:
    x, y = a["outcomes"], b["outcomes"]
    _check(x.keys() == y.keys())
    wins = [k for k in x if x[k] == "correct" and y[k] != "correct"]
    losses = [k for k in x if x[k] != "correct" and y[k] == "correct"]
    return dict(wins=wins, losses=losses)


def qualifies(first: dict, final: dict) -> bool:
    candidate = final["composed"]
    lead = all(candidate["correct"] > final[k]["correct"] for k in ("langchain", "llamaindex"))
    return (
        candidate["correct"] >= 55
        and lead
        and not candidate["verdicts"].get("wrong_number")
        and not candidate["verdicts"].get("shape")
        and not candidate["false_acceptance"]
        and not first["composed"]["false_acceptance"]
    )


def report(a: list[dict], initial: list[dict], corrected: list[dict], meters: dict) -> dict:
    original = summarize(a)
    first = summarize(initial)
    final = summarize(corrected, initial)
    for paths, phase in ((original, "a"), (final, "b")):
        _check(abs(sum(p["eur"] for p in paths.values()) - meters[phase]) < 1e-8)
    _check(sum(p["http_ms"]["count"] for p in final.values()) + 304 == meters["requests"])
    candidate = final["composed"]
    passed = qualifies(first, final)
    return dict(
        meters=meters,
        original=original,
        first=first,
        final=final,
        passed=passed,
        stability={arm: paired(first[arm], original[arm]) for arm in ARMS},
        comparison={arm: paired(candidate, final[arm]) for arm in ARMS if arm != "composed"},
    )


if __name__ == "__main__":
    print(json.dumps(report(*replay()), sort_keys=True, allow_nan=False))
