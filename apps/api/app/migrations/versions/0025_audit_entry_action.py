"""The column `audit_entry.action`: the platform action an organization's `auth` or `platform`
entry mirrors, so that an entry with no detail still names its event.

The column holds an action of the platform log or null, and only an entry of kind `auth` or
`platform` holds one. Entries written before this revision keep null: the table refuses every
update, so nothing is derived from the `what` sentence of an existing entry. The DDL is the text
of `contracts/schema-target.sql`. Every statement is idempotent.

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

ALTER TABLE audit_entry ADD COLUMN IF NOT EXISTS action text CONSTRAINT audit_entry_action_check CHECK (action IS NULL OR (kind IN ('auth', 'platform') AND action IN ('sign_in', 'sign_in_failed', 'sign_in_locked', 'organization_chosen', 'sign_out', 'session_expired', 'password_changed', 'password_change_failed', 'password_reset', 'account_created', 'account_updated', 'account_disabled', 'account_enabled', 'membership_added', 'membership_removed', 'organization_created', 'organization_renamed', 'organization_company_mode', 'organization_disabled', 'organization_enabled', 'support_session_started', 'support_session_ended', 'organization_entered', 'organization_exited', 'super_admin_created', 'super_admin_password_set')));
COMMENT ON COLUMN audit_entry.action IS 'AuditEntryV1.action: for an entry of kind auth or platform, the action of the platform_audit_entry it mirrors; null for every other kind and for mirrored entries written before the action was stored. Data map: category audit; kept with the entry; reason names the event of a mirrored entry.';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0025 is one-way")
