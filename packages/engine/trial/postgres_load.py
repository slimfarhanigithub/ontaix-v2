"""Audit the isolated PostgreSQL reader trial without contacting a source or executing saved SQL."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from trial.evidence_json import read_object
from trial.profile_groups import grouped_frequencies
from trial.trino_source import TrinoMetadataSource, _frequencies

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/postgres-load"
PIN = "458227ac4ab3c61aa4875bcd85f9c04673ee9895d78210e197ce120271580e5b"
REF = TableRef(source="erp", schema_name="dispatch", table="profile_keys")
TABLE = CatalogTable(
    ref=REF,
    columns=tuple(
        CatalogColumn(name=name, type=kind)
        for name, kind in [
            ("i", "integer"),
            ("band", "integer"),
            ("tier", "varchar"),
            ("group", "boolean"),
            ("service_date", "date"),
            ("all_null", "integer"),
            ("excluded", "integer"),
        ]
    ),
)
GROUPED = 'SELECT band, sum(cents) FROM erp."dispatch"."rollup" GROUP BY band'
SPLIT = " UNION ALL ".join(
    f'SELECT {i}, sum(cents) FROM erp."dispatch"."rollup" WHERE band = {i}' for i in range(4)
)


def _sha(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _check(ok: bool) -> None:
    if not ok:
        raise ValueError("Inconsistent source observations.")


def _strict(value: object) -> str:
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


RULES = {
    "protocol.txt": "7f72f9361e14f91db93a918f845411d53a8d69558819442a4e1871d88393951f",
    "frequency-protocol.txt": "bf555695fcaab4db477538aefcf8e153c4dd616aba74818b056adc09a2b49c4d",
}


def load() -> dict:
    for name, pin in RULES.items():
        _check(_sha((ROOT / name).read_text(encoding="utf-8")) == pin)
    raw = (ROOT / "measurements.json").read_text(encoding="utf-8")
    _check(_sha(raw) == PIN)
    return read_object("source measurements", raw)


class _Capture(TrinoMetadataSource):
    """Render the reader's actual statements against supplied count observations."""

    def __init__(self, observations: list[list[tuple]]) -> None:
        super().__init__()
        self.observations = observations
        self.sql: list[str] = []

    def query(self, sql: str) -> list[tuple]:
        self.sql.append(sql)
        return self.observations[len(self.sql) - 1]


def _source() -> tuple[list, list, dict[str, Counter]]:
    amounts = Counter()
    values: dict[str, Counter] = defaultdict(Counter)
    for i in range(1, 12001):
        amounts[i % 4] += (17 * i + 3) % 97
        values["band"][str(i % 4)] += 1
        if i % 7:
            values["tier"][("Express", "Standard", "")[i % 3]] += 1
        if i % 11:
            values["group"][str(i % 5 == 0).lower()] += 1
        values["service_date"][(date(2024, 2, 25) + timedelta(days=i % 12)).isoformat()] += 1
    counts = [12000, 12000, 12000]
    for field in ("band", "tier", "group", "service_date"):
        counts.extend([sum(values[field].values()), len(values[field])])
    counts.extend([max(values["service_date"]), 0, 0, 12000, len({i % 13 for i in range(1, 12001)})])
    return [[band, amounts[band]] for band in sorted(amounts)], counts, values


def templates() -> tuple[dict[str, str], dict[str, list]]:
    amounts, counts, values = _source()
    statements = {"grouped": GROUPED, "split": SPLIT, "timeout": GROUPED.replace("rollup", "delayed")}
    answers = {"grouped": amounts, "split": amounts, "timeout": [], "counts": [counts]}
    for stale, left, right in [(False, "baseline", "candidate"), (True, "stale_control", "stale_candidate")]:
        row = counts.copy()
        if stale:
            row[4] += 1
            row[5] -= 1
        expected = sorted(
            (field, v, n)
            for field, items in values.items()
            for v, n in items.items()
            if not stale or field not in ("band", "tier")
        )
        reader = _Capture([[tuple(row)], expected])
        profile = reader.profile(TABLE)
        _check(len(reader.sql) == 2)
        statements["counts"], statements[left] = reader.sql
        eligible = {p.column.name: (p.filled, p.distinct) for p in profile.columns if 0 < p.distinct <= 12}
        _check(set(eligible) == set(values))
        statements[right] = grouped_frequencies(REF, eligible)
        answers[left] = answers[right] = [list(r) for r in expected]
        _check(len(_frequencies(expected, eligible)) == (2 if stale else 4))
    return statements, answers


def _schedule(run: str) -> list[tuple[str, str, list[str]]]:
    one = ["native"]
    all_readers = ["native", "ds-erp", "t001_check"]
    if run == "setup":
        return [
            ("warm-grouped", "grouped", one),
            ("warm-split", "split", one),
            ("instrument", "split", ["ds-erp"]),
        ]
    if run == "counts":
        return [("profile-counts", "counts", one)]
    a, b = ("grouped", "split") if run == "amounts" else ("candidate", "baseline")
    first = [
        ("one-group", a, one),
        ("one-" + b, b, one),
        ("mix-group", a, all_readers),
        ("mix-" + b, b, all_readers),
    ]
    second = [(n + "-reverse", kind, readers[::-1]) for n, kind, readers in reversed(first)]
    last = (
        [("deadline", "timeout", one), ("recovery", "grouped", one)]
        if run == "amounts"
        else [("stale_control", "stale_control", one), ("stale_candidate", "stale_candidate", one)]
    )
    return first + second + last


