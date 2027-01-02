"""Criterion 4 of trial T-001: the load each engine puts on the data sources, from the Trino query log.

    uv run python -m trial.load_report

Every completed query of the trial's Trino is in .engine/logs/trino_queries.jsonl (event listener),
with its user, run, times and rows. The NVIDIA engine reads each source as ``ds-<source>``; the native
engine as ``native``; the trial's own checks as ``t001_check`` and its setup as ``t001_setup``.
Writes .engine/partial/load.json. The original published load measurements remain separate.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from trial import common

#: The trial's shared admission limit also bounds queries on any one catalog.
STATEMENT_TIMEOUT_S = 20
MAX_CONCURRENT_PER_SOURCE = 2


def main() -> None:
    events = [
        json.loads(line)
        for line in (common.LOGS / "trino_queries.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    evidence = summarize(events)
    path = common.write_result("load", {**common.run_info("load"), **evidence}, partial=True)
    for line in evidence["by_run_and_user"]:
        print(line)
    print(path)


def summarize(events: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        user = event.get("user") or ""
        if event.get("source") == "t001-confinement":
            continue
        if user.startswith("ds-") or user in {"native", "t001_check", "trino"}:
            groups[(event.get("run") or "", user)].append(event)

    report = []
    for (run, user), items in sorted(groups.items()):
        walls = [float(e.get("wall_time") or 0) for e in items]
        durations = [duration_ns(e) for e in items]
        runs = [t / 1e9 for t in durations if t is not None]
        complete = len(runs) == len(items)
        report.append(
            {
                "run": run,
                "user": user,
                "queries": len(items),
                "failed": sum(1 for e in items if e.get("state") != "FINISHED"),
                "failures": sorted({str(e["failure"]) for e in items if e.get("failure")}),
                "wall_seconds_total": round(sum(walls), 1),
                "wall_seconds_max": round(max(walls), 2),
                "run_seconds_max": round(max(runs), 2) if complete else None,
                "queued_seconds_max": round(max(float(e.get("queued_time") or 0) for e in items), 2),
                "over_statement_timeout": sum(1 for r in runs if r > STATEMENT_TIMEOUT_S)
                if complete
                else None,
                "max_running_at_once": peak(items, "execution_start_time"),
                "max_outstanding": peak(items, "create_time"),
                "physical_input_rows_total": sum(int(e.get("physical_input_rows") or 0) for e in items),
                "output_rows_max": max(int(e.get("output_rows") or 0) for e in items),
            }
        )
    return {
        "limits": {
            "statement_timeout_s": STATEMENT_TIMEOUT_S,
            "max_concurrent_per_source": MAX_CONCURRENT_PER_SOURCE,
            "row_limit": None,
            "daily_query_budget": None,
        },
        "by_run_and_user": report,
        "all_logged_events_peak": peak(events, "execution_start_time"),
        "peak_by_recorded_input_catalog": peaks_by_catalog(events),
    }


def instant_ns(value: str) -> int:
    """Preserve Trino's nanoseconds for ordering near adjacent admission slots."""
    match = (
        re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,9}))?(Z|[+-]\d\d:[0-5]\d)", value)
        if isinstance(value, str)
        else None
    )
    if not match:
        raise ValueError("Invalid coordinator instant.")
    second, fraction, offset = match.groups()
    delta = datetime.fromisoformat(second + offset) - datetime(1970, 1, 1, tzinfo=UTC)
    return (delta.days * 86400 + delta.seconds) * 10**9 + int((fraction or "").ljust(9, "0"))


def _interval(event: dict, field: str) -> tuple[int, int] | None:
    if field not in ("execution_start_time", "create_time"):
        raise ValueError("Unsupported interval.")
    if any(event.get(k) is None for k in ("create_time", field, "end_time")):
        return None
    start, end = instant_ns(event[field]), instant_ns(event["end_time"])
    if not instant_ns(event["create_time"]) <= start <= end:
        raise ValueError("Inconsistent coordinator interval.")
    return start, end


def duration_ns(event: dict) -> int | None:
    span = _interval(event, "execution_start_time")
    return None if span is None else span[1] - span[0]


def peak(events: list[dict], field: str) -> int | None:
    """Count half-open intervals. Missing execution evidence makes a peak unknown."""
    points = []
    complete = True
    for event in events:
        span = _interval(event, field)
        if span is None:
            complete = False
        elif span[0] != span[1]:
            points.extend(((span[0], 1), (span[1], -1)))
    if not complete or not events:
        return None
    current = high = 0
    for _, step in sorted(points):
        current += step
        high = max(high, current)
    return high


def peaks_by_catalog(events: list[dict]) -> dict[str, int | None]:
    """Only the physical inputs Trino reported, across users and labels."""
    catalogs: dict[str, list[dict]] = defaultdict(list)
    for event in events:
        names = event.get("catalogs")
        if not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names):
            raise ValueError("Missing or invalid event catalogs.")
        for name in set(names):
            catalogs[name].append(event)
    return {k: peak(v, "execution_start_time") for k, v in sorted(catalogs.items())}


if __name__ == "__main__":
    main()
