"""align schema with models

Revision ID: 37e9db9f569e
Revises: 9a15d0589485
Create Date: 2026-09-24 12:03:48.994579

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '37e9db9f569e'
down_revision: Union[str, Sequence[str], None] = '9a15d0589485'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    journal_keys = inspector.get_foreign_keys("journal_entries")
    if not any(key["referred_table"] == "mood_entries" and key["constrained_columns"] == ["mood_entry_id"] for key in journal_keys):
        with op.batch_alter_table("journal_entries") as batch_op:
            batch_op.create_foreign_key("fk_journal_entries_mood_entry_id", "mood_entries", ["mood_entry_id"], ["id"], ondelete="SET NULL")
    with op.batch_alter_table("users") as batch_op:
        index_names = {index["name"] for index in inspector.get_indexes("users")}
        unique_names = {constraint["name"] for constraint in inspector.get_unique_constraints("users")}
        if "users_email_key" in unique_names:
            batch_op.drop_constraint("users_email_key", type_="unique")
        if "ix_users_email" not in index_names:
            batch_op.create_index("ix_users_email", ["email"], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('users') as batch_op:
        batch_op.drop_index('ix_users_email')
        batch_op.create_unique_constraint('users_email_key', ['email'])
    with op.batch_alter_table('journal_entries') as batch_op:
        batch_op.drop_constraint('fk_journal_entries_mood_entry_id', type_='foreignkey')

