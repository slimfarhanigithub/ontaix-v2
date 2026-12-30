"""Recreate the primary releases and two fresh stress populations per domain."""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

from ontaix_engine.models.catalog import TableRef
from trial import locker_score, meter_score, service_score, station_score
from trial import service_catalogs as service
from trial.event_correction import DOMAINS
from trial.postgres_load import _check
from trial.release_view import literal

EXTRA = (18371, 31607)
STATES = {"meters": "AQR", "stops": "TCL", "lockers": "KWF", "service": ("Passed", "Failed", "Pending")}


def seeds(domain: str) -> tuple[int, ...]:
    return DOMAINS[domain].SEEDS + EXTRA


def fields(domain: str) -> dict[TableRef, tuple]:
    if domain == "service":
        return service.FIELDS
    study = DOMAINS[domain]
    return {study.REF: study.FIELDS}


def rows(domain: str, seed: int) -> dict[TableRef, list[tuple]]:
    """Later populations use independent shuffles and ID order unrelated to date."""
    _check(seed in seeds(domain))
    ref = next(iter(fields(domain)))
    if seed not in EXTRA:
        if domain == "service":
            units, visits = service.rows(seed)
            return {service.VISITS: visits, service.UNITS: units}
        return {ref: DOMAINS[domain].rows(seed)}
    size = (13, 127)[EXTRA.index(seed)]
    rng = Random(seed + list(DOMAINS).index(domain))
    keys = rng.sample(range(100, 4800), size + (5 if domain == "service" else 0))
    ids = rng.sample(range(30000, 900000), len(keys) * 9)
    units = []
    data = []
    for i, key in enumerate(keys):
        if domain == "service" and i < size:
            units.append((key, ("Coast", "Hill")[i % 2]))
            if i < 2:
                continue
        days = [0, 0, 0] if i % 7 == 3 else [0] if i % 7 == 4 else [0, 0, 1, 1, 7, 7, 7]
        start = date(2026, 1, 1) + timedelta(days=rng.randrange(310))
        for j, day in enumerate(days):
            status = STATES[domain][(i + (j if i % 5 else 0)) % 3]
            charge = (0, 120, 120, 350, 2400, 68000, 12)[(i + j) % 7]
            extra = ()
            if domain == "lockers":
                extra = (rng.choice(("Elm", "Oak")),)
            elif domain == "stops":
                extra = (rng.choice(("East", "West")),)
            data.append((ids.pop(), key, start + timedelta(days=day), status, charge, *extra))
    rng.shuffle(data)
    if domain != "service":
        return {ref: data}
    rng.shuffle(units)
    return {ref: data, service.UNITS: units}


def reference(domain: str, seed: int) -> dict[str, int]:
    sample = rows(domain, seed)
    data = sample[next(iter(fields(domain)))]
    if domain == "meters":
        result = meter_score.sqlite_all(data)
        other = {
            k: meter_score.select(data, spec) for k, spec in meter_score.rules().items() if k.startswith("A")
        }
    elif domain == "stops":
        station_score.verify_rules()
        result = station_score.sqlite_answers(data)
        other = station_score.python_answers(data)
    elif domain == "lockers":
        locker_score.verify_packet()
        result = locker_score.sqlite_all(data)
        other = locker_score.select(data)
    else:
        _check(domain == "service")
        units = sample[service.UNITS]
        result = service_score.sqlite_answers(units, data)
        other = {
            k: service_score.select(units, data, spec)
            for k, spec in service_score.rules().items()
            if k.startswith("A")
        }
    _check(result == other)
    return result


def inputs(domain: str, seed: int, ref: TableRef) -> list[list]:
    return sorted([v.isoformat() if isinstance(v, date) else v for v in r] for r in rows(domain, seed)[ref])


def statements(domain: str, seed: int, ref: TableRef) -> tuple[str, str, str, str, str]:
    spec = fields(domain)[ref]
    data = rows(domain, seed)[ref]
    values = ",".join(
        "(" + ",".join(literal(value, f[2]) for value, f in zip(r, spec, strict=True)) + ")" for r in data
    )
    names = ",".join(f[1] for f in spec)
    projection = ",".join(f"CAST({n} AS varchar) AS {n}" if t == "varchar" else n for _, n, t in spec)
    body = f"SELECT {projection} FROM (VALUES {values}) AS d({names})"
    name = ref.qualified
    stage = f"{name}_{seed}"
    return (
        body,
        f"CREATE TABLE {stage} AS ",
        f"SELECT * FROM {stage}",
        f"CREATE OR REPLACE VIEW {name} SECURITY INVOKER AS ",
        f"SELECT * FROM {name}",
    )


def metadata(domain: str, ref: TableRef) -> str:
    _check(ref in fields(domain))
    return (
        "SELECT table_schema, table_name, column_name, data_type "
        f'FROM "{ref.source}".information_schema.columns '
        f"WHERE (table_schema = 'ops' AND table_name IN ('{ref.table}')) "
        "ORDER BY table_schema, table_name, ordinal_position"
    )
