"""Persist consented personal search vectors with source provenance."""
import sqlalchemy as sa
from alembic import op

revision = "d43ea71cb826"
down_revision = "a91c6de24873"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "personal_memory_vectors",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("source_type", sa.String(48), primary_key=True),
        sa.Column("source_id", sa.Uuid(), primary_key=True),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("embedding", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("personal_memory_vectors")
