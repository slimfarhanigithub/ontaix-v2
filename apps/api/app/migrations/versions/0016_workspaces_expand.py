"""Workspaces, expand: the `workspace`, `item` and `upgrade_report_entry` tables.

The first of three revisions that bring a v1 database to workspaces (expand, migrate,
contract). This one only adds and relaxes: the tables `workspace` and `item` (the wave 0 part of
their definition in `contracts/schema-target.sql`) and `upgrade_report_entry`, with their
row-level security and grants, and the comments; and a concept with no parent no longer needs a
birth action (`concept_born_has_birth_action` in place of
`concept_non_root_has_birth_action`), and an expansion may name no concept, when the ontology
itself was expanded. Every v1 row satisfies the new rules, so code of either
shape keeps working against the database it leaves.

Revision 0001 builds the v1 schema (`contracts/schema.sql`, a frozen baseline), so this revision
runs on every database, new or upgraded. Every statement is idempotent.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

CREATE TABLE IF NOT EXISTS workspace (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  name         text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 120 AND name = btrim(name)),
  description  text NOT NULL DEFAULT '' CHECK (char_length(description) <= 4000),
  status       text NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived')),
  created_at   timestamptz NOT NULL DEFAULT now(),
  updated_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, id)
);
CREATE UNIQUE INDEX IF NOT EXISTS workspace_name_unique ON workspace (tenant_id, lower(name));
COMMENT ON TABLE workspace IS 'A workspace of an organization (FR-WSP-01): it holds items. The first workspace of an organization, by created_at then id, is the one it began with: the upgrade of a v1 database gives each organization one, named after it, and in wave 0 an organization created by the operator receives one at once. Its groups, its creator and its archive columns arrive with workspace roles in wave 1 (contracts/schema-target.sql).';

CREATE TABLE IF NOT EXISTS item (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id     uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  workspace_id  uuid NOT NULL,
  type          text NOT NULL CHECK (type IN ('data_source', 'dataflow', 'dataset', 'knowledge', 'ontology', 'process', 'agent', 'action', 'app')),
  name          text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 120 AND name = btrim(name)),
  description   text NOT NULL DEFAULT '' CHECK (char_length(description) <= 4000),
  status        text NOT NULL CHECK (status IN ('draft', 'live', 'at_risk', 'not_connected', 'connected', 'paused', 'unreachable', 'ready')),
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, id, type),
  FOREIGN KEY (tenant_id, workspace_id) REFERENCES workspace(tenant_id, id) ON DELETE RESTRICT,
  CONSTRAINT item_status_fits_type CHECK (
    (type <> 'ontology'    OR status IN ('draft', 'live', 'at_risk')) AND
    (type <> 'data_source' OR status IN ('not_connected', 'connected', 'paused', 'unreachable')) AND
    (type <> 'dataset'     OR status IN ('ready', 'at_risk'))
  )
);
CREATE UNIQUE INDEX IF NOT EXISTS item_name_unique_per_type ON item (workspace_id, type, lower(name));
COMMENT ON TABLE item IS 'What is common to the item types (FR-WSP-02, FR-WSP-11): type, workspace, name, description, status. An item''s id is the id of its row in its type''s table, which points back here through (tenant_id, id, type); the type never changes. The name is unique for its type in the workspace. Folders, the owner group, the creator and the recycle bin arrive in wave 1 (contracts/schema-target.sql).';

CREATE TABLE IF NOT EXISTS upgrade_report_entry (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id         uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  finding           text NOT NULL CHECK (finding IN ('role_narrower_than_organization')),
  group_id          uuid NOT NULL,
  role              role_name NOT NULL,
  scope_kind        scope_kind NOT NULL,
  scope_company_id  uuid,
  scope_domain_key  text,
  found_at          timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (tenant_id, group_id) REFERENCES user_group(tenant_id, id) ON DELETE CASCADE
);
COMMENT ON TABLE upgrade_report_entry IS 'What the upgrade of a v1 database found for an Administrator to decide. role_narrower_than_organization: a group held Governor or Auditor on one ontology (scope_kind company) or one domain (scope_kind domain), while both roles cover the whole organization; the role keeps working on its scope, unchanged, so no right widens. scope_company_id and scope_domain_key are plain values, so the entry outlives what it names.';

DO $$
DECLARE
  t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['workspace', 'item', 'upgrade_report_entry'] LOOP
    EXECUTE format('ALTER TABLE ontaix.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON ontaix.%I', t);
    EXECUTE format('DROP POLICY IF EXISTS platform_access ON ontaix.%I', t);
    EXECUTE format(
      'CREATE POLICY tenant_isolation ON ontaix.%I TO ontaix_app '
      'USING (tenant_id = ontaix.current_tenant_id()) WITH CHECK (tenant_id = ontaix.current_tenant_id())', t);
    EXECUTE format('CREATE POLICY platform_access ON ontaix.%I TO ontaix_platform USING (true) WITH CHECK (true)', t);
  END LOOP;
END;
$$;

GRANT SELECT, INSERT, UPDATE, DELETE ON workspace, item, upgrade_report_entry TO ontaix_app, ontaix_platform;

-- A concept with no parent needs no birth action: what a v1 concept born from the company cell
-- becomes, and what a top-level concept is.
ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_non_root_has_birth_action;
ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_born_has_birth_action;
ALTER TABLE concept ADD CONSTRAINT concept_born_has_birth_action CHECK (parent_id IS NULL OR birth_action IS NOT NULL);

-- An expansion of the ontology itself (its root handle) names no concept.
ALTER TABLE concept_expansion ALTER COLUMN concept_id DROP NOT NULL;
COMMENT ON COLUMN concept_expansion.concept_id IS 'The concept expanded; null when the ontology itself was expanded, whose suggestions are top-level concepts.';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("the upgrade to workspaces is one-way")
