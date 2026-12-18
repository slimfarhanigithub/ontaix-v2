"""The function `platform_operator_names`: the application role reads the names of the platform
accounts that acted in its own organization's audit log, and nothing else of `account`.

The application role holds no privilege on `account`. The function runs as the schema owner and
answers only accounts with `is_platform` that appear as the platform actor of an `audit_entry`
of the organization bound to the transaction (`current_tenant_id()`): never an account by id
alone, never a member account, never one column beyond `id` and `name`. An erased account has
no row, so its entries name nobody. The DDL is the text of `contracts/schema-target.sql`. Every
statement is idempotent.

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

CREATE OR REPLACE FUNCTION platform_operator_names(ids uuid[]) RETURNS TABLE (id uuid, name text)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = ontaix, pg_catalog, pg_temp
AS $$
  SELECT a.id, a.name
    FROM ontaix.account a
   WHERE a.id = ANY (ids)
     AND a.is_platform
     AND EXISTS (
       SELECT 1 FROM ontaix.audit_entry e
        WHERE e.tenant_id = ontaix.current_tenant_id()
          AND e.actor_kind = 'platform'
          AND e.actor_account_id = a.id
     )
$$;
COMMENT ON FUNCTION platform_operator_names(uuid[]) IS 'The only way the application role reads an account: the id and name of each platform account among ids that is the platform actor of an audit entry of the organization bound to the transaction. No row for a member account, an operator who never acted in that organization, an erased account, or a transaction bound to no organization. Serves Actor.name of GET /audit, resolved when the log is read and never stored (D-115).';
REVOKE ALL ON FUNCTION platform_operator_names(uuid[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION platform_operator_names(uuid[]) TO ontaix_app;
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0023 is one-way")
