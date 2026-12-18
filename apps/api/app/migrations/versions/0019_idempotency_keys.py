"""Idempotency keys: the `idempotency_key` table of the mutating V2 calls.

Every V2 change takes an `Idempotency-Key` header (NFR-REL-03); the key, the hash of the
request and, for an operation whose answer may be replayed, the answer are kept 24 hours. The
DDL is the table of `contracts/schema-target.sql`, with its row-level security and grants.
Every statement is idempotent.

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-17
"""

from __future__ import annotations

from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

CREATE TABLE IF NOT EXISTS idempotency_key (
  tenant_id        uuid NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
  actor_kind       actor_kind NOT NULL CHECK (actor_kind IN ('user', 'agent')),
  actor_id         uuid NOT NULL,
  key              text NOT NULL CHECK (char_length(key) BETWEEN 1 AND 128),
  operation_id     text NOT NULL CHECK (operation_id ~ '^[A-Za-z][A-Za-z0-9]{0,99}$'),
  request_hash     bytea NOT NULL CHECK (octet_length(request_hash) = 32),
  response_status  smallint CHECK (response_status BETWEEN 100 AND 599),
  replayed         boolean NOT NULL,
  response_body    jsonb,
  created_at       timestamptz NOT NULL DEFAULT now(),
  completed_at     timestamptz,
  expires_at       timestamptz NOT NULL DEFAULT now() + interval '24 hours',
  PRIMARY KEY (tenant_id, actor_kind, actor_id, key),
  CONSTRAINT idempotency_key_completed_shape CHECK ((completed_at IS NULL) = (response_status IS NULL)),
  CONSTRAINT idempotency_key_no_replay_keeps_no_body CHECK (replayed OR response_body IS NULL),
  CONSTRAINT idempotency_key_body_size CHECK (response_body IS NULL OR octet_length(response_body::text) <= 1048576),
  CONSTRAINT idempotency_key_one_day CHECK (expires_at = created_at + interval '24 hours')
);
CREATE INDEX IF NOT EXISTS idempotency_key_by_expiry ON idempotency_key (expires_at);
COMMENT ON TABLE idempotency_key IS 'The Idempotency-Key of a mutating call of a person or an agent inside an organization (NFR-REL-03), kept 24 hours. The key row is inserted in the transaction of the change. For an operation the OpenAPI contract marks `x-idempotency: replay`, a repeat with the same key and the same request_hash (SHA-256 of operation and canonical body) returns the stored status and body and changes nothing. For an operation marked `x-idempotency: no-replay`, whose answer holds a secret or a session (an enrolment, recovery codes, a token, credentials, a session), replayed is false and only the request hash and the status are kept: a repeat answers 409 idempotency_key_used with no body and changes nothing. The same key with another hash answers 422 idempotency_key_reused; a repeat while completed_at is null answers 409. The stored body is never a client row and never a secret. actor_id is a plain uuid so a change never waits on a foreign key lock. The operations under /v2/auth/ and the operations that need no sign-in take no Idempotency-Key and keep no row here: each is single-use by its token or answers the same whatever is repeated.';

ALTER TABLE idempotency_key ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON idempotency_key;
CREATE POLICY tenant_isolation ON idempotency_key TO ontaix_app USING (tenant_id = current_tenant_id()) WITH CHECK (tenant_id = current_tenant_id());
DROP POLICY IF EXISTS platform_access ON idempotency_key;
CREATE POLICY platform_access ON idempotency_key TO ontaix_platform USING (true) WITH CHECK (true);
GRANT SELECT, INSERT, UPDATE, DELETE ON idempotency_key TO ontaix_app, ontaix_platform;
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS ontaix.idempotency_key")
