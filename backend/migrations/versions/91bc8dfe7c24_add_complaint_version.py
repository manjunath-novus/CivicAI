"""Add optimistic concurrency control to complaints.

Revision ID: 91bc8dfe7c24
Revises: 0e696332c0d6
"""

from alembic import op
import sqlalchemy as sa


revision = "91bc8dfe7c24"
down_revision = "0e696332c0d6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing complaints start at version 1. A constant server default also
    # permits inserts that omit the version column.
    op.add_column(
        "complaints",
        sa.Column("version_id", sa.Integer(), nullable=False, server_default=sa.text("1")),
    )


def downgrade() -> None:
    op.drop_column("complaints", "version_id")
