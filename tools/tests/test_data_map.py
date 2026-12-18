"""Tests of `tools/data_map.py`: the schema it reads, the columns it lists, the map it writes."""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("kit_data_map", ROOT / "tools" / "data_map.py")
data_map = importlib.util.module_from_spec(_spec)
sys.modules["kit_data_map"] = data_map
_spec.loader.exec_module(data_map)

BASE = """
CREATE TYPE actor_kind AS ENUM ('user', 'agent');
CREATE TABLE tenant (id uuid PRIMARY KEY, name text NOT NULL);
CREATE TABLE app_user (
  id         uuid PRIMARY KEY,
  tenant_id  uuid NOT NULL REFERENCES tenant(id),
  email      text NOT NULL,
  UNIQUE (tenant_id, id)
);
CREATE TABLE company (
  id         uuid PRIMARY KEY,
  tenant_id  uuid NOT NULL REFERENCES tenant(id),
  name       text NOT NULL,
  sub        text
);
"""
NOTE = "CREATE TABLE note (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, body text NOT NULL);"


def _entries(*sql: str, renames: dict[str, str] | None = None) -> dict[str, object]:
    schema = data_map.parse_schema(list(sql), renames=renames or {})
    return {f"{e.table}.{e.column}": e for e in data_map.map_entries(schema)}


def test_the_committed_map_is_what_the_generator_writes() -> None:
    committed = (ROOT / "docs" / "security" / "data-map.md").read_text(encoding="utf-8")
    assert committed.replace("\r\n", "\n") == data_map.generate(ROOT), (
        "docs/security/data-map.md is stale: run `python tools/data_map.py`"
    )


def test_check_mode_passes_on_the_committed_map() -> None:
    run = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "data_map.py"), "--check"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert run.returncode == 0, run.stdout + run.stderr


def test_a_structured_annotation_gives_category_retention_reason_and_erasure() -> None:
    entries = _entries(
        BASE,
        NOTE,
        "COMMENT ON COLUMN note.body IS 'What a person wrote. Data map: category text a person "
        "typed; kept for the life of the note; reason the note is the record; erasure deleted "
        "with the person.';",
    )
    body = entries["note.body"]
    assert body.status == "classified"
    assert body.category == "text a person typed"
    assert body.kept == "for the life of the note"
    assert body.reason == "the note is the record"
    assert body.erasure == "deleted with the person"


def test_an_annotation_outside_the_structured_form_is_kept_verbatim_and_never_split() -> None:
    entries = _entries(
        BASE,
        NOTE,
        "COMMENT ON COLUMN note.body IS 'Data map: model content written by people, kept for the "
        "life of the note; it is the client''s text.';",
    )
    body = entries["note.body"]
    assert body.status == "unstructured"
    assert body.annotation == (
        "model content written by people, kept for the life of the note; it is the client's text."
    )
    assert body.category is None and body.kept is None and body.reason is None


def test_a_column_without_annotation_is_listed_as_not_classified() -> None:
    entries = _entries(
        BASE,
        NOTE,
    )
    assert entries["note.body"].status == "not_classified"
    assert entries["note.body"].category is None


def test_a_table_annotation_covers_its_columns_and_a_column_annotation_wins() -> None:
    entries = _entries(
        BASE,
        """
        CREATE TABLE note (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, body text NOT NULL,
          title text);
        COMMENT ON TABLE note IS 'A note. Data map: category note text; kept 30 days; reason a.';
        COMMENT ON COLUMN note.title IS 'Data map: category label; kept for ever; reason a name.';
        """,
    )
    assert (
        entries["note.body"].status,
        entries["note.body"].category,
        entries["note.body"].source,
    ) == (
        "classified",
        "note text",
        "table",
    )
    assert (entries["note.title"].category, entries["note.title"].source) == ("label", "column")


