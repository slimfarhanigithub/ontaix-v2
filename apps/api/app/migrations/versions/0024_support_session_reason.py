"""The table `support_session_reason`: the reason an operator typed to open a read-only support
session, kept out of the append-only audit logs.

Text a person typed must be erasable, and neither audit log can change. The reason lives in its
own row, scoped by the organization it opened; the platform entry and the organization's copy
name it by `reasonId` in their detail. Erasure of the operator clears the text and sets
`erased_at`. The application role reads the rows of its own organization through row-level
security and writes none; the platform role writes the row when a session starts and clears it
on erasure; neither deletes one. Entries written before this revision keep the text they hold:
both logs refuse every update, so nothing is moved. The DDL is the text of
`contracts/schema-target.sql`. Every statement is idempotent.

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

CREATE TABLE IF NOT EXISTS support_session_reason (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id    uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  account_id   uuid NOT NULL,
  reason       text CHECK (reason IS NULL OR char_length(reason) BETWEEN 3 AND 300),
  erased_at    timestamptz,
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, id),
  CONSTRAINT support_session_reason_text_or_erased CHECK ((reason IS NULL) = (erased_at IS NOT NULL))
);
COMMENT ON TABLE support_session_reason IS 'The reason an operator (account_id, a plain identifier) gave to open a read-only support session into the organization tenant_id. It is text a person typed, so it lives here and never in the append-only audit logs, whose entries name it by id (detail reasonId); the API resolves the text when a log is read. Erasure of the operator, or the purge once no kept audit entry names the row, clears the text and sets erased_at with one UPDATE; the row stays as an empty record, so no role deletes it, and the entries and the chain stay. Data map: category text a person typed or said; kept the text until no kept platform or organization audit entry names it, then cleared by a scheduled purge with the UPDATE of erasure, the row staying as an empty record (L-087, L-090); reason why an operator opened a support session into the organization''s data; erasure reason deleted and erased_at set when the operator is erased.';
COMMENT ON COLUMN support_session_reason.account_id IS 'Data map: category person reference; kept the text until no kept platform or organization audit entry names it, then cleared by a scheduled purge with the UPDATE of erasure, the row staying as an empty record (L-087, L-090); reason who a row is about or who acted, by identifier only (D-115); erasure the identifier stays and no longer resolves to anyone (ADR 0028).';

ALTER TABLE support_session_reason ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON support_session_reason;
CREATE POLICY tenant_isolation ON support_session_reason TO ontaix_app USING (tenant_id = current_tenant_id()) WITH CHECK (tenant_id = current_tenant_id());
DROP POLICY IF EXISTS platform_access ON support_session_reason;
CREATE POLICY platform_access ON support_session_reason TO ontaix_platform USING (true) WITH CHECK (true);
REVOKE ALL ON support_session_reason FROM ontaix_app, ontaix_platform;
GRANT SELECT ON support_session_reason TO ontaix_app;
GRANT SELECT, INSERT, UPDATE ON support_session_reason TO ontaix_platform;

COMMENT ON COLUMN platform_audit_entry.detail IS 'PlatformAuditEntry.detail: what the event changed, as fields, its kind equal to action; null for an action whose columns say everything and for entries written before details were recorded. Never a password, a token, a hash or an email; a person by identifier only (D-115). The reason of a support session is stored as reasonId, the identifier of its support_session_reason row, never as text. Data map: category audit; kept with its entry, 365 days (L-083); reason what an event changed as fields, the reason of a support session by identifier only (L-069); erasure identifiers only, nothing to erase.';
COMMENT ON COLUMN audit_entry.detail IS 'AuditEntryV1.detail: for a setting entry its key and new value (a list setting: the number of entries); for an entry mirrored from the platform log the same detail as that entry; null otherwise. Data map: category audit; kept the organization retention of category audit, at least 365 days; reason what an entry changed as fields, setting values from fixed vocabularies, never typed text; erasure identifiers only, nothing to erase.';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0024 is one-way")
