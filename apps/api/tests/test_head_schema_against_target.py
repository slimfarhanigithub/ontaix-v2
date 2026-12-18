"""The database the migrations build against the target data model of `contracts/schema-target.sql`.

The target holds the tables of every wave; the database at head holds those built so far. Every
column of a table at head that the target also defines exists in the target with the same type,
and is nullable at head only where the target lets it be null. A column may be stricter at head
than in the target, where a later wave relaxes it.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

CONTRACTS = Path(
    os.environ.get("ONTAIX_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts"
)
COLUMNS = """
SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'ontaix'
  AND table_name IN (SELECT table_name FROM information_schema.tables
                     WHERE table_schema = 'ontaix' AND table_type = 'BASE TABLE')
"""


@pytest.fixture(scope="module")
def target_catalog(database_url: str) -> Iterator[str]:
    """A scratch database holding the baseline, the rename of `company` and the target model."""
    name = f"head_target_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    conninfo = psycopg.conninfo.make_conninfo(database_url, dbname=name)
    baseline = (CONTRACTS / "schema.sql").read_text(encoding="utf-8")
    try:
        with psycopg.connect(conninfo) as db:
            db.execute(
                "\n".join(
                    line
                    for line in baseline.split("\n")
                    if line.strip() not in {"BEGIN;", "COMMIT;"}
                )
            )
            db.execute("ALTER TABLE ontaix.company RENAME TO ontology")
            db.execute((CONTRACTS / "schema-target.sql").read_text(encoding="utf-8"))
        yield conninfo
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


# proves: US-147/C1 NFR-PRT-03
def test_every_column_built_at_head_is_the_column_of_the_target_model(
    migrated_database: str, target_catalog: str
) -> None:
    head, target = _columns(migrated_database), _columns(target_catalog)
    shared_tables = {t for t, _ in head} & {t for t, _ in target}
    differ = sorted(
        f"{table}.{column}: head {head[(table, column)]}, target {target.get((table, column))}"
        for table, column in head
        if table in shared_tables and not _fits(head[(table, column)], target.get((table, column)))
    )

    assert {"workspace", "item", "ontology"} <= shared_tables
    assert differ == [], "\n".join(differ)


def _columns(conninfo: str) -> dict[tuple[str, str], tuple[str, str]]:
    with psycopg.connect(conninfo) as db:
        return {(t, c): (kind, nullable) for t, c, kind, nullable in db.execute(COLUMNS).fetchall()}


def _fits(head: tuple[str, str], target: tuple[str, str] | None) -> bool:
    if target is None or head[0] != target[0]:
        return False
    return head[1] == target[1] or (head[1] == "NO" and target[1] == "YES")
