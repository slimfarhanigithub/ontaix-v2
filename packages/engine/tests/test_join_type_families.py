"""Check the type-family warning separately from exact validation of each declared type."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from itertools import product
from random import Random

import pytest

from ontaix_engine.discovery_scope import InventoryError
from ontaix_engine.models.profile import JoinProfile
from ontaix_engine.native.defects import join_defects
from ontaix_engine.native.inventory import read_join, valid_join_counts
from tests.test_native_references import KEY, PAIR, REF, SOURCE, TARGET, Source, _entry

NUMBERS = ("FLOAT", "REAL", "DOUBLE PRECISION")
BOOLEAN = ("BOOL", "BOOLEAN")
TEXT = ("VARCHAR(16)", "TEXT")
FAMILIES = (NUMBERS, BOOLEAN, TEXT)
CASES = [(a, b, False) for family in FAMILIES for a, b in product(family, repeat=2)]
CASES.extend((a, b, True) for a, b in [*product(TEXT, NUMBERS), *product(BOOLEAN, TEXT)])


@pytest.mark.parametrize("seed", [None, 21817, 31537])
@pytest.mark.parametrize(("left", "right", "different"), CASES)
def test_measured_join_does_not_confuse_a_type_spelling_with_a_different_family(
    left: str, right: str, different: bool, seed: int | None
) -> None:
    if left in BOOLEAN:
        refs, keys = [0, 1, None, 1, 1], [0, 1]
    elif left in TEXT:
        refs, keys = ["1.25", "2.0", None, "1.25", "3.5"], ["1.25", "2.0"]
    else:
        refs, keys = [1.25, 2.0, None, 1.25, 3.5], [1.25, 2.0]
    if seed is not None:
        rng = Random(seed)
        refs = rng.choices(refs, k=rng.randrange(200, 7200))
        rng.shuffle(keys)
        if seed == 31537:
            keys = keys[:1]
    present = {str(k) for k in keys}
    missing_refs = [str(v) for v in refs if v is not None and str(v) not in present]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(f"CREATE TABLE d(ref {left}); CREATE TABLE t(k {right});")
        db.executemany("INSERT INTO d VALUES (?)", [(v,) for v in refs])
        db.executemany("INSERT INTO t VALUES (?)", [(v,) for v in keys])
        a, b = (db.execute("PRAGMA table_info(" + n + ")").fetchone()[2] for n in ("d", "t"))
        sql = """SELECT count(*), count(*)-count(k),
        count(DISTINCT CASE WHEN k IS NULL THEN CAST(ref AS TEXT) END)
        FROM d LEFT JOIN t ON CAST(ref AS TEXT)=CAST(k AS TEXT) WHERE ref IS NOT NULL"""
        assert db.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
        filled, missing, absent = db.execute(sql).fetchone()
    assert valid_join_counts(filled, missing, absent, a, b)
    expected = (len(refs) - refs.count(None), len(missing_refs), len(set(missing_refs)))
    assert (filled, missing, absent) == expected
    measured = JoinProfile(rows=filled, unmatched=missing, missing_targets=absent, from_type=a, to_type=b)
    outcome = {f.kind: f.count for f in join_defects(*PAIR, measured)}
    assert outcome.get("orphans", 0) == missing
    assert outcome.get("mismatched_join_types", 0) == (filled if different else 0)


@pytest.mark.parametrize(
    ("declared", "observed"), [("bool", "boolean"), ("float", "real"), ("float", "double precision")]
)
def test_reporting_families_do_not_relax_metadata_checks(declared: str, observed: str) -> None:
    left = _entry(SOURCE, REF, declared, 2, 2)
    right = _entry(TARGET, KEY, "text", 2, 2)
    reader = Source(left, right)
    reader.joins[PAIR] = JoinProfile(
        rows=2, unmatched=0, missing_targets=0, from_type=observed, to_type="text"
    )
    with pytest.raises(InventoryError):
        read_join(reader, left[1], REF, right[1], KEY)


def test_archive_keeps_the_same_classifications() -> None:
    from trial import discovery_audit

    links = discovery_audit.load()["checks"]["links"]
    assert len(links) == 18
    mismatches = []
    for link in links:
        left, right = link["types"]
        m = JoinProfile(
            rows=link["rows"],
            unmatched=link["rows"] - link["matched"],
            missing_targets=link["missing_targets"],
            from_type=left,
            to_type=right,
        )
        if m.types_differ:
            mismatches.append((left, right))
    assert mismatches == [("varchar(10)", "bigint")] * 3
