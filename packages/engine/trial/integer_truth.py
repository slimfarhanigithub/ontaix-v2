"""Agreement of two new references on six independent, visibility-scoped inputs per domain."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import date
from functools import lru_cache

from trial.holdout_requests import verified
from trial.integer_population import population
from trial.integer_reference import answers as python
from trial.integer_requests import DOMAINS, PAIRED, ROOT, linked, release, spec
from trial.postgres_load import _check
from trial.related_fixture import commands, install, project, scoped
from trial.typed_reference import is_flag
from trial.typed_requests import TYPES

SEEDS = tuple(range(6))
SQL_PIN = "f92ef725f97a2cb035662c1f0c8b8ec8c4904761af1b40be047042d075d588a6"


@lru_cache
def fixture(d: int, seed: int) -> tuple[tuple, list]:
    _check(d in DOMAINS and seed in SEEDS)
    parents, details = population(d, seed)
    _check((parents, details) == population(d, seed))
    r = release(d)
    _check(0 < len(details) <= 420 and len({row[0] for row in details}) == len(details))
    _check(any(row[7] not in r.permitted_areas for row in details))
    for key, entity, day, code, units, cents, note, area, flag in details:
        _check(type(key) is int and key > 0 and (type(entity) is int or (d in PAIRED and entity is None)))
        _check(date.fromisoformat(day).isoformat() == day and code in dict(r.states).values())
        _check(type(units) is type(cents) is int and 0 <= units <= 1000 and abs(cents) <= 99999)
        _check(type(area) is str and (note is None or type(note) is str))
        _check(flag is is_flag(note, r.definition))
    number = 10 * d + seed
    if d in PAIRED:
        b = linked(d)
        _check(any(row[3] not in b.permitted_zones for row in parents))
        _check(all(type(row[2]) is int and abs(row[2]) <= 99999 for row in parents))
        rows = project(b, parents, details)
        parts = commands(b, parents, details, number)
        allowed = {row[0] for row in parents if row[3] in b.permitted_zones}
        all_ids = {row[0] for row in parents}
        _check(any(row[1] not in all_ids and row[7] in r.permitted_areas for row in details))
        _check(any(row[1] in all_ids - allowed and row[7] in r.permitted_areas for row in details))
    else:
        _check(not parents)
        rows = (sorted(row for row in details if row[7] in r.permitted_areas),)
        parts = [
            install(r.table, r.fields, TYPES, details, scoped(r.fields[7], r.permitted_areas), number * 2)
        ]
    _check(bool(rows[-1]) == (seed != 0))
    return rows, parts


def sqlite_answers(d: int, inputs: tuple) -> list[int]:
    p = spec(d)
    statements = json.loads(verified("references.json", SQL_PIN, folder=ROOT))[d - 38]
    tables = [(p["table"], p["columns"])]
    if d in PAIRED:
        tables.insert(0, (p["parent_table"], p["parent_fields"]))
    result = []
    with closing(sqlite3.connect(":memory:")) as db:
        for (name, fields), rows in zip(tables, inputs, strict=True):
            db.execute(f"CREATE TABLE {name} ({','.join(fields)})")
            db.executemany(f"INSERT INTO {name} VALUES ({','.join('?' * len(fields))})", rows)
        db.execute("PRAGMA query_only=ON")
        for stmt in statements:
            _check(stmt.startswith(("SELECT ", "WITH ")))
            [(value,)] = db.execute(stmt).fetchall()
            _check(type(value) is int)
            result.append(value)
    return result


@lru_cache
def reference(d: int, seed: int) -> tuple[int, ...]:
    rows, _ = fixture(d, seed)
    py = python(d, rows[0] if d in PAIRED else [], rows[-1])
    sql = sqlite_answers(d, rows)
    _check(len(py) == len(sql) == 9 and all(type(v) is int for v in py) and py == sql)
    return tuple(sql)


FIXTURES = "d89875ff74ff2d4ec831dd5a32e72b5a112ec59423399c8bbe8f81b923882edf"


def verify_inputs() -> None:
    from trial.postgres_load import _sha
    from trial.suggestion_catalog import compact

    bundle = [(d, s, fixture(d, s), reference(d, s)) for d in DOMAINS for s in SEEDS]
    _check(_sha(compact(bundle)) == FIXTURES)


# Only apply after the response handler has ruled out competing proposals.
GAPS = {
    (38, 9): ("electricity", "kilowatt hour", "kilowatt hours"),
    (39, 9): ("insured cargo value", "insured cargo values", "insured value", "insured values"),
    (40, 9): ("wage", "wages"),
    (38, 10): ("cobalt",),
    (39, 10): ("calder",),
    (40, 10): ("museum",),
}


def names_gap(domain: int, index: int, missing: list[str]) -> bool:
    """Check a validated refusal's terms. Local prechecks are scored separately."""
    import re

    terms = GAPS[(domain, index)]
    for name in missing:
        words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).casefold()
        normalized = " ".join(re.sub(r"[_-]", " ", words).split())
        if any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in terms):
            return True
    return False
