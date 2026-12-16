"""Version and invalidate stored Digital Twin observations."""
import sqlalchemy as sa
from alembic import op

revision = "3eb1c7d605a4"
down_revision = "d43ea71cb826"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("digital_twin_snapshots", sa.Column("algorithm_version", sa.String(32)))
    op.add_column("digital_twin_snapshots", sa.Column("window_findings", sa.JSON()))
    op.add_column("digital_twin_snapshots", sa.Column("invalidated_at", sa.DateTime(timezone=True)))
    # Older snapshots lack version and source lineage.
    op.execute(sa.text("UPDATE digital_twin_snapshots SET invalidated_at = CURRENT_TIMESTAMP"))


def downgrade():
    op.drop_column("digital_twin_snapshots", "invalidated_at")
    op.drop_column("digital_twin_snapshots", "window_findings")
    op.drop_column("digital_twin_snapshots", "algorithm_version")
