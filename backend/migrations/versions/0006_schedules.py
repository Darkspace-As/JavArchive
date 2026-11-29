"""Persistent schedules and incremental synchronization state."""
from alembic import op
import sqlalchemy as sa

revision = "0006_schedules"
down_revision = "0005_collection_tasks"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("source_profiles", sa.Column("sync_cursor", sa.String(500)))
    op.add_column("source_profiles", sa.Column("sync_key", sa.String(64)))
    op.add_column("collection_tasks", sa.Column("trigger", sa.String(12), nullable=False,
                                               server_default="manual"))
    op.create_table(
        "collection_schedules",
        sa.Column("source_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("interval_seconds", sa.Integer(), nullable=False),
        sa.Column("next_run_at", sa.DateTime(timezone=True)),
        sa.Column("last_dispatch_at", sa.DateTime(timezone=True)),
        sa.Column("last_status", sa.String(32)),
        sa.CheckConstraint("interval_seconds BETWEEN 60 AND 604800", name="ck_schedule_interval"),
    )
    op.create_index("ix_schedules_due", "collection_schedules", ["enabled", "next_run_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
