"""Reconcile the sealed service desk observations and score the predeclared paired checks."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from statistics import median

from trial.admission_run import PREFIX
from trial.postgres_load import _check, _sha, _strict
from trial.profile_reader import DISTRIBUTED
from trial.profile_transfer import ARMS, ROOT, SHAPES, SOURCES, schedule
from trial.ticket_reference import FIELDS, SIZES, reference
from trial.transfer_reader import pushed

PIN = "94dcf8b80186e792e094b7ff6f5735d2770d9a9de49114a55e4cc4b57c13ab2a"


def load() -> list[dict]:
    data = (ROOT / "measurements.jsonl").read_text(encoding="utf-8")
    _check(_sha(data) == PIN)
    return [json.loads(line) for line in data.splitlines()]


def audit(events: list[dict]) -> list[dict]:
    jobs = schedule()
    _check(len(events) == 3 * len(jobs) == 1134)
    return reconcile(events, jobs, PIN, service_fields)


def service_fields(job: dict) -> dict[str, int]:
    groups = reference(job["size"])
    return {FIELDS[i][0]: len(groups[i]) for i in SHAPES[job["shape"]]}


def reconcile(
    events: list[dict], jobs: list[dict], pin: str, fields: Callable[[dict], dict[str, int]]
) -> list[dict]:
    """Bind the physical source SELECTs and Trino phases to a sealed schedule."""
    _check(len(events) == 3 * len(jobs) > 0)
    seen = set()
    end = None
    records = []
    for i, job in enumerate(jobs):
        group = events[i * 3 : i * 3 + 3]
        db = job["source"]
        table_id = job.get("table_id", job["size"])
        for e, phase, prefix in zip(
            group, ("validate", "plan", "read"), (PREFIX, DISTRIBUTED, ""), strict=True
        ):
            _check(e["phase"] == phase and e["statement"] == _sha(prefix + job["sql"]))
            _check(e["state"] == "FINISHED" and e["db"] == db and e["group"] == ["trial"])
            _check(e["user"] == "native" and e["client"] == "t001-native")
            _check(e["event"] not in seen and re.fullmatch("[a-f0-9]{64}", e["event"]) is not None)
            seen.add(e["event"])
            started, ended = (datetime.fromisoformat(e[k]) for k in ("started", "ended"))
            _check(started.tzinfo == ended.tzinfo == UTC and started <= ended)
            _check(end is None or end <= started)
            end = ended
            _check(type(e["ns"]) is int and e["ns"] > 0)
            for k in ("physical_rows", "physical_bytes", "memory", "processed"):
                _check(type(e[k]) is int and e[k] >= 0)
            stream = e["stream"]
            _check(len(stream) == 5 and all(type(n) is int and n >= 0 for n in stream))
            _check(stream[2] <= stream[0] + stream[1])
            _check(bool(e["tables"]) == (phase == "plan"))
            if phase != "read":
                _check(e["tags"] == e["inputs"] == [] and e["rows"] is None)
        _, plan, read = group
        _check(_strict(read["rows"]) == _strict(job["rows"]))
        tags = read["tags"]
        tables = plan["tables"]
        _check(len(tables) == len(tags) > 0 and read["inputs"] == [db] * len(tags))
        _check(
            all(
                desc.startswith(db + ":") and set(re.findall(r"\bprofile_(\d+)\b", desc)) == {str(table_id)}
                for desc in tables
            )
        )
        _check(
            all(
                x["source"] == db and x["size"] == table_id and x["fields"] and type(x["count"]) is bool
                for x in tags
            )
        )
        _check(all(len(x["group"]) <= 1 and set(x["group"]) <= set(x["fields"]) for x in tags))
        expected = fields(job)
        names = sorted(expected)
        _check(sorted(name for t in tags for name in t["fields"]) == names)
        _check(all(read["stream"][k] > 0 for k in (0, 1, 4)))
        # A pushed aggregate returns one row per non-null category. Other scans read the table.
        physical = sum(expected[t["group"][0]] if t["group"] and t["count"] else job["size"] for t in tags)
        _check(physical == read["physical_rows"])
        predicted = pushed(tables)
        actual = sorted(f for t in tags if t["count"] for f in t["group"])
        spurious = sorted((Counter(predicted) - Counter(actual)).elements())
        missed = sorted((Counter(actual) - Counter(predicted)).elements())
        request, response, uncertain, resets, connections = read["stream"]
        records.append(
            dict(
                **{k: v for k, v in job.items() if k not in ("sql", "rows")},
                event=read["event"],
                actual=actual,
                predicted=predicted,
                spurious=spurious,
                missed=missed,
                work=len(tags),
                time=read["ns"],
                total=sum(x["ns"] for x in group),
                memory=read["memory"],
                phase_peak=max(e["memory"] for e in group),
                processed=read["processed"],
                request=request,
                response=response,
                traffic=request + response,
                all_bytes=sum(sum(e["stream"][:2]) for e in group),
                uncertain=uncertain,
                resets=resets,
                connections=connections,
            )
        )
    # Recheck the supplied records, including timing and traffic, after semantic validation.
    _check(_sha("".join(_strict(event) + "\n" for event in events)) == pin)
    return records


def summary(records: list[dict]) -> dict:
    result = {
        k: sum(r[k] for r in records)
        for k in (
            "work",
            "processed",
            "request",
            "response",
            "traffic",
            "all_bytes",
            "uncertain",
            "resets",
            "connections",
        )
    }
    return dict(
        **result,
        time=median(r["time"] for r in records),
        total=median(r["total"] for r in records),
        longest=max(r["total"] for r in records),
        memory=max(r["memory"] for r in records),
    )


def passes(base: dict, candidate: dict, wins: int, *, conservative: bool = False) -> bool:
    limit = base["traffic"] - (base["uncertain"] if conservative else 0)
    return (
        wins >= 4
        and candidate["total"] < base["total"]
        and candidate["work"] < base["work"]
        and candidate["traffic"] <= limit
        and candidate["memory"] <= base["memory"]
    )


def compare(records: list[dict], *, all_phases: bool = False) -> list[dict]:
    """The main analysis uses read peaks. Also check the peak across all three sequential phases."""
    if all_phases:
        records = [dict(r, memory=r["phase_peak"]) for r in records]
    cells = []
    for size in SIZES:
        for db in SOURCES:
            for shape in SHAPES:
                selected = [
                    r
                    for r in records
                    if r["kind"] == "timed" and (r["size"], r["source"], r["shape"]) == (size, db, shape)
                ]
                arms = ARMS if shape in ("mixed", "all") else ARMS[:2]
                _check(len(selected) == len(arms) * 6)
                paths = {a: [r for r in selected if r["arm"] == a] for a in arms}
                _check(all([r["iteration"] for r in rows] == list(range(6)) for rows in paths.values()))
                control = paths["current"]
                base = summary(control)
                for arm in arms[1:]:
                    candidate = summary(paths[arm])
                    wins = sum(a["total"] < b["total"] for a, b in zip(paths[arm], control, strict=True))
                    cells.append(
                        dict(
                            source=db,
                            size=size,
                            shape=shape,
                            arm=arm,
                            pairs=6,
                            base=base,
                            candidate=candidate,
                            wins=wins,
                            passed=passes(base, candidate, wins),
                            conservative=passes(base, candidate, wins, conservative=True),
                        )
                    )
    return cells


def qualifies(cells: list[dict], shape: str, arm: str) -> bool:
    required = {(db, n) for db in SOURCES for n in SIZES[1:]}
    large = [
        r for r in cells if (r["source"], r["size"]) in required and r["shape"] == shape and r["arm"] == arm
    ]
    return (
        len(large) == len(required)
        and {(r["source"], r["size"]) for r in large} == required
        and all(r["passed"] for r in large)
    )


if __name__ == "__main__":
    data = audit(load())
    cells = compare(data)
    for row in cells:
        print(_strict(row))
    print("Passing cells", sum(c["passed"] for c in cells))
    alternate = compare(data, all_phases=True)
    print(
        "All-phase peak",
        sum(c["passed"] for c in alternate),
        [(s, a) for s in SHAPES for a in ARMS[1:] if qualifies(alternate, s, a)],
    )
    print("Eligible", [(s, a) for s in SHAPES for a in ARMS[1:] if qualifies(cells, s, a)])
    print(
        "Missed and spurious predictions",
        sum(len(r["missed"]) for r in data),
        sum(len(r["spurious"]) for r in data),
    )