def _validate_event(e: dict, reader: str, plan: bool, kind: str, sql: str, answer: list) -> None:
    _check(e["identity"] == reader and e["plan"] is plan and e["group"] == ["trial"])
    _check(e["sql_sha256"] == _sha(("EXPLAIN (TYPE VALIDATE) " if plan else "") + sql))
    _check(type(e["physical_rows"]) is int and e["physical_rows"] >= 0)
    _check(type(e["client_ns"]) is int and e["client_ns"] > 0)
    _check(datetime.fromisoformat(e["start"]) < datetime.fromisoformat(e["end"]))
    _check(_strict(e["rows"]) == _strict([[True]] if plan else answer))
    timeout = kind == "timeout" and not plan
    _check(e["state"] == ("FAILED" if timeout else "FINISHED"))
    _check(e["code"] == ("JDBC_ERROR" if timeout else None))
    inputs = 4 if kind in {"split", "baseline", "stale_control"} else 1
    _check(e["inputs"] == ([] if plan else ["erp"] * inputs))


def _time(event: dict, key: str) -> float:
    return 1000 * datetime.fromisoformat(event[key]).timestamp()


def _within(event: dict, millis: int) -> None:
    # Source log timestamps are rounded to milliseconds.
    _check(_time(event, "start") - 1 <= millis <= _time(event, "end") + 1)


def _peak(events: list[dict]) -> int:
    return max(sum(_time(b, "start") <= _time(a, "start") < _time(b, "end") for b in events) for a in events)


def _branches(source: dict, reads: dict[int, dict]) -> Counter[int]:
    stages: dict[int, Counter] = defaultdict(Counter)
    for index, step, stamp, micros in source["branches"]:
        _check(type(index) is int and index in reads and step in {"parse", "bind", "execute", "error"})
        _check(
            type(stamp) is int
            and type(micros) is int
            and ((micros == 0) if step == "error" else (micros > 0))
        )
        _within(reads[index], stamp)
        stages[index][step] += 1
    calls = Counter()
    for index, e in reads.items():
        n = len(e["inputs"])
        action = "error" if e["state"] == "FAILED" else "execute"
        _check(stages[index] == Counter({"parse": n, "bind": n, action: n}))
        calls[index] = stages[index]["execute"]
    _check(source["counts"].get("timeout", 0) == sum(e["state"] == "FAILED" for e in reads.values()))
    return calls


def _activity(samples: list, reads: dict[int, dict]) -> list[Counter[int]]:
    _check(len(samples) == 1160)
    previous = 0
    observed = []
    seen = set()
    for stamp, group in samples:
        _check(type(stamp) is int and stamp > previous)
        previous = stamp
        active: Counter[int] = Counter()
        for key, n in group.items():
            index = int(key)
            _check(
                str(index) == key
                and index in reads
                and type(n) is int
                and 0 < n <= len(reads[index]["inputs"])
            )
            _within(reads[index], stamp)
            active[index] = n
            seen.add(index)
        observed.append(active)
    _check(seen == set(reads))
    return observed


def audit(data: dict) -> dict:
    statements, truth = templates()
    ids = set()
    output = {}
    for run in ("setup", "amounts", "counts", "frequencies", "repeat"):
        record = data[run]
        reads: dict[int, dict] = {}
        groups: dict[str, list[int]] = defaultdict(list)
        count = 0
        for b, (name, kind, readers) in zip(record["batches"], _schedule(run), strict=True):
            _check(b["kind"] == kind and b["name"] == name)
            for i, (e, reader) in enumerate(zip(b["events"], readers * 2, strict=True)):
                plan = i < len(readers)
                _validate_event(e, reader, plan, kind, statements[kind], truth[kind])
                _check(e["id_sha256"] not in ids)
                ids.add(e["id_sha256"])
                if not plan:
                    _check(max(_time(row, "end") for row in b["events"][: len(readers)]) <= _time(e, "start"))
                    reads[count] = e
                    groups["recovery" if name == "recovery" else kind].append(count)
                count += 1
        _check(_peak(list(reads.values())) <= 2)
        if run == "setup":
            continue
        calls = _branches(record["source"], reads)
        samples = _activity(record["samples"], reads) if run in ("amounts", "repeat") else []
        report = {}
        for kind, indexes in groups.items():
            times = [reads[i]["client_ns"] / 1e6 for i in indexes]
            peaks = [sum(active[i] for i in indexes) for active in samples]
            peak_trino = _peak([reads[i] for i in indexes])
            report[kind] = dict(
                reads=len(times),
                coordinator_peak=peak_trino,
                source_peak=max(peaks) if peaks else None,
                above_two=sum(n > 2 for n in peaks) if peaks else None,
                view_calls=sum(calls[i] for i in indexes),
                median_ms=round(median(times), 2),
                max_ms=round(max(times), 2),
                physical_rows=sum(reads[i]["physical_rows"] for i in indexes),
            )
        output[run] = report
    _check(len(ids) == 116 and _strict(data) == _strict(load()))
    return output


if __name__ == "__main__":
    print(json.dumps(audit(load()), indent=2))