def test_fixed_vocabularies_enums_and_plain_identifiers_are_not_listed() -> None:
    entries = _entries(
        BASE,
        """
        CREATE TABLE thing (
          id         uuid PRIMARY KEY,
          tenant_id  uuid NOT NULL,
          status     text NOT NULL CHECK (status IN ('a', 'b')),
          only_one   text NOT NULL CHECK (only_one = 'x'),
          maybe      text CHECK (maybe IS NULL OR maybe IN ('a', 'b')),
          kind       actor_kind NOT NULL,
          size       integer NOT NULL,
          slug       text CHECK (slug ~ '^[a-z]+$'),
          doc        jsonb CHECK (doc->>'kind' IN ('a', 'b'))
        );
        """,
    )
    listed = {k for k in entries if k.startswith("thing.")}
    assert listed == {"thing.slug", "thing.doc"}


def test_a_reference_to_a_person_is_listed_through_foreign_keys_and_names() -> None:
    entries = _entries(
        BASE,
        """
        CREATE TABLE enrolment (user_id uuid PRIMARY KEY, tenant_id uuid NOT NULL,
          FOREIGN KEY (tenant_id, user_id) REFERENCES app_user(tenant_id, id));
        CREATE TABLE recovery (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, owner uuid NOT NULL,
          FOREIGN KEY (tenant_id, owner) REFERENCES enrolment(tenant_id, user_id));
        CREATE TABLE log (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, actor_id uuid,
          decided_by uuid, thing_id uuid);
        """,
    )
    assert entries["enrolment.user_id"].listed_because == "person identifier (foreign key)"
    assert entries["recovery.owner"].listed_because == "person identifier (foreign key)"
    assert entries["log.actor_id"].listed_because == "person identifier (by name)"
    assert entries["log.decided_by"].listed_because == "person identifier (by name)"
    assert "log.thing_id" not in entries
    assert "enrolment.tenant_id" not in entries


def test_the_target_delta_renames_adds_drops_and_recomments() -> None:
    entries = _entries(
        BASE,
        """
        ALTER TABLE ontology ADD COLUMN item_type text NOT NULL CHECK (item_type = 'ontology'),
          ADD COLUMN summary text;
        ALTER TABLE ontology DROP COLUMN name;
        ALTER TABLE ontology DROP COLUMN sub;
        ALTER TABLE app_user
          ADD COLUMN origin text NOT NULL DEFAULT 'local' CHECK (origin IN ('local', 'sso')),
          ADD CONSTRAINT x CHECK (true);
        COMMENT ON COLUMN app_user.email IS 'Data map: category contact; kept always; reason x.';
        """,
        renames={"company": "ontology"},
    )
    assert "ontology.summary" in entries
    assert "ontology.name" not in entries and "ontology.sub" not in entries
    assert "ontology.item_type" not in entries
    assert "app_user.origin" not in entries
    assert entries["app_user.email"].category == "contact"
    assert not any(k.startswith("company.") for k in entries)


def test_semicolons_inside_strings_comments_and_dollar_quotes_do_not_split_statements() -> None:
    entries = _entries(
        BASE,
        """
        -- a comment; with a semicolon
        CREATE FUNCTION f() RETURNS trigger LANGUAGE plpgsql
          AS $$ BEGIN RAISE EXCEPTION 'a; b'; END; $$;
        CREATE TABLE note (id uuid PRIMARY KEY, tenant_id uuid NOT NULL, body text DEFAULT 'x; y');
        COMMENT ON TABLE note IS 'One; two. Data map: category c; kept k; reason r.';
        """,
    )
    assert entries["note.body"].category == "c"


def test_commas_inside_an_array_literal_do_not_split_a_column() -> None:
    entries = _entries(
        BASE,
        "CREATE TABLE provider (id uuid PRIMARY KEY, "
        "scopes text[] NOT NULL DEFAULT ARRAY['openid', 'email']::text[], name text);",
    )
    assert {k for k in entries if k.startswith("provider.")} == {"provider.scopes", "provider.name"}
    assert entries["provider.scopes"].type == "text[]"


