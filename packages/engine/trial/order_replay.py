"""Verify the recorded Trino reads against current compiled controls and both references."""

from __future__ import annotations

import json
from collections.abc import Iterator

from trial.composed_score import inspect
from trial.guided_requests import ROOT as GUIDED
from trial.meter_score import verify_event
from trial.order_controls import DOMAINS, POPULATIONS, controls, source, statements
from trial.postgres_load import _check, _sha, _strict
from trial.service_score import _statement
from trial.typed_requests import release
from trial.typed_stats import _timings

ROOT = GUIDED.parent / "ordered-controls"
ARCHIVE = "a8848252668ba122c13242402984c3b5e4735ac749ced2e6feb6ed4264a8ebcf"


SCALE = "1cc88c49bba7237bad1a0880ed467aa4c5109813e64ae3d31564415bf20259e1"


IRREGULAR = "8591ed7fe489c415a8adc51d9e7f5ac7679cd375cd9396489ed7155429e26b5c"


def observations(dataset: str = "controls") -> Iterator[dict]:
    name, pin = {
        "controls": ("observations.jsonl", ARCHIVE),
        "scale": ("scale.jsonl", SCALE),
        "irregular": ("irregular.jsonl", IRREGULAR),
    }[dataset]
    data = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return (json.loads(line) for line in data.splitlines())


def begin(stream: Iterator[dict], seen: set[str]) -> None:
    first = next(stream)
    (event,) = first["audit"]
    _check(first["schema"] == "memory")
    verify_event(event, seen, "CREATE SCHEMA memory.ops", "t001_setup")


def fixture(
    record: dict, d: int, rows: list[tuple], commands: tuple[str, str, str, str], seen: set[str]
) -> None:
    _check(record["source"] == _sha(_strict(rows)))
    events = iter(record["audit"])
    create, ctas, filtered, view = commands
    _statement(events, seen, create, ctas)
    _statement(events, seen, filtered, view)
    _statement(events, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",))
    _check(next(events, None) is None)


def read(rec: dict, d: int, calc: dict, seen: set[str]) -> int:
    draft = inspect(rec, dict(domain=d, arm="composed"), dict(calculation=calc), False, seen)
    _check("sql" in draft and len(rec["audit"]) == 3)
    [[actual]] = rec["rows"]
    _check(type(actual) is int)
    return actual


def replay(stream: Iterator[dict]) -> dict:
    seen: set[str] = set()
    begin(stream, seen)
    ms = []
    visible = 0
    new = 0
    exact = 0
    outcomes: dict[str, list[int]] = {}
    for d in DOMAINS:
        for k in POPULATIONS:
            rows, expected = source(d, k)
            visible += len(rows)
            if k >= 5:
                new += len(rows)
            row = next(stream)
            _check(row["domain"] == d and row["k"] == k)
            fixture(row, d, rows, statements(d, k), seen)
            for position, calc in controls(d).items():
                rec = next(stream)
                _check(rec["domain"] == d and rec["k"] == k and rec["position"] == position)
                actual = read(rec, d, calc, seen)
                _check(type(expected[position]) is int)
                exact += int(actual == expected[position])
                outcomes.setdefault(f"{d}-{position:02}", []).append(actual)
                ms.append(rec["audit"][-1]["ns"] / 1e6)
    _check(next(stream, None) is None and len(outcomes) == 8)
    return dict(
        correct=exact, events=len(seen), visible=visible, new_rows=new, answers=outcomes, read_ms=_timings(ms)
    )


def large(*, irregular: bool = False) -> dict:
    from trial.order_scale import SIZES, calculations, reference, sql, visible

    stream = observations("irregular" if irregular else "scale")
    seen: set[str] = set()
    begin(stream, seen)
    scores = {}
    for n in range(5, 12) if irregular else SIZES:
        rows = source(29, n)[0] if irregular else visible(n)
        row = next(stream)
        _check(row["n"] == n)
        fixture(row, 29, rows, statements(29, n) if irregular else sql(n), seen)
        expected = reference(rows)
        answers = {}
        for key, calc in calculations().items():
            rec = next(stream)
            _check(rec["n"] == n and rec["key"] == key)
            actual = read(rec, 29, calc, seen)
            answers[key] = dict(
                actual=actual, correct=actual == expected[key], ms=rec["audit"][-1]["ns"] / 1e6
            )
        scores[str(n)] = dict(visible=len(rows), answers=answers)
    _check(next(stream, None) is None)
    return dict(events=len(seen), populations=scores)


if __name__ == "__main__":
    print(
        json.dumps(
            dict(controls=replay(observations()), scale=large(), irregular=large(irregular=True)),
            sort_keys=True,
            allow_nan=False,
        )
    )
