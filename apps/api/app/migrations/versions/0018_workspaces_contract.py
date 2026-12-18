"""Workspaces, contract: `company` becomes `ontology`, an item, and no concept stands for it.

The third of three revisions that bring a v1 database to workspaces (expand, migrate,
contract). While the v1 table `company` exists: its name and description, now held by its item,
leave the table; the table is renamed `ontology`, with its constraints and index; its id loses
its default (the item gives it) and its row is tied to its item by `(tenant_id, id, item_type)`.
Then, on every database: the concept constraints that allowed a company cell give way to
`concept_is_concept`, a concept's domain product is required, and the trigger functions that read the companies read the ontologies.

Columns and foreign keys that name an ontology keep the v1 name `company_id`; their values do
not change. Revision 0001 builds the v1 schema (`contracts/schema.sql`, a frozen baseline), so
this revision runs on every database, new or upgraded; every statement is idempotent. The
constraints and the index keep the names a table created as `ontology` would give them.

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

DO $$
BEGIN
  IF to_regclass('ontaix.company') IS NULL THEN
    RETURN;
  END IF;
  ALTER TABLE ontaix.company DROP COLUMN name;
  ALTER TABLE ontaix.company DROP COLUMN sub;
  ALTER TABLE ontaix.company RENAME TO ontology;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_pkey TO ontology_pkey;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_tenant_id_fkey TO ontology_tenant_id_fkey;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_tenant_id_id_key TO ontology_tenant_id_id_key;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_tenant_id_key_key TO ontology_tenant_id_key_key;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_tenant_id_position_key TO ontology_tenant_id_position_key;
  ALTER TABLE ontaix.ontology RENAME CONSTRAINT company_language_check TO ontology_language_check;
  ALTER INDEX ontaix.company_one_home_per_tenant RENAME TO ontology_one_home_per_tenant;
  ALTER TABLE ontaix.ontology ALTER COLUMN id DROP DEFAULT;
  ALTER TABLE ontaix.ontology
    ADD COLUMN item_type text NOT NULL DEFAULT 'ontology' CHECK (item_type = 'ontology');
  ALTER TABLE ontaix.ontology
    ADD CONSTRAINT ontology_is_item FOREIGN KEY (tenant_id, id, item_type)
    REFERENCES ontaix.item(tenant_id, id, type) ON DELETE RESTRICT;
END;
$$;

COMMENT ON TABLE ontology IS 'An ontology item: the model of one business, process or product line, whose name and description are those of its item (the v1 company, carried with its id). Columns and foreign keys that name it keep the v1 name company_id. The home ontology (position 0) cannot be removed; removing an ontology deletes its row, then its item. learning turns usage learning on or off for the ontology (ADR 0014; Administrator only, audited).';
COMMENT ON COLUMN ontology.item_type IS 'Always ontology: with id it points at the item row of the same id, so an ontology''s id is its item id and a v1 company keeps its identifier (ADR 0001). Name, description, workspace, folder, status and owner of the ontology live on item.';
COMMENT ON COLUMN ontology.language IS 'The model language of the ontology (en, fr or de): the speech recognition locale and phrase list, the language the teach, document extraction and expansion models write new labels, specs and relation verbs in, the instant grammar drafts, and the language tags and fixed text of an export. Chosen at creation and changed by an Administrator (PATCH /companies/{id}/language), immediately and audited; a setting, not a proposal. Changing it never translates existing concepts.';

ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_root_has_no_domain;
ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_root_has_no_parent;
ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_non_root_has_domain;
DROP INDEX IF EXISTS concept_one_root_per_company;
ALTER TABLE concept ALTER COLUMN domain_product_id SET NOT NULL;
ALTER TABLE concept DROP CONSTRAINT IF EXISTS concept_is_concept;
ALTER TABLE concept ADD CONSTRAINT concept_is_concept CHECK (kind = 'concept');
COMMENT ON TABLE concept IS 'A cell on the canvas: a concept of one ontology, in one domain product, with its lineage (parent, birth link, birth action and direction, born_at) and stored position. A concept born from another keeps it as its parent; a top-level concept has no parent, no birth link and no birth action, and appears directly in the region of its domain product. No row stands for the ontology itself: kind is always concept.';

CREATE OR REPLACE FUNCTION company_ids_belong_to_tenant() RETURNS trigger
LANGUAGE plpgsql
SET search_path = ontaix, pg_catalog, pg_temp
AS $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM unnest(NEW.company_ids) AS listed(id)
    WHERE NOT EXISTS (SELECT 1 FROM ontaix.ontology c WHERE c.tenant_id = NEW.tenant_id AND c.id = listed.id)
  ) THEN
    RAISE EXCEPTION '%.company_ids names a company outside tenant %', TG_TABLE_NAME, NEW.tenant_id;
  END IF;
  RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION company_respects_company_mode() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ontaix, pg_catalog, pg_temp
AS $$
DECLARE
  mode ontaix.company_mode;
BEGIN
  -- Locking the settings row serialises company inserts and mode changes of one organization.
  SELECT os.company_mode INTO mode FROM ontaix.organization_settings os
   WHERE os.tenant_id = NEW.tenant_id FOR UPDATE;
  IF mode = 'single' AND EXISTS (SELECT 1 FROM ontaix.ontology c WHERE c.tenant_id = NEW.tenant_id) THEN
    RAISE EXCEPTION 'organization % is in single company mode', NEW.tenant_id
      USING ERRCODE = 'check_violation', CONSTRAINT = 'company_limit';
  END IF;
  RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION organization_company_mode_fits() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ontaix, pg_catalog, pg_temp
AS $$
BEGIN
  IF NEW.company_mode = 'single' THEN
    IF (SELECT count(*) FROM ontaix.ontology c WHERE c.tenant_id = NEW.tenant_id) > 1 THEN
      RAISE EXCEPTION 'organization % has more than one company', NEW.tenant_id
        USING ERRCODE = 'check_violation', CONSTRAINT = 'company_limit';
    END IF;
    UPDATE ontaix.tenant_settings SET multi_company = false, updated_at = now()
     WHERE tenant_id = NEW.tenant_id AND multi_company;
  END IF;
  RETURN NEW;
END;
$$;
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("the upgrade to workspaces is one-way")
