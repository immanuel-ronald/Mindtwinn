"""add companion conversations

Revision ID: b881c2de41ab
Revises: 37e9db9f569e
Create Date: 2026-10-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b881c2de41ab"
down_revision: Union[str, Sequence[str], None] = "37e9db9f569e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "companion_conversations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_companion_conversations_user_id", "companion_conversations", ["user_id"])
    op.create_table(
        "companion_messages",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("provider_consent", sa.Boolean(), nullable=False),
        sa.Column("context_shared", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('user', 'assistant')", name="ck_companion_messages_role"),
        sa.CheckConstraint("length(content) BETWEEN 1 AND 12000", name="ck_companion_messages_content_length"),
        sa.ForeignKeyConstraint(["conversation_id"], ["companion_conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_companion_messages_conversation_id", "companion_messages", ["conversation_id"])
    op.create_index("ix_companion_messages_user_id", "companion_messages", ["user_id"])
    op.create_index("ix_companion_messages_created_at", "companion_messages", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_companion_messages_created_at", table_name="companion_messages")
    op.drop_index("ix_companion_messages_user_id", table_name="companion_messages")
    op.drop_index("ix_companion_messages_conversation_id", table_name="companion_messages")
    op.drop_table("companion_messages")
    op.drop_index("ix_companion_conversations_user_id", table_name="companion_conversations")
    op.drop_table("companion_conversations")