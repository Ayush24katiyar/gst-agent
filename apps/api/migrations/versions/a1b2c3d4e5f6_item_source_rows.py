"""add source invoice links to mismatch_items

Revision ID: a1b2c3d4e5f6
Revises: bd04a1c02fd0
Create Date: 2026-12-01 16:10:00.000000

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "a1b2c3d4e5f6"
down_revision = "bd04a1c02fd0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("mismatch_items") as batch:
        batch.add_column(sa.Column("two_b_invoice_id", sa.String(length=32), nullable=True))
        batch.add_column(sa.Column("books_invoice_ids", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("mismatch_items") as batch:
        batch.drop_column("books_invoice_ids")
        batch.drop_column("two_b_invoice_id")
