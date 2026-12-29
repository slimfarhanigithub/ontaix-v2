"""Regenerate the typed frequency study from independent counts without opening a service."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from trial.admission_run import PREFIX
from trial.evidence_json import read_object
from trial.inspection_reference import FIELDS, SHAPES, SIZES, reference
from trial.postgres_load import _Capture, _check, _sha, _strict
from trial.profile_groups import grouped_frequencies
from trial.profile_reader import DISTRIBUTED

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/typed-profile"
PINS = {
    "mysql.sql": "88d8c2ba94780dc1b63b9349ab9a8885a7bc7e55df86dc3a14fb18e689a064e5",
    "postgres.sql": "a7ee6a133054fbfaf078913351f8621d92f2531d43de749f95703a1f7873986b",
    "protocol.md": "5a7000be68b843631609cc27a27f4808a2f147f6903443a4b3cb4dc5990e6208",
    "replaced.sql": "e5cf8d71b21f2f343fb42389f394ccad8a853d969bbb974b9869857b69c7de02",
}
SOURCES = ("erp", "wms")


def _statements(source: str, size: int, shape: str, kind: str) -> tuple[str, str, str, list, list]:
    _check(source in SOURCES and shape in SHAPES and size in SIZES)
    _check(kind in {"warm", "timed", "stale", "replaced"})
    _check(kind != "replaced" or size == 12000)
    table = "replaced" if kind == "replaced" else f"profile_{size}"
    ref = TableRef(source=source, schema_name="dispatch", table=table)
    fields = SHAPES[shape] + (8, 9)
    columns = tuple(CatalogColumn(name=FIELDS[i][0], type=FIELDS[i][1]) for i in fields)
    counts: list = [size]
    values = []
    eligible = {}
    oracle = reference(size)
    for i in fields:
        name, sql_type = FIELDS[i]
        groups = oracle[i]
        filled, distinct = sum(n for _, n in groups), len(groups)
        if kind == "stale" and name == "group":
            filled -= 1
        if kind == "stale" and name == "bay":
            distinct += 1
        counts.extend((filled, distinct))
        if sql_type.startswith(("timestamp", "date")):
            counts.append(max(v for v, _ in groups))
        if i >= 8:
            continue
        eligible[name] = (filled, distinct)
        if kind == "stale" and name in ("bay", "group"):
            continue
        for v, n in groups:
            if kind == "replaced" and name == "inspection_note" and v == "recheck":
                v = "resample"
            values.append([name, v, n])
    capture = _Capture([[tuple(counts)], [tuple(r) for r in values]])
    result = capture.profile(CatalogTable(ref=ref, columns=columns))
    _check(result.rows == size and len(capture.sql) == 2)
    for field in result.columns:
        name = field.column.name
        expected = sorted(((v, n) for k, v, n in values if k == name), key=lambda p: (-p[1], p[0]))
        _check(field.values == tuple(v for v, _ in expected))
    return capture.sql[0], capture.sql[1], grouped_frequencies(ref, eligible), [counts], sorted(values)


def pair(source: str, size: int, shape: str, kind: str, iteration: int) -> list[dict]:
    _, current, grouped, _, rows = _statements(source, size, shape, kind)
    return [
        dict(
            source=source, size=size, shape=shape, kind=kind, iteration=iteration, arm=arm, sql=sql, rows=rows
        )
        for arm, sql in (("current", current), ("grouped", grouped))
    ]


def schedule() -> list[dict]:
    for file, pin in PINS.items():
        _check(_sha((ROOT / file).read_text(encoding="utf-8")) == pin)
    jobs = []
    for source in SOURCES:
        for size in SIZES:
            query, _, _, rows, _ = _statements(source, size, "all", "timed")
            jobs.append(
                dict(
                    source=source,
                    size=size,
                    shape="all",
                    kind="count",
                    iteration=0,
                    arm="native",
                    sql=query,
                    rows=rows,
                )
            )
    for source in SOURCES:
        jobs.extend(pair(source, 257, "all", "warm", 0))
    cells = [(s, n, h) for n in SIZES for h in SHAPES for s in SOURCES]
    for iteration in range(4):
        for index in reversed(range(len(cells))) if iteration % 2 else range(len(cells)):
            source, size, shape = cells[index]
            arms = pair(source, size, shape, "timed", iteration)
            jobs.extend(arms[::-1] if (index + iteration) % 2 else arms)
    for source in SOURCES:
        for size in SIZES:
            jobs.extend(pair(source, size, "all", "stale", 0))
        jobs.extend(pair(source, 12000, "all", "replaced", 0))
    return jobs


PIN = "259023116f5e6c9a854ab97fc9ad5408cd555780f97aaa1d91999e7758ff6ba2"


def load() -> dict:
    raw = (ROOT / "measurements.json").read_text(encoding="utf-8")
    _check(_sha(raw) == PIN)
    return read_object("typed profiles", raw)


def _source_records() -> list:
    raw = (ROOT / "fields.json").read_text(encoding="utf-8")
    _check(_sha(raw) == "a42d012b4f0fc7232c9146d0e01513fab70147cf424490168051d86b822a7aad")
    return read_object("source fields", raw)["statements"]


def _check_fields(job: dict, event: dict, record: dict) -> None:
    _check(record["event"] == event["event"])
    _check(type(record["fetches"]) is int and record["fetches"] >= 0)
    _check(job["source"] == "erp" or record["fetches"] == 0)
    cols = tuple(range(len(FIELDS))) if job["kind"] == "count" else SHAPES[job["shape"]]
    _check(record["fields"] == sorted(FIELDS[i][0] for i in cols))
    grouped = sorted(FIELDS[i][0] for i in cols if job["arm"] == "current" and i not in (5, 6))
    _check(record["grouped"] == grouped and len(grouped) == event["grouped"] == event["aggregated"])
    count = len(cols) if job["arm"] == "current" else 1
    _check(count == event["work"] == len(event["inputs"]))


def _verify(job: dict, events: list[dict], ids: set[str]) -> None:
    _check(len(events) == 3)
    for event, phase, prefix in zip(
        events, ("validate", "plan", "read"), (PREFIX, DISTRIBUTED, ""), strict=True
    ):
        _check(event["phase"] == phase and event["statement"] == _sha(prefix + job["sql"]))
        _check(event["state"] == "FINISHED" and event["group"] == ["trial"])
        _check(event["user"] == "native" and event["client"] == "t001-native")
        _check(event["event"] not in ids and re.fullmatch("[0-9a-f]{64}", event["event"]) is not None)
        ids.add(event["event"])
        start, end = (datetime.fromisoformat(event[k]) for k in ("started", "ended"))
        _check(start.tzinfo == end.tzinfo == UTC and start <= end)
        _check(type(event["ns"]) is int and event["ns"] > 0)
        _check(type(event["cpu"]) in (int, float) and event["cpu"] >= 0)
        for key in ("physical_rows", "physical_bytes", "memory", "work", "grouped", "aggregated"):
            _check(type(event[key]) is int and event[key] >= 0)
        _check(max(event["grouped"], event["aggregated"]) <= event["work"])
        # The inventory reads preceded collection of the additional byte counters.
        if job["kind"] == "count":
            _check("bytes_by_kind" not in event)
        else:
            counters = event["bytes_by_kind"]
            _check(all(type(v) is int and v >= 0 for v in counters.values()))
            _check(counters["peakUserMemoryBytes"] == event["memory"])
            _check(counters["physicalInputBytes"] == event["physical_bytes"])
        if phase == "read":
            _check(_strict(event["rows"]) == _strict(job["rows"]))
            _check(event["inputs"] and set(event["inputs"]) == {job["source"]})
            _check(event["work"] > 0)
        else:
            _check(event["rows"] is None and not event["inputs"] and not event["work"])
    for previous, later in zip(events[:2], events[1:], strict=True):
        _check(datetime.fromisoformat(previous["ended"]) <= datetime.fromisoformat(later["started"]))


def _summary(reads: list[dict]) -> dict:
    times = [e["ns"] / 1e6 for e in reads]
    return dict(
        queries=len(reads),
        median_ms=round(median(times), 3),
        including_checks_median_ms=round(median(e["total_ns"] / 1e6 for e in reads), 3),
        max_ms=round(max(times), 3),
        memory_peak=max(e["memory"] for e in reads),
        processed_bytes=sum(e["bytes_by_kind"]["processedInputBytes"] for e in reads),
        physical_rows=sum(e["physical_rows"] for e in reads),
        work=sum(e["work"] for e in reads),
        source_groups=sum(e["grouped"] for e in reads),
    )


def audit(data: dict) -> dict:
    jobs = schedule()
    observed = data["observations"]
    _check(len(observed) == len(jobs) == 266)
    ids: set[str] = set()
    cells: dict[tuple, dict[str, list[dict]]] = {}
    for actual, job, record in zip(observed, jobs, _source_records(), strict=True):
        header = {k: v for k, v in job.items() if k not in ("sql", "rows")}
        _check(_strict(actual["case"]) == _strict(header))
        _verify(job, actual["events"], ids)
        _check_fields(job, actual["events"][2], record)
        if job["kind"] == "timed":
            key = (job["source"], job["size"], job["shape"])
            cell = cells.setdefault(key, {"current": [], "grouped": []})
            _check(len(cell[job["arm"]]) == job["iteration"])
            cell[job["arm"]].append(
                dict(actual["events"][2], total_ns=sum(e["ns"] for e in actual["events"]))
            )
    _check(len(cells) == 30 and len(ids) == 798 and _strict(load()) == _strict(data))
    summary = []
    for (db, size, shape), cell in cells.items():
        first, second = cell["current"], cell["grouped"]
        _check(len(first) == len(second) == 4)
        control, candidate = _summary(first), _summary(second)
        wins = sum(b["ns"] < a["ns"] for a, b in zip(first, second, strict=True))
        gates = dict(
            latency=median(e["ns"] for e in second) <= median(e["ns"] for e in first),
            memory=candidate["memory_peak"] <= control["memory_peak"],
            bytes=candidate["processed_bytes"] <= control["processed_bytes"],
            statements=len(SHAPES[shape]) == 1
            or all(b["work"] < a["work"] for a, b in zip(first, second, strict=True)),
        )
        summary.append(
            dict(
                source=db,
                size=size,
                shape=shape,
                current=control,
                grouped=candidate,
                wins=wins,
                gates=gates,
                including_checks_wins=sum(
                    b["total_ns"] < a["total_ns"] for a, b in zip(first, second, strict=True)
                ),
            )
        )
    return dict(cells=summary, advance=all(all(c["gates"].values()) for c in summary))


if __name__ == "__main__":
    print(_strict(audit(load())))
