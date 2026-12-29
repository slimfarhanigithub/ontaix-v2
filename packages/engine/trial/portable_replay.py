"""Audit one portable study without original prompts, raw model replies or live reads."""

from __future__ import annotations

import re

from trial import portable_score as score
from trial.end_to_end import require
from trial.portable_study import registered, verified_targets
from trial.portable_truth import COUNTER, DOMAINS, SEEDS, inputs, population
from trial.postgres_load import _sha
from trial.shape_score import snapshot
from trial.transfer_replay import inspect


def confirmed(jobs, rows):
    score.verify_records(jobs, rows)
    for r in rows:
        if r["kind"] == "sql":
            require(re.fullmatch(r"[a-f0-9]{64}", r["draft_sha"]) is not None)
            require(r["rewritten"] is (r["draft_sha"] != _sha(r["sql"])))
        else:
            require("draft_sha" not in r and "rewritten" not in r)
        if r["arm"] == "native" and r["kind"] == "sql":
            require(r["operation"] in {"rows", "compare", "program"})
        else:
            require("operation" not in r)
        if "malformed_reply_sha" in r:
            require(
                r["kind"] in {"error", "incomplete"}
                and re.fullmatch(r"[a-f0-9]{64}", r["malformed_reply_sha"])
            )


def locked_inputs(raw, digest):
    _, _, pins, jobs = registered()
    records = score.locked(jobs, pins["order"], raw, digest)
    confirmed(jobs, records)
    _, gaps, _, _ = inputs()
    original, extra = verified_targets()
    return jobs, records, gaps, original, extra


def order(rows, counter: bool):
    """Preserve distinct opportunities even when two statements are identical."""
    for d in DOMAINS:
        for seed in (COUNTER,) if counter else SEEDS:
            for i, r in enumerate(rows):
                if r["domain"] != d or r["index"] == 4 or r["kind"] != "sql":
                    continue
                if not counter or not r["repeat"]:
                    yield d, seed, i, r


def positions(rows, observations, counter: bool):
    evidence = [event for event in observations if "rows" in event]
    scheduled = list(order(rows, counter))
    require(len(scheduled) == len(evidence))
    for (d, s, i, r), obs in zip(scheduled, evidence, strict=True):
        require((d, s, i, r["job"]) == (obs["domain"], obs["seed"], obs["position"], obs["job"]))
        require(type(obs["position"]) is int)


def additional(jobs, rows, extra, execute):
    confirmed(jobs, rows)
    require(set(extra) == {(d, i, COUNTER) for d in DOMAINS for i in range(4)})
    require(all(type(a) is type(b) is int and a == b != 0 for a, b in extra.values()))
    cells = []
    for d, seed, i, r in order(rows, True):
        cell = dict(
            domain=d,
            index=r["index"],
            arm=r["arm"],
            position=i,
            seed=seed,
            expected=extra[d, r["index"], seed][0],
            observed=None,
            elapsed_ns=None,
            error=None,
        )
        score._observe(cell, d, r["sql"], execute)
        cells.append(cell)
    return cells


def replay_extra(jobs, rows, extra, primary, diagnostic):
    positions(rows, diagnostic, True)
    seen = {a["id"] for r in primary for a in r["audit"]}
    original = len(seen)
    active = set()
    stream = iter(diagnostic)
    reads = []

    def take() -> dict:
        row = next(stream, None)
        if not isinstance(row, dict):
            raise ValueError("Missing or malformed event")
        return row

    def read(d, seed, sql):
        require(seed == COUNTER)
        if d not in active:
            snapshot(take(), d, seed, seen, True, fixture=population)
            active.add(d)
        cell = take()
        require((cell["domain"], cell["seed"]) == (d, seed))
        verdict = inspect(cell, sql, seen, 0)["verdict"]
        error = {"planner": "plan", "read_error": "read"}.get(verdict)
        if error != "plan":
            reads.append(cell["audit"][-1]["id"])
        return cell["rows"] or [], sum(t["ns"] for t in cell["audit"]), error

    cells = additional(jobs, rows, extra, read)
    require(next(stream, None) is None)
    require(len(reads) == sum(c["status"] not in {"plan", "timeout", "blocked"} for c in cells))
    return dict(cells=cells, events=len(seen) - original, populations=len(active), actual_reads=len(reads))


def reproduce(raw, digest, observations, split):
    jobs, rows, gaps, primary, extra = locked_inputs(raw, digest)
    require(type(split) is int and 0 <= split <= len(observations))
    original = observations[:split]
    positions(rows, original, False)
    result = score.replay(jobs, rows, gaps, primary, original)
    supplement = replay_extra(jobs, rows, extra, original, observations[split:])
    require(result["events"] + supplement["events"] == sum(len(r["audit"]) for r in observations))
    return result, supplement


PINS = {
    "decisions.jsonl": "d4f87b6f42e98149e9668fe1b7bd2f79c20692dd50f70f64f7b239dae92407e8",
    "results.json": "4ba64791d5554c3d75e79cd95a5d6ab86104f1c1e334b41e5c43da280ed60886",
    "stress.json": "d390e6c0751ff8520062c534210d4dd3efa4d0f365ec5dff522eb7b0474c1be1",
    "observations.jsonl": "02464cb2eb9a7ad188c998bf09ea211bc89485e6b22faf9fb447fd9006e9e0d9",
}
PRIMARY_END = 185


def audit() -> tuple[dict, dict]:
    import json

    from trial.portable_truth import ROOT

    data = {}
    for file, pin in PINS.items():
        raw = (ROOT / file).read_text(encoding="utf-8")
        require(_sha(raw) == pin)
        data[file] = raw
    events = list(map(json.loads, data["observations.jsonl"].splitlines()))
    result, extra = reproduce(data["decisions.jsonl"], PINS["decisions.jsonl"], events, PRIMARY_END)
    require(result == json.loads(data["results.json"]) and extra == json.loads(data["stress.json"]))
    return result, extra


if __name__ == "__main__":
    original, additional_results = audit()
    print({arm: values["correct"] for arm, values in original["arms"].items()})
    print("Verified", original["events"] + additional_results["events"], "audit events")
