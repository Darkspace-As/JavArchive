"""Conservative merge, provenance, and review queue."""
from alembic import op
import sqlalchemy as sa

revision = "0007_metadata_merge"
down_revision = "0006_schedules"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("source_profiles", sa.Column("priority", sa.Integer(), nullable=False,
                                               server_default="50"))
    op.add_column("source_profiles", sa.Column("merge_policy", sa.String(20), nullable=False,
                                               server_default="fill_only"))
    op.add_column("collection_tasks", sa.Column("updated", sa.Integer(), nullable=False,
                                                server_default="0"))
    op.add_column("collection_tasks", sa.Column("conflicts", sa.Integer(), nullable=False,
                                                server_default="0"))
    op.create_table(
        "field_provenance",
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("field", sa.String(32), primary_key=True),
        sa.Column("origin", sa.String(16), nullable=False),
        sa.Column("source_profile_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT")),
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT")),
        sa.Column("priority", sa.Integer()),
        sa.Column("locked", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "merge_conflicts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("work_id", sa.Uuid(), sa.ForeignKey("works.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("field", sa.String(32), nullable=False),
        sa.Column("source_profile_id", sa.Uuid(), sa.ForeignKey("source_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("task_id", sa.Uuid(), sa.ForeignKey("collection_tasks.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("current_value", sa.JSON(), nullable=True),
        sa.Column("proposed_value", sa.JSON(), nullable=False),
        sa.Column("base_token", sa.String(64), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False, unique=True),
        sa.Column("reason", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_merge_conflicts_status", "merge_conflicts", ["status", "created_at"])


def downgrade():
    raise RuntimeError("Downgrade disabled; restore a verified backup.")
