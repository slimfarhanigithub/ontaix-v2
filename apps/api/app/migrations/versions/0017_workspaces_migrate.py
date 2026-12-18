"""Workspaces, migrate: each organization a workspace, each company an ontology item in it.

The second of three revisions that bring a v1 database to workspaces (expand, migrate,
contract). It runs only while the v1 table `company` exists, and in one transaction:

- each organization without a workspace receives one, with the organization's name;
- each company becomes an item of type ontology in its organization's first workspace, with the
  company's id, name (as the item's name), description (`sub`) and creation time, and the status
  draft: no release of it exists yet;
- each group role of Governor or Auditor on one company or one domain is listed in
  `upgrade_report_entry` for an Administrator to decide; the role itself stays as it is, so no
  right widens and none narrows;
- the company cell goes: a concept born from it becomes a top-level concept (no parent, no birth
  link, no birth action), an ontology import placed under it keeps its tree at the top level
  (no parent), and the cell's row is deleted with the relations that tie it to other concepts.

No identifier changes. On a new database the same steps run on no rows; once `company` is gone
(revision 0018) this revision changes nothing.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

DO $$
BEGIN
  IF to_regclass('ontaix.company') IS NULL THEN
    RETURN;
  END IF;

  INSERT INTO ontaix.workspace (tenant_id, name)
  SELECT t.id, btrim(t.name)
    FROM ontaix.tenant t
   WHERE NOT EXISTS (SELECT 1 FROM ontaix.workspace w WHERE w.tenant_id = t.id);

  INSERT INTO ontaix.item (id, tenant_id, workspace_id, type, name, description, status, created_at)
  SELECT c.id, c.tenant_id,
         (SELECT w.id FROM ontaix.workspace w WHERE w.tenant_id = c.tenant_id
           ORDER BY w.created_at, w.id LIMIT 1),
         'ontology', btrim(c.name), c.sub, 'draft', c.created_at
    FROM ontaix.company c
   WHERE NOT EXISTS (SELECT 1 FROM ontaix.item i WHERE i.id = c.id);

  INSERT INTO ontaix.upgrade_report_entry
    (tenant_id, finding, group_id, role, scope_kind, scope_company_id, scope_domain_key)
  SELECT r.tenant_id, 'role_narrower_than_organization', r.group_id, r.role, r.scope_kind,
         r.scope_company_id, r.scope_domain_key
    FROM ontaix.group_role r
   WHERE r.role IN ('governor', 'auditor') AND r.scope_kind <> 'tenant';

  UPDATE ontaix.concept c
     SET parent_id = NULL, birth_relation_id = NULL, birth_action = NULL, birth_reverse = false
    FROM ontaix.concept cell
   WHERE cell.tenant_id = c.tenant_id AND cell.id = c.parent_id AND cell.kind = 'root';

  UPDATE ontaix.ontology_import i
     SET parent_concept_id = NULL
    FROM ontaix.concept cell
   WHERE cell.tenant_id = i.tenant_id AND cell.id = i.parent_concept_id AND cell.kind = 'root';

  DELETE FROM ontaix.concept WHERE kind = 'root';
END;
$$;
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("the upgrade to workspaces is one-way")
