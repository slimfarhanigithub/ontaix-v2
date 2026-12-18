"""The change kinds `edit_property` and `remove_property`: a property of a concept renamed,
retyped or removed by a change proposal.

The DDL is the text of `contracts/schema-target.sql`. Every statement is idempotent; the new enum
values are not used in this transaction.

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-18
"""

from __future__ import annotations

from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None

UPGRADE_DDL = r"""
SET search_path TO ontaix, public;

ALTER TYPE change_kind ADD VALUE IF NOT EXISTS 'edit_property';
ALTER TYPE change_kind ADD VALUE IF NOT EXISTS 'remove_property';
"""


def upgrade() -> None:
    """Run the DDL on the raw psycopg cursor with no parameters: `%` stays literal."""
    with op.get_bind().connection.dbapi_connection.cursor() as cursor:
        cursor.execute(UPGRADE_DDL)


def downgrade() -> None:
    raise NotImplementedError("revision 0026 is one-way")
