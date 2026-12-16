"""Persist the public knowledge index, personal memory notes and session revocations."""
import sqlalchemy as sa
from alembic import op

revision = "a91c6de24873"
down_revision = "e6c2a4b9d170"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "wellness_knowledge_indexes",
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("passages", sa.JSON(), nullable=False),
    )
    op.create_table(
        "companion_memory_notes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_companion_memory_notes_user_id", "companion_memory_notes", ["user_id"])
    op.create_table(
        "revoked_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_revoked_sessions_user_id", "revoked_sessions", ["user_id"])
    op.create_index("ix_revoked_sessions_expires_at", "revoked_sessions", ["expires_at"])

    op.create_table(
        "goal_progress_entries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("goal_id", sa.Uuid(), sa.ForeignKey("goals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("current_value", sa.Float(), nullable=False),
        sa.Column("target_value", sa.String(200), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_goal_progress_entries_goal_id", "goal_progress_entries", ["goal_id"])


def downgrade():
    op.drop_table("goal_progress_entries")
    op.drop_table("revoked_sessions")
    op.drop_table("companion_memory_notes")
    op.drop_table("wellness_knowledge_indexes")
