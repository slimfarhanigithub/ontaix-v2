"""Generate independent normalized sources for two separately authorized views."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_data import NOTES
from trial.typed_requests import release

SEEDS = (17681, 37633, 58631)
DOMAINS = (24, 25)


@lru_cache
def sources(domain: int, seed: int) -> tuple[tuple, ...]:
    _check(domain in DOMAINS and seed in SEEDS)
    count = (64, 107, 171)[SEEDS.index(seed)]
    rng = Random(400000 * domain + seed)
    reg, attempts, parts = [], [], []
    ids = rng.sample(range(10000, 800000), 10 * count)
    r = release(domain)
    for k in range(1, count + count // 7):
        if k <= count:
            reg.append((k, r.areas[k % 3]) if domain == 24 else (k, f"M-{k:05}"))
        if k % 9 == 0:
            continue
        base = date(2026, 3, 10) + timedelta(days=rng.randrange(-366, 366))
        for j in range(8 if k < 7 else rng.randrange(1, 10)):
            serial = ids.pop()
            day = base + timedelta(days=j // 3 if k < 7 else rng.randrange(1 + k % 7))
            state = (j + k) % 3 if k < 7 else rng.randrange(3)
            units = rng.choice((0, 9, 10, 11, 19, 20, 21, 49, 50, 51, 100, rng.randrange(300)))
            total = rng.choice((0, 499, 500, 501, 999, 1000, 1001, 4999, 5000, 5001, rng.randrange(15000)))
            note = rng.choice(NOTES + ("O'Brien", "Needs review"))
            row = (serial, k, day, r.states[state][1], units)
            if domain == 24:
                attempts.append((*row, total, note))
            else:
                attempts.append((*row, note, rng.choice(r.areas)))
                if total:
                    split = rng.randrange(total + 1)
                    if j % 3 == 0:
                        parts.extend(((serial, split), (serial, total - split)))
                    else:
                        parts.append((serial, total))
    for rows in (reg, attempts, parts):
        rng.shuffle(rows)
    return (tuple(reg), tuple(attempts), tuple(parts)) if parts else (tuple(reg), tuple(attempts))


def inputs(domain: int, seed: int) -> list[tuple]:
    register, events, *charges = sources(domain, seed)
    members = dict(register)
    costs = Counter()
    if charges:
        for i, amount in charges[0]:
            costs[i] += amount
    result = []
    for i, k, day, state, quantity, x, y in events:
        if k not in members:
            continue
        if domain == 24:
            cost, note, area = x, y, members[k]
            flagged = note is None or not note.strip(" \t")
        else:
            cost, note, area = costs[i], x, y
            flagged = "HOLD" in (note or "").split("\n")
        result.append((i, k, day.isoformat(), state, quantity, cost, note, area, flagged))
    return sorted(result)


def statements(domain: int, seed: int) -> tuple[list[tuple[str, str]], str, str]:
    r = release(domain)
    keys = ("bins", "stops") if domain == 24 else ("catalogue", "captures", "charges")
    names = [f"memory.ops.{key}_{seed}" for key in keys]
    fields = (
        ("bin_id,district", "stop_id,bin_id,stop_day,outcome,kilograms,fee_cents,note")
        if domain == 24
        else (
            "manuscript_id,inventory",
            "attempt_id,manuscript_id,scan_day,result,pages,note,studio",
            "attempt_id,amount",
        )
    )
    tables = []
    for table, columns, rows in zip(names, fields, sources(domain, seed), strict=True):
        values = ",".join("(" + ",".join(literal(v, "varchar") for v in row) + ")" for row in rows)
        cols = ", ".join(
            f"CAST({c} AS varchar) AS {c}"
            if c in ("outcome", "note", "result", "studio", "district", "inventory")
            else c
            for c in columns.split(",")
        )
        sql = f"SELECT {cols} FROM (VALUES {values}) AS src({columns})"
        tables.append((sql, f"CREATE TABLE {table} AS "))
    if domain == 24:
        joined = (
            "SELECT s.stop_id, s.bin_id, s.stop_day, s.outcome, s.kilograms, s.fee_cents, s.note, "
            "b.district, replace(replace(coalesce(s.note, ''), ' ', ''), chr(9), '') = '' "
            f"AS verified_condition FROM {names[1]} s JOIN {names[0]} b ON s.bin_id = b.bin_id"
        )
    else:
        joined = (
            "SELECT s.attempt_id, s.manuscript_id, s.scan_day, s.result, s.pages, "
            "coalesce(c.total, BIGINT '0') AS charge_cents, s.note, s.studio, "
            "contains(split(coalesce(s.note, ''), chr(10)), 'HOLD') AS verified_condition "
            f"FROM {names[1]} s JOIN {names[0]} b ON s.manuscript_id = b.manuscript_id "
            f"LEFT JOIN (SELECT attempt_id, sum(amount) AS total FROM {names[2]} GROUP BY attempt_id) c "
            "ON s.attempt_id = c.attempt_id"
        )
    return tables, joined, f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS "
