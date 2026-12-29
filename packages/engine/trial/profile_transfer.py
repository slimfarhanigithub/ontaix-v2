"""Frozen inputs for the paired frequency transfer trial. No database or model access."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from ontaix_engine.models.catalog import CatalogColumn, CatalogTable, TableRef
from trial.postgres_load import _Capture, _check, _sha
from trial.profile_groups import grouped_frequencies
from trial.ticket_reference import FIELDS, SIZES, reference
from trial.trino_source import _qualified

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/profile-transfer"
PINS = {
    "calibration.md": "611f35f27c822e9a8e4807fa74aa9468424a39cc6fdf9e69492ee502d7218f88",
    "mysql.sql": "5806ba20b18b80a299e687b802e08e1a1058f0ea91e72afa93f6eec42793719d",
    "postgres.sql": "f7e549f2168ff83e64f3bbe547e328277e098164a002bd9b78bdc7b82eed147a",
    "protocol.md": "5cb46709357349b20f56a4c0e177f21cf5f6eda669537c49b53046336c357f7d",
}
SOURCES = ("erp", "wms")
SHAPES = {"numbers": (0, 1), "text": tuple(range(2, 8)), "mixed": tuple(range(4)), "all": tuple(range(8))}
ARMS = ("current", "grouped", "split")


def table(source: str, size: int) -> TableRef:
    _check(source in SOURCES and size in SIZES)
    return TableRef(source=source, schema_name="dispatch", table=f"profile_{size}")


def qualified(source: str, size: int) -> str:
    return _qualified(table(source, size))


def inputs(source: str, size: int, shape: str, stale: bool) -> tuple[str, str, list, list, dict]:
    indices = SHAPES[shape]
    ref = table(source, size)
    fields = tuple(CatalogColumn(name=FIELDS[i][0], type=FIELDS[i][1]) for i in indices)
    oracle = reference(size)
    counts = [size]
    values = []
    eligible = {}
    for i, field in zip(indices, fields, strict=True):
        groups = oracle[i]
        filled = sum(n for _, n in groups) - int(stale and i == 0)
        distinct = len(groups) + int(stale and i == 7)
        counts.extend((filled, distinct))
        eligible[field.name] = (filled, distinct)
        if not (stale and i in (0, 7)):
            values.extend([field.name, value, n] for value, n in groups)
    capture = _Capture([[tuple(counts)], [tuple(r) for r in values]])
    result = capture.profile(CatalogTable(ref=ref, columns=fields))
    _check(len(capture.sql) == 2 and len(result.columns) == len(indices))
    for column in result.columns:
        expected = sorted(
            ((v, n) for k, v, n in values if k == column.column.name), key=lambda p: (-p[1], p[0])
        )
        _check(column.values == tuple(v for v, _ in expected))
    return capture.sql[0], capture.sql[1], [counts], sorted(values), eligible


def variants(source: str, size: int, shape: str, kind: str, iteration: int) -> list[dict]:
    stale = kind == "stale"
    count, current, counts, rows, eligible = inputs(source, size, shape, stale)
    common = dict(source=source, size=size, shape=shape, kind=kind, iteration=iteration)
    if kind == "inventory":
        return [dict(**common, arm="native", sql=count, rows=counts)]
    ref = table(source, size)
    queries = [current, grouped_frequencies(ref, eligible)]
    if shape in ("mixed", "all"):
        numeric = inputs(source, size, "numbers", stale)[1]
        text = {name: eligible[name] for name, kind_ in FIELDS if name in eligible and kind_ == "varchar"}
        queries.append(numeric + " UNION ALL " + grouped_frequencies(ref, text))
    return [
        dict(**common, arm=arm, sql=sql, rows=rows)
        for arm, sql in zip(ARMS[: len(queries)], queries, strict=True)
    ]


def schedule() -> list[dict]:
    for file, pin in PINS.items():
        _check(_sha((ROOT / file).read_text(encoding="utf-8")) == pin)
    jobs = []
    cells = [(db, size, shape) for size in SIZES for shape in SHAPES for db in SOURCES]
    for db in SOURCES:
        for size in SIZES:
            jobs.extend(variants(db, size, "all", "inventory", 0))
    for db in SOURCES:
        jobs.extend(variants(db, SIZES[0], "all", "warm", 0))
    for i in range(6):
        for db, size, shape in reversed(cells) if i % 2 else cells:
            group = variants(db, size, shape, "timed", i)
            # All six permutations on triples. On pairs reverse in alternate passes.
            if len(group) == 3:
                start = i // 2
                group = group[start:] + group[:start]
            jobs.extend(group[::-1] if i % 2 else group)
    for db in SOURCES:
        jobs.extend(variants(db, SIZES[1], "all", "stale", 0))
    return jobs


def source_steps(
    db: str, lines: list[str], fields: tuple[tuple[str, str], ...] = FIELDS
) -> Iterator[tuple[str, dict]]:
    """Reduce isolated reader logs to query digests and the fields named in each SELECT."""
    _check(db in SOURCES)
    for text in lines:
        tag = re.search(r"profile-id-(\d{8}_\d{6}_\d{5}_[a-z0-9]+)", text)
        if not tag or not re.search(r"(?i)\bSELECT\b", text):
            continue
        table_id = re.search(r"(?i)\bprofile_(\d+)\b", text)
        if not table_id:
            continue
        if db == "erp" and not re.search(r"ms\s+(execute [^:]+|statement):\s*", text):
            continue
        if db == "erp" and re.search(r"ms\s+execute fetch from ", text, re.I):
            continue
        if db == "wms" and not re.match(r"^(Execute|Query)\t", text):
            continue
        normalized = text.replace("`", '"')
        mentioned = sorted(k for k, _ in fields if f'"{k}"' in normalized)
        group = re.findall(r'(?i)\bGROUP BY "([a-z_]+)"', normalized)
        count = bool(re.search(r"(?i)\bcount\(", text))
        yield _sha(tag[1]), dict(source=db, size=int(table_id[1]), fields=mentioned, group=group, count=count)
