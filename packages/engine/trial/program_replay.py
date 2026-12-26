"""Audit event program development evidence without executing any stored SQL."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator

from ontaix_engine.analytics.event_program import compile_program, pair_value
from trial import pair_events, program_events
from trial.meter_score import verify_event
from trial.postgres_load import _check, _sha, _strict
from trial.program_events import ALL, DOMAINS, NEW, ROOT, queries, references, sample
from trial.service_score import _statement
from trial.shape_requests import linked, release
from trial.typed_literal import materialize
from trial.typed_stats import _timings

PAIRS = "bb80114ec586aa74551b9890d27d7d38d8872320845b3bfb87c079e7a1fd633d"
PROGRAMS = "24ec25e489e460c06594e8785765130af001597e29b4cb512f6b7acf882be99d"


def records(name: str, pin: str, seen: set[str], *, root=ROOT) -> Iterator[dict]:
    data = (root / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    rows = iter(json.loads(line) for line in data.splitlines())
    row = next(rows)
    _check(row["schema"] == "memory")
    (evt,) = row["audit"]
    verify_event(evt, seen, "CREATE SCHEMA memory.ops", "t001_setup")
    return rows


def snapshot(row: dict, d: int, inputs: tuple, commands: list, seen: set[str]) -> None:
    _check(row["domain"] == d and row["source"] == _sha(_strict(inputs)))
    stream = iter(row["audit"])
    for j, parts in enumerate(commands):
        for stmt, extra in parts[:-2]:
            _statement(stream, seen, stmt, extra)
        _statement(stream, seen, *parts[-2], catalogs=("memory",))
        _statement(stream, seen, *parts[-1], catalogs=("memory",) * (len(parts) - 3 + j))
    _check(next(stream, None) is None)


def read(row: dict, sql: str, seen: set[str]) -> float:
    stream = iter(row["audit"])
    sources = row["audit"][-1]["inputs"]
    _check(bool(sources) and set(sources) == {"memory"})
    _statement(stream, seen, sql, catalogs=tuple(sources))
    _check(next(stream, None) is None)
    return row["audit"][-1]["ns"] / 1e6


def pairs(seen: set[str]) -> dict:
    stream = records("pairs.jsonl", PAIRS, seen)
    start = len(seen) - 1
    times = []
    values = {}
    for key in pair_events.SAMPLES:
        d, inputs, commands, tasks = pair_events.sample(key)
        row = next(stream)
        _check(row["key"] == key)
        snapshot(row, d, inputs, commands, seen)
        r = linked() if d == 31 else release(d)
        answers = []
        for i, (p, expected) in enumerate(tasks):
            row = next(stream)
            _check(row["key"] == key and row["domain"] == d and row["index"] == i)
            sql = materialize(compile_program(p, r))
            times.append(read(row, sql, seen))
            rows = row["rows"]
            if expected is None:
                _check(rows == [[None]])
            else:
                _check(pair_value(rows) == expected)
            answers.append(rows[0][0])
        values[str(key)] = answers
    _check(next(stream, None) is None and len(times) == 30)
    return dict(events=len(seen) - start, values=values, ms=_timings(times))


def controls(seen: set[str]) -> dict:
    start = len(seen)
    stream = records("programs.jsonl", PROGRAMS, seen)
    durations = []
    misses = []
    tally: Counter = Counter()
    by_id: dict[str, list[int]] = {}
    for d in DOMAINS:
        for seed in ALL:
            inputs, commands = sample(d, seed)
            expected = references(d, seed)
            row = next(stream)
            _check(row["seed"] == seed)
            snapshot(row, d, inputs, commands, seen)
            for key, category, sql in queries(d, seed):
                row = next(stream)
                _check((row["domain"], row["seed"], row["key"], row["category"]) == (d, seed, key, category))
                durations.append(read(row, sql, seen))
                want = expected[int(key.split("-")[1])]
                _check(type(want) is int)
                rows = row["rows"]
                _check(isinstance(rows, list) and len(rows) == len(rows[0]) == 1)
                got = rows[0][0]
                by_id.setdefault(key, []).append(got)
                if got != want or type(got) is not int:
                    misses.append(dict(key=key, seed=seed, expected=want, observed=got, category=category))
                else:
                    tally[category] += 1
    _check(next(stream, None) is None and len(durations) == 416 and len(by_id) == 64)
    _check(
        all(
            len(by_id[k]) == len(NEW if c == "carried" else ALL)
            for k, (c, _) in program_events.plans().items()
        )
    )
    return dict(
        events=len(seen) - start, exact=dict(tally), values=by_id, misses=misses, ms=_timings(durations)
    )


def report() -> dict:
    seen: set[str] = set()
    return dict(pairs=pairs(seen), controls=controls(seen), events=len(seen))


if __name__ == "__main__":
    print(json.dumps(report(), allow_nan=False, sort_keys=True))
