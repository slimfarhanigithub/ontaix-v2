"""Split mill postings and nursery movements with itemized quantities and values."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from random import Random

from trial.postgres_load import _check
from trial.release_view import literal
from trial.typed_data import NOTES
from trial.typed_requests import release

DOMAINS = (28, 29)
SEEDS = (80317, 82339, 84811)
EXCLUDED = {28: ("Stone", "Westport"), 29: ("Palm", "Orchid")}
_NOTES = NOTES + ("O'Brien", "HOLD ", "hold", "XHOLD", "\n", "\t \t", "", None)
_STARTS = (date(2024, 2, 28), date(2024, 12, 30), date(2025, 4, 29))


def _events(domain: int, seed: int, rng: Random) -> list[tuple]:
    r = release(domain)
    size = (250, 470, 700)[SEEDS.index(seed)]
    ids = rng.sample(range(10000, 1000000), size + size // 4)
    rows = []
    entity = 0
    while len(rows) < len(ids):
        entity += 1
        boundary = entity <= len(_STARTS)
        if boundary:
            start = _STARTS[entity - 1]
            count = 10
        else:
            start = date(2025, 1, 1) + timedelta(days=rng.randrange(-540, 540))
            count = rng.choice((1, 1, 2, 3, 5, 7, 8, 10, 12))
        for j in range(min(count, len(ids) - len(rows))):
            i = len(rows)
            if boundary and j == 1:  # Identical released facts with distinct primary keys.
                rows.append((ids[i], *rows[-1][1:]))
                continue
            gap = (0, 0, 1, 1, 1, 2, 3, 7, 8, 9)[j] if boundary else rng.randrange(entity % 13 + 1)
            day = start + timedelta(days=gap)
            code = rng.choice(r.states)[1]
            units = rng.choice((0, 1, 4, 9, 10, 24, 50, 96, rng.randrange(300)))
            cents = rng.choice((-8401, -1250, -1, 0, 1, 375, 2400, 9999, rng.randrange(-3800, 18500)))
            note = rng.choice(_NOTES)
            areas = EXCLUDED[domain] if i % 5 == 4 else r.permitted_areas
            rows.append((ids[i], entity, day, code, units, cents, note, rng.choice(areas)))
    return rows


@lru_cache
def sources(domain: int, seed: int) -> tuple[tuple, tuple]:
    _check(domain in DOMAINS and seed in SEEDS)
    rng = Random(seed * 101 + domain)
    headers, details = [], []
    for i, k, day, code, units, cents, note, area in _events(domain, seed, rng):
        if domain == 28:
            headers.append((i, k, day, code, area))
            details.append((i, units, cents, note))
        else:
            headers.append((i, k, day, code, note, area))
            for _ in range(rng.randint(1, 3)):
                pots, value = rng.randint(0, units), rng.randint(-600, 2400)
                details.append((i, pots, value))
                units -= pots
                cents -= value
            details.append((i, units, cents))
    rng.shuffle(headers)
    rng.shuffle(details)
    return tuple(headers), tuple(details)


def inputs(domain: int, seed: int) -> list[tuple]:
    headers, details = sources(domain, seed)
    permitted = release(domain).permitted_areas
    result = []
    if domain == 28:
        amounts = {i: (units, cents, note) for i, units, cents, note in details}
        for i, k, day, code, area in headers:
            if area in permitted:
                units, cents, note = amounts[i]
                flag = "HOLD" in (note or "").split("\n")
                result.append((i, k, day.isoformat(), code, units, cents, note, area, flag))
    else:
        totals = defaultdict(lambda: [0, 0])
        for i, pots, value in details:
            totals[i][0] += pots
            totals[i][1] += value
        for i, k, day, code, note, area in headers:
            if area in permitted and i in totals:
                flag = not (note or "").strip(" \t")
                result.append((i, k, day.isoformat(), code, *totals[i], note, area, flag))
    return sorted(result)


def _install(table: str, keys: tuple, rows: tuple) -> tuple[str, str]:
    def cell(value):
        if isinstance(value, int):
            return str(value)
        return literal(value, "date" if isinstance(value, date) else "varchar")

    values = ",".join("(" + ",".join(map(cell, row)) + ")" for row in rows)
    types: dict[str, str] = dict.fromkeys(("activity", "action_code", "note", "mill", "nursery"), "varchar")
    types.update(production_day="date", movement_day="date")
    fields = ", ".join(f"CAST({c} AS {types.get(c, 'bigint')}) AS {c}" for c in keys)
    query = f"SELECT {fields} FROM (VALUES {values}) AS src({','.join(keys)})"
    return query, f"CREATE TABLE {table} AS "


def statements(domain: int, seed: int) -> tuple[list[tuple[str, str]], str, str]:
    headers, details = sources(domain, seed)
    r = release(domain)
    permitted = ", ".join(literal(v, "varchar") for v in r.permitted_areas)
    if domain == 28:
        head, body = f"memory.ops.posting_log_{seed}", f"memory.ops.posting_totals_{seed}"
        head_keys = (*r.fields[:4], "mill")
        body_keys = ("posting_id", "sheet_count", "cost_cents", "note")
        select = (
            "SELECT h.posting_id, h.batch_id, h.production_day, h.activity, d.sheet_count, "
            "d.cost_cents, d.note, h.mill, "
            "COALESCE(contains(split(d.note, chr(10)), 'HOLD'), FALSE) AS verified_condition "
            f"FROM (SELECT * FROM {head} WHERE mill IN ({permitted})) h "
            f"JOIN {body} d ON h.posting_id = d.posting_id"
        )
    else:
        head, body = f"memory.ops.movement_log_{seed}", f"memory.ops.movement_items_{seed}"
        head_keys = (*r.fields[:4], "note", "nursery")
        body_keys = ("movement_id", "line_pots", "line_cents")
        select = (
            "SELECT h.movement_id, h.lot_id, h.movement_day, h.action_code, d.pot_count, "
            "d.value_cents, h.note, h.nursery, "
            "COALESCE(replace(replace(h.note, ' ', ''), chr(9), ''), '') = '' AS verified_condition "
            f"FROM (SELECT * FROM {head} WHERE nursery IN ({permitted})) h "
            "JOIN (SELECT movement_id, sum(line_pots) AS pot_count, sum(line_cents) AS value_cents "
            f"FROM {body} GROUP BY movement_id) d ON h.movement_id = d.movement_id"
        )
    install = [_install(head, head_keys, headers), _install(body, body_keys, details)]
    return install, select, f"CREATE OR REPLACE VIEW {r.table} SECURITY INVOKER AS "
