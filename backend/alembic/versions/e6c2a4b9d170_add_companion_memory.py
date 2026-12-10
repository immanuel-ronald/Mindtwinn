"""Persist Companion memory consent and reset boundary."""
import sqlalchemy as sa
from alembic import op

revision = "e6c2a4b9d170"
down_revision = "d4a8e2f19012"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("ai_memory_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("users", sa.Column("ai_memory_cleared_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_companion_message_history", "companion_messages", ["conversation_id", "created_at", "id"])


def downgrade():
    op.drop_index("ix_companion_message_history", table_name="companion_messages")
    op.drop_column("users", "ai_memory_cleared_at")
    op.drop_column("users", "ai_memory_enabled")
