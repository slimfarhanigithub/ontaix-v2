"""Rank synthetic locations using only released schema and corroborated write paths."""

from __future__ import annotations

import json
from collections import defaultdict

from ontaix_engine.models.catalog import CatalogTable
from ontaix_engine.models.profile import TableProfile
from trial import suggestion_catalog as catalog
from trial import suggestion_protocol as protocol
from trial.suggestion_catalog import Scope, check, compact, digest

ROOT = catalog.ROOT.parent / "write-paths"
SCHEMAS = "c63a00557c4f30f7d4abb45714a0eb40dbb106150081cde0207d4fd45a648cd7"
READERS = "9ea7423980b150af22ed7f2396e1c5904f550e156637087824bc61f671f47b3c"
PLAN = "9631bfee9449b479b897373278164185ab77eab3475fbd0497cba5533f3dd7ed"
TIERS = {"entry": 0, "feed": 1, "unknown": 2, "conflict": 2, "transform": 3, "replica": 3, "system": 3}
CATEGORIES = (set(TIERS) - {"unknown", "conflict"}) | {"unclear"}


def verified(file: str, expected: str) -> list:
    text = (ROOT / file).read_text(encoding="utf-8")
    check(digest(text) == expected)
    return json.loads(text)


def consensus(a: str | None, b: str | None) -> str:
    for label in (a, b):
        check(label is None or (type(label) is str and label in CATEGORIES))
    if a is None or b is None or "unclear" in (a, b):
        return "unknown"
    return a if a == b else "conflict"


def tiers(flags: list[str]) -> list[int]:
    check(all(f in TIERS for f in flags))
    return sorted(range(len(flags)), key=lambda i: TIERS[flags[i]])


def evidence() -> dict[tuple[str, str], str]:
    groups: dict[str, list] = defaultdict(list)
    for d, t, a, b in verified("readers.json", READERS):
        check(a in CATEGORIES and b in CATEGORIES)
        groups[d].append((t, a, b))
    paths = {}
    for domain, group in groups.items():
        check(len(group) == 16)
        ordered = sorted(group, key=lambda r: digest("write-01/" + domain + "/" + r[0]))
        for pos, (name, left, right) in enumerate(ordered):
            if pos < 2:
                left = None
            if pos < 4:
                right = None
            elif pos < 6 and left != "unclear":
                right = "replica" if left == "entry" else "entry"
            paths[domain, name] = consensus(left, right)
    keys = {(s[0], s[1]) for s in verified("catalogs.json", SCHEMAS)}
    check(len(paths) == 96 and paths.keys() == keys)
    return paths


def expectation(count: int, key: str, name: str, index: int) -> tuple[str, int, int]:
    """Distinct residues cycle every 53 integers, 17 texts or 11 times 28 dates."""
    if name == key:
        check(key.endswith("_id") and index == 0)
        return ("INTEGER", count, count)
    if name.endswith(("_id", "_qty", "_count", "_num", "_cents")):
        kind, period = "INTEGER", 53
    elif name.endswith(("_date", "_at")):
        kind, period = "DATE", 308
    else:
        kind, period = "TEXT", 17
    # Position zero is the non-null key. The generator skips every 23rd shifted row.
    check(0 < index < 23)
    filled = count - (count + index) // 23
    # No period is a multiple of 23. A second cycle fills each first-cycle hole.
    edge = min(count, period)
    covered = min(period, max(0, count - period))
    holes = (edge + index) // 23 - (covered + index) // 23
    return kind, filled, edge - holes


def verify_table(table: CatalogTable, profile: TableProfile, spec: list) -> None:
    domain, name, count, key, names = spec
    check((table.ref.source, table.ref.schema_name, table.ref.table) == ("synthetic", domain, name))
    check(table.ref == profile.table and profile.rows == count and table.key == (key,))
    for pos, (n, column, measured) in enumerate(
        zip(names.split(), table.columns, profile.columns, strict=True)
    ):
        check(measured.column == column and column.name == n)
        check((column.type, measured.filled, measured.distinct) == expectation(count, key, n, pos))


def measure() -> dict[tuple[str, bool], Scope]:
    check(digest((ROOT / "protocol.md").read_text(encoding="utf-8")) == PLAN)
    specs = verified("catalogs.json", SCHEMAS)
    index = {(s[0], s[1]): s for s in specs}

    def verify(table: CatalogTable, profile: TableProfile) -> None:
        verify_table(table, profile, index[table.ref.schema_name, table.ref.table])

    return catalog.measure_catalog(specs, verify=verify)


def schedule(scopes: dict[tuple[str, bool], Scope]) -> list[dict]:
    paths = evidence()
    jobs = []
    for i, job in enumerate(catalog.schedule(scopes)):
        domain = job["domain"]
        tables = scopes[domain, job["reverse"]].tables
        docs = [t.line + " | write path " + paths[domain, t.name] for t in tables]
        plain = dict(job, history=False)
        rich = dict(job, history=True, documents=docs, scope_sha256=digest(compact(docs)))
        jobs.extend((rich, plain) if i % 2 else (plain, rich))
    return jobs


def render(jobs: list[dict]) -> list[dict]:
    check(len(jobs) == 72)
    bodies = protocol.render_templates(jobs)
    protocol.verify_context(
        jobs, bodies, "27fbfc23aeeadacf395e4c27cee15ad62bf014ba4ada77f133eb1d94f5ed20ba", 7000
    )
    return bodies
