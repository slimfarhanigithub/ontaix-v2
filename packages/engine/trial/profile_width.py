"""Eligibility and width study. The independent Python reference stays outside both sources."""

from __future__ import annotations

from itertools import product
from pathlib import Path

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from trial.postgres_load import _Capture, _check, _sha
from trial.profile_groups import grouped_frequencies
from trial.profile_transfer import ARMS, SOURCES
from trial.width_reference import FIELDS, LEVELS, SIZES, WIDTHS, reference

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/profile-width"
PINS = {
    "protocol.md": "e800debdc4acbe4d3beb774c14770d68a34746e20e0a35b3b61e76466db0995c",
    "mysql.sql": "fc9ac5ced4bc1ddbe66a45bdf3c2de15f997b3b563d10d5d1f349206926a27e0",
    "postgres.sql": "fbfc8dcd276b8943e131091cbcdd4ddb5a76e0df2afdd79ad74d01d07dbee871",
}


def identity(size: int, width: int, level: int) -> int:
    _check(
        all(type(n) is int for n in (size, width, level))
        and size in SIZES
        and width in WIDTHS
        and level in LEVELS
    )
    return 1000 * size + 10 * width + level


def fixture(db: str, size: int, width: int, level: int) -> str:
    _check(db in SOURCES)
    name = "postgres.sql" if db == "erp" else "mysql.sql"
    body = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(body) == PINS[name])
    for key, value in (
        ("TABLE", identity(size, width, level)),
        ("SIZE", size),
        ("LEVEL", level),
        ("WIDTH", width),
    ):
        body = body.replace("__" + key + "__", str(value))
    _check("__" not in body)
    return body


def variants(source: str, size: int, width: int, level: int, kind: str, iteration: int) -> list[dict]:
    _check(source in SOURCES and kind in ("inventory", "timed", "warm", "stale"))
    table_id = identity(size, width, level)
    ref = TableRef(source=source, schema_name="dispatch", table=f"profile_{table_id}")
    common = dict(
        source=source, size=size, width=width, level=level, table_id=table_id, kind=kind, iteration=iteration
    )
    counts = [size]
    values = []
    eligible = {}
    columns = tuple(CatalogColumn(name=name, type=t) for name, t in FIELDS)
    for i, (field, groups) in enumerate(zip(columns, reference(size, width, level), strict=True)):
        filled = sum(n for _, n in groups) - int(kind == "stale" and i == 0)
        distinct = len(groups) - int(kind == "stale" and i == 2)
        counts.extend([filled, distinct])
        if i < level + 2:
            eligible[field.name] = (filled, distinct)
            if not (kind == "stale" and i in (0, 2)):
                values.extend([field.name, v, n] for v, n in groups)
    capture = _Capture([[tuple(counts)], [tuple(r) for r in values]])
    observed = capture.profile(CatalogTable(ref=ref, columns=columns))
    _check(len(capture.sql) == 2 and len(observed.columns) == 8)
    for c in observed.columns:
        expected = sorted(((v, n) for k, v, n in values if k == c.column.name), key=lambda p: (-p[1], p[0]))
        _check(c.values == tuple(v for v, n in expected))
    if kind == "inventory":
        return [dict(**common, arm="native", sql=capture.sql[0], rows=[counts])]
    numeric = _Capture([[tuple(counts[:5])], [tuple(r) for r in values if r[0] in ("line_id", "crew_id")]])
    numeric.profile(CatalogTable(ref=ref, columns=columns[:2]))
    text = {f.name: eligible[f.name] for f in columns[2 : 2 + level]}
    queries = [
        capture.sql[1],
        grouped_frequencies(ref, eligible),
        numeric.sql[1] + " UNION ALL " + grouped_frequencies(ref, text),
    ]
    return [
        dict(**common, arm=arm, sql=sql, rows=sorted(values)) for arm, sql in zip(ARMS, queries, strict=True)
    ]


def schedule() -> list[dict]:
    for file, pin in PINS.items():
        _check(_sha((ROOT / file).read_text(encoding="utf-8")) == pin)
    cells = list(product(SOURCES, SIZES, WIDTHS, LEVELS))
    jobs = []
    for cell in cells:
        jobs.extend(variants(*cell, "inventory", 0))
    for db in SOURCES:
        jobs.extend(variants(db, SIZES[0], WIDTHS[0], 6, "warm", 0))
    for i in range(6):
        for cell in reversed(cells) if i % 2 else cells:
            group = variants(*cell, "timed", i)
            k = i // 2
            group = group[k:] + group[:k]
            jobs.extend(group[::-1] if i % 2 else group)
    for db, width in product(SOURCES, WIDTHS):
        jobs.extend(variants(db, SIZES[0], width, 6, "stale", 0))
    return jobs