def test_a_change_to_a_table_that_does_not_exist_fails_instead_of_being_skipped() -> None:
    with pytest.raises(data_map.SchemaError):
        data_map.parse_schema([BASE, "ALTER TABLE missing ADD COLUMN x text;"], renames={})
    with pytest.raises(data_map.SchemaError):
        data_map.parse_schema([BASE, "COMMENT ON COLUMN tenant.missing IS 'x';"], renames={})


def test_the_real_schema_reaches_the_target_tables_and_keeps_the_person_table() -> None:
    schema = data_map.read_contracts(ROOT)
    assert "ontology" in schema.tables and "company" not in schema.tables
    assert {"workspace", "item", "parse_draft", "audit_chain_head", "app_user", "account"} <= set(
        schema.tables
    )
    entries = {f"{e.table}.{e.column}": e for e in data_map.map_entries(schema)}
    assert entries["app_user.email"].listed_because == "free text"
    assert entries["parse_draft.sentence_hmac"].source == "table"
    assert entries["proposal.evidence"].status in {"classified", "unstructured"}


STORE = """
[[store]]
store = "Logs"
what = "Access logs | without query strings"
category = "network address"
kept = "30 days"
reason = "operation"
erasure = "not erasable per person"
"""


def test_a_store_outside_the_database_is_read_with_its_six_fields() -> None:
    [store] = data_map.parse_outside(STORE)
    assert store == data_map.OutsideStore(
        store="Logs",
        what="Access logs | without query strings",
        category="network address",
        kept="30 days",
        reason="operation",
        erasure="not erasable per person",
    )


def test_the_section_renders_every_store_as_one_row_with_its_pipes_escaped() -> None:
    schema = data_map.parse_schema([BASE], renames={})
    text = data_map.render(schema, data_map.map_entries(schema), data_map.parse_outside(STORE))
    section = text.split("## Data Outside the Database", 1)[1].split("\n## ", 1)[0]
    assert "| Store | What | Category | Kept | Reason | Erasure |" in section
    assert (
        "| Logs | Access logs \\| without query strings | network address | 30 days | operation "
        "| not erasable per person |"
    ) in section
    assert "| Stores outside the database | 1 |" in text


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (STORE.replace('erasure = "not erasable per person"\n', ""), "missing ['erasure']"),
        (STORE + 'owner = "security"\n', "unknown ['owner']"),
        (STORE.replace('kept = "30 days"', 'kept = "  "'), "empty or not text ['kept']"),
        (STORE.replace('kept = "30 days"', "kept = 30"), "empty or not text ['kept']"),
        ('title = "x"\n' + STORE, "unknown keys ['title']"),
        ("", "no [[store]] entry"),
        ("[[store]\n", "data-outside-the-database.toml"),
    ],
)
def test_an_entry_outside_its_form_is_refused(text: str, message: str) -> None:
    with pytest.raises(data_map.OutsideError, match=re.escape(message)):
        data_map.parse_outside(text)


def test_the_hand_kept_file_names_the_four_stores_of_the_decision() -> None:
    stores = [s.store for s in data_map.read_outside(ROOT)]
    for wanted in ("Object store", "Secret store", "Logs", "Backups"):
        assert any(s.startswith(wanted) for s in stores), (wanted, stores)


def test_a_change_to_the_hand_kept_file_changes_the_map(tmp_path: Path) -> None:
    for relative in (data_map.BASELINE, data_map.TARGET, data_map.OUTSIDE):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, tmp_path / relative)
    assert data_map.generate(tmp_path) == data_map.generate(ROOT)

    outside = tmp_path / data_map.OUTSIDE
    outside.write_text(
        outside.read_text(encoding="utf-8").replace("30 days (retention_in_days", "31 days ("),
        encoding="utf-8",
    )

    changed = data_map.generate(tmp_path)
    assert changed != data_map.generate(ROOT)
    assert "31 days (" in changed
