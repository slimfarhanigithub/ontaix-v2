"""The structured detail of an audit entry: the columns `platform_audit_entry.detail` and
`audit_entry.detail`.

A platform entry's detail is a JSON object whose `kind` equals the entry's action; an
organization entry's detail is a JSON object with a `kind`. Both are null for an entry whose
columns say everything and for every entry written before this revision: nothing is derived from
the `what` sentence of an existing entry. Neither table is updated, so their append-only triggers
stay untouched. The DDL is the text of `contracts/schema-target.sql`. Every statement is
idempotent.

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

ALTER TABLE platform_audit_entry ADD COLUMN IF NOT EXISTS detail jsonb CHECK (detail IS NULL OR (jsonb_typeof(detail) = 'object' AND detail->>'kind' = action AND octet_length(detail::text) <= 4096));
COMMENT ON COLUMN platform_audit_entry.detail IS 'PlatformAuditEntry.detail: what the event changed, as fields, its kind equal to action; null for an action whose columns say everything and for entries written before details were recorded. Never a password, a token, a hash or an email; a person by identifier only (D-115). The reason of a support session is the operator''s typed text, kept with the entry for as long as the log.';
ALTER TABLE audit_entry ADD COLUMN IF NOT EXISTS detail jsonb CHECK (detail IS NULL OR (jsonb_typeof(detail) = 'object' AND detail ? 'kind' AND octet_length(detail::text) <= 4096));
COMMENT ON COLUMN audit_entry.detail IS 'AuditEntryV1.detail: for a setting entry its key and new value (a list setting: the number of entries); for an entry mirrored from the platform log the same detail as that entry; null otherwise.';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `?` and `%` stay literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0022 is one-way")
