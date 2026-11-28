"""Persistent collection queue."""
from alembic import op
import sqlalchemy as sa

revision = "0005_collection_tasks"
down_revision = "0004_source_profiles"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("source_profiles", sa.Column("last_collection_at", sa.DateTime(timezone=True)))
    op.create_table(
        "collection_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("source_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("identifier", sa.String(160)),
        sa.Column("profile_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("claim_token", sa.Uuid()),
        sa.Column("produced", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.String(160)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('pending','running','succeeded','failed')", name="ck_task_status"),
    )
    op.create_index("ix_tasks_ready", "collection_tasks", ["status", "available_at"])
    op.create_index("ix_tasks_source", "collection_tasks", ["source_id", "created_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
