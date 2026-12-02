"""add activity category and goal dates

Revision ID: d4a8e2f19012
Revises: c7f5a1b2d903
Create Date: 2026-11-25 17:18:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4a8e2f19012"
down_revision: Union[str, Sequence[str], None] = "c7f5a1b2d903"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "activity_entries",
        sa.Column("category", sa.String(length=50), server_default="general", nullable=False),
    )
    op.add_column("goals", sa.Column("start_date", sa.Date(), nullable=True))
    op.add_column("goals", sa.Column("end_date", sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column("goals", "end_date")
    op.drop_column("goals", "start_date")
    op.drop_column("activity_entries", "category")
