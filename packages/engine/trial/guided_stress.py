"""Additional populations for fixed B proposals. No prompts or proposal changes."""

from __future__ import annotations

from datetime import date
from functools import lru_cache

from trial.guided_data import DOMAINS
from trial.guided_pressure import population
from trial.guided_requests import verified
from trial.guided_truth import compare
from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_requests import TYPES, release

PROTOCOL = "d141f813dcc6e1682894c7260f50a4baa56bf1f9565b6b7ffc028668f2423825"


@lru_cache
def source(d: int, k: int) -> tuple[list[tuple], tuple]:
    verified("stress.md", PROTOCOL)
    _check(d in DOMAINS and k in (0, 1))
    rows = sorted(population(d, k))
    return rows, compare(d, rows)


def statements(d: int, k: int) -> tuple[str, str, str, str]:
    rows, _ = source(d, k)
    r = release(d)
    table = f"memory.ops.pressure_{d}_{k}"

    def cell(x, kind):
        if kind == "boolean":
            return "TRUE" if x else "FALSE"
        return literal(date.fromisoformat(x) if kind == "date" else x, kind)

    data = ",".join("(" + ",".join(cell(x, t) for x, t in zip(row, TYPES, strict=True)) + ")" for row in rows)
    columns = ", ".join(r.fields)
    fields = ", ".join(f"CAST({c} AS {t}) AS {c}" for c, t in zip(r.fields, TYPES, strict=True))
    select = f"SELECT {fields} FROM (VALUES {data}) AS src({columns})"
    source_sql = f"SELECT {columns} FROM {table}"
    return (
        select,
        f"CREATE TABLE {table} AS ",
        source_sql,
        f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS ",
    )


STRESS = "cf9bdb2b867e0544d3f6902297bfd7d6a62e9ed66da44a4353e0f8cc66c6c502"


def report() -> dict:
    from collections import Counter

    from trial.guided_requests import ARMS
    from trial.guided_rounds import CALLS, assemble_rounds, effective
    from trial.guided_score import grade, read, records
    from trial.postgres_load import _sha, _strict
    from trial.service_score import _statement
    from trial.typed_stats import _timings

    jobs = effective(*assemble_rounds(list(records("calls.jsonl", CALLS)), peers=False))
    seen: set[str] = set()
    stream = records("stress.jsonl", STRESS)
    decisions: dict[int, list[dict]] = {}
    traces: dict[int, list[dict]] = {}
    size = 0
    for d in DOMAINS:
        for k in (0, 1):
            rows, _ = source(d, k)
            size += len(rows)
            setup = next(stream)
            _check(setup["domain"] == d and setup["k"] == k and setup["source"] == _sha(_strict(rows)))
            events = iter(setup["audit"])
            sql, create, select, view = statements(d, k)
            _statement(events, seen, sql, create)
            _statement(events, seen, select, view)
            _statement(events, seen, "SELECT * FROM " + release(d).table, catalogs=("memory",))
            _check(next(events, None) is None)
            for i, (job, end) in enumerate(jobs):
                if job["domain"] != d:
                    continue
                row = next(stream)
                _check(row["index"] == i and row["k"] == k and row["call"] == end["index"])
                decisions.setdefault(i, []).append(read(row, job, end, seen))
                traces.setdefault(i, []).append(row)
    _check(next(stream, None) is None)
    outputs = []
    for i, (job, end) in enumerate(jobs):
        d, pos = map(int, job["id"].split("-"))
        left, right = [source(d, k)[1][pos] for k in (0, 1)]
        if isinstance(left, str):
            _check(left == right)
            target = left
        else:
            _check(type(right) is int and left != right)
            target = [left, right]
        outputs.append(grade(job, end, decisions[i], traces[i], target))
    paths = {}
    for arm in ARMS:
        group = [s for s in outputs if s["arm"] == arm]
        _check(len(group) == 76 and sum(s["supported"] for s in group) == 60)
        paths[arm] = dict(
            verdicts=dict(Counter(s["verdict"] for s in group)),
            outcomes={s["id"]: s["verdict"] for s in group},
            read_ms=_timings([ms for s in group for ms in s["read_ms"]]),
        )
    return dict(events=len(seen), rows=size, paths=paths)


if __name__ == "__main__":
    import json

    print(json.dumps(report(), sort_keys=True, allow_nan=False))
