"""The definition of a concept: the column `concept.definition` and the change kind
`edit_definition`.

A definition is plain text of 1 to 2,000 characters, null until an approved proposal gives one:
a concept or spec proposal that carries it, or an `edit_definition` change. Concepts of v1 have
none: nothing is copied from `sub` or `rule`. The DDL is the text of
`contracts/schema-target.sql`. Every statement is idempotent; the new enum value is not used in
this transaction.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

ALTER TABLE concept ADD COLUMN IF NOT EXISTS definition text CHECK (definition IS NULL OR char_length(btrim(definition)) BETWEEN 1 AND 2000);
COMMENT ON COLUMN concept.definition IS 'What the concept means, in the words of its owners (Concept.definition), plain text; null until a proposal gives it one. Written only on approval: by the concept or spec proposal that carries it, or by a change proposal edit_definition. Distinct from rule, the distinguishing rule of a specialisation. Data map: model content written by people, kept for the life of the concept; it is the client''s description of its business, not a client row.';
ALTER TYPE change_kind ADD VALUE IF NOT EXISTS 'edit_definition';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0021 is one-way")
